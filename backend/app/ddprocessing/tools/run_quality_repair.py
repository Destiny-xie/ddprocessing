"""
run_quality_repair — 修复管理 Tool

管理三条修复路线:
  - patch: 自动修复（预览 → 确认 → 执行，支持跳过/自定义修改）
  - quarantine: 隔离异常行
  - reupload: 标记重传

六段式:
  Input Adapter:  resolve_dataset_id + load_dataset
  Validation:     action 合法性校验
  Processing:     按 action 路由到 patch/quarantine/reupload
  Operator Calls: fix_sample_length, fix_depth_overlap, close_depth_gap, split_dataframe 等
  Result Assembly: 格式化操作结果
  Output:         新版本 CSV + 展示文本
"""

import json
import uuid
from datetime import UTC, datetime
from typing import Annotated

from langchain.tools import InjectedToolCallId
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import Command

from app.ddprocessing.operators.preprocessing import compute_sample_length, standardize_depth_types
from app.ddprocessing.operators.quality_rules import (
    calc_adjacent_interval_delta,
    detect_depth_gap_from_delta,
    detect_depth_overlap_from_delta,
    detect_sample_length_mismatch,
)
from app.ddprocessing.operators.repair import (
    close_depth_gap,
    fix_depth_overlap,
    fix_sample_length,
    generate_repair_diff,
    patch_dataframe,
)
from app.ddprocessing.operators.split_dataframe import split_dataframe
from app.ddprocessing.repositories.confirmation_repository import (
    consume_confirmation,
    save_confirmation,
)
from app.ddprocessing.repositories.dataset_repository import (
    ensure_row_ids,
    load_dataset,
    register_dataset,
    save_dataset_snapshot,
)
from app.ddprocessing.repositories.result_repository import save_repair_log
from app.ddprocessing.schemas.common import PendingConfirmation
from app.ddprocessing.schemas.quality import RepairAction, RepairResult
from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime

_VALID_ACTIONS = {"patch", "quarantine", "reupload"}


def _prep(df):
    df = standardize_depth_types(df.copy())
    df = compute_sample_length(df)
    return df


def _find_fixable_issues(df, delta_df, issue_ids=None):
    """检测可自动修复的问题（样长/重叠/间隙）。"""
    all_issues = detect_sample_length_mismatch(df) + detect_depth_overlap_from_delta(delta_df) + detect_depth_gap_from_delta(delta_df)
    fixable = [i for i in all_issues if i.machine_fixable]
    if issue_ids:
        fixable = [i for i in fixable if i.rule_id in issue_ids]
    return fixable


def _build_patch_actions(df, fixable):
    """基于 fixable issues 生成修复动作列表。"""
    _, s = fix_sample_length(df, fixable)
    _, o = fix_depth_overlap(df, fixable)
    _, g = close_depth_gap(df, fixable)
    return s + o + g


def _filter_actions(actions, skip_issue_ids):
    """按 skip_issue_ids 过滤修复动作。"""
    if not skip_issue_ids:
        return actions
    # skip_issue_ids 格式: ["hole_id:action_type", ...]
    skip_set = set(skip_issue_ids)
    return [a for a in actions if f"{a.hole_id}:{a.action_type}" not in skip_set]


def _apply_overrides(actions, override_fixes):
    """按用户自定义修复方案覆盖默认修复动作。"""
    if not override_fixes:
        return actions
    # override_fixes: list[dict] 中每条含 hole_id, from_depth, to_depth, action_type, after_value
    result = []
    overrides_map = {}
    for o in override_fixes:
        key = (o.get("hole_id"), o.get("action_type"))
        overrides_map[key] = o

    for a in actions:
        key = (a.hole_id, a.action_type)
        if key in overrides_map:
            override = overrides_map[key]
            result.append(
                RepairAction(
                    hole_id=a.hole_id,
                    from_depth=a.from_depth,
                    to_depth=a.to_depth,
                    action_type=a.action_type,
                    before_value=a.before_value,
                    after_value=override.get("after_value", a.after_value),
                    reason=override.get("reason", f"用户自定义: {a.reason}"),
                )
            )
        else:
            result.append(a)
    return result


@tool
def run_quality_repair(
    action: str,
    dataset_id: str | None = None,
    confirmation_id: str = "",
    row_ids: list[str] | None = None,
    skip_issue_ids: list[str] | None = None,
    override_fixes: list[dict] | None = None,
    reason: str = "",
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """管理三条修复路线: 自动修复(patch)、隔离异常行(quarantine)、标记重传(reupload)。

    Args:
        action: 处理路线 — "patch" / "quarantine" / "reupload"
        dataset_id: 数据集标识（可选，默认从 state 读取）
        confirmation_id: patch/quarantine 第二次调用时传入
        row_ids: quarantine 时指定要隔离的行 ID 列表
        skip_issue_ids: patch 确认时跳过指定修复项，格式 ["hole_id:action_type", ...]
        override_fixes: patch 确认时自定义修复方案，格式 [{"hole_id":..., "from_depth":..., "to_depth":..., "action_type":..., "after_value":...}]
        reason: reupload 时说明原因
    """
    if action not in _VALID_ACTIONS:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"无效 action: {action!r}，合法值: {_VALID_ACTIONS}",
                        tool_call_id=tool_call_id,
                    )
                ],
            }
        )

    ds_id = resolve_dataset_id(dataset_id, runtime)

    # ── patch 路线 ────────────────────────────────────────────────────────
    if action == "patch":
        if not confirmation_id:
            # 第一次调用: 预览修复方案
            df = load_dataset(ds_id)
            df = _prep(df)
            delta_df = calc_adjacent_interval_delta(df)

            fixable = _find_fixable_issues(df, delta_df)
            if not fixable:
                return Command(
                    update={
                        "messages": [
                            ToolMessage(
                                content="当前没有可自动修复的问题。",
                                tool_call_id=tool_call_id,
                            )
                        ],
                    }
                )

            all_actions = _build_patch_actions(df, fixable)
            diff_text = generate_repair_diff(df, df, all_actions)

            cid = str(uuid.uuid4())
            save_confirmation(
                PendingConfirmation(
                    confirmation_id=cid,
                    action_type="run_quality_repair_patch",
                    preview_payload={
                        "issue_count": len(fixable),
                        "action_count": len(all_actions),
                        "affected_holes": list({a.hole_id for a in all_actions}),
                        "repair_actions": [a.model_dump(mode="json") for a in all_actions],
                        "estimated_changes": diff_text,
                    },
                    created_at=datetime.now(UTC),
                )
            )

            return Command(
                update={
                    "pending_confirmation": {"confirmation_id": cid, "action_type": "run_quality_repair_patch"},
                    "messages": [
                        ToolMessage(
                            content=json.dumps(
                                {
                                    "status": "preview",
                                    "confirmation_id": cid,
                                    "issue_count": len(fixable),
                                    "action_count": len(all_actions),
                                    "affected_holes": list({a.hole_id for a in all_actions}),
                                    "repair_actions": [a.model_dump(mode="json") for a in all_actions],
                                    "estimated_changes": diff_text,
                                    "note": "请确认修复方案。如需跳过某些项，传入 skip_issue_ids；如需自定义修改，传入 override_fixes。",
                                },
                                ensure_ascii=False,
                                default=str,
                            ),
                            tool_call_id=tool_call_id,
                        )
                    ],
                }
            )
        else:
            # 第二次调用: 执行修复
            try:
                pending = consume_confirmation(confirmation_id, action_type="run_quality_repair_patch")
            except (FileNotFoundError, ValueError) as e:
                return Command(
                    update={
                        "messages": [ToolMessage(content=str(e), tool_call_id=tool_call_id)],
                    }
                )

            df = load_dataset(ds_id)
            df = _prep(df)

            actions_data = pending.preview_payload.get("repair_actions", [])
            patch_actions = [RepairAction(**a) for a in actions_data]

            # 应用跳过和自定义覆盖
            patch_actions = _filter_actions(patch_actions, skip_issue_ids)
            patch_actions = _apply_overrides(patch_actions, override_fixes)

            if not patch_actions:
                return Command(
                    update={
                        "messages": [
                            ToolMessage(
                                content="没有需要执行的修复动作（可能已被全部跳过）。",
                                tool_call_id=tool_call_id,
                            )
                        ],
                    }
                )

            patched_df = patch_dataframe(df, patch_actions)

            thread_id = runtime.config.get("configurable", {}).get("thread_id") if runtime else None
            version_ref = save_dataset_snapshot(
                patched_df,
                ds_id,
                reason=f"apply_patch: {len(patch_actions)} actions",
                thread_id=thread_id,
            )

            result = RepairResult(
                confirmation_id=confirmation_id,
                applied_count=len(patch_actions),
                skipped_count=len(actions_data) - len(patch_actions),
                log=patch_actions,
                new_version=version_ref.version,
            )
            save_repair_log(result, dataset_id=ds_id, version=version_ref.version)

            return Command(
                update={
                    "active_dataset_version": version_ref.version,
                    "messages": [
                        ToolMessage(
                            content=json.dumps(
                                {
                                    "status": "applied",
                                    "applied_count": len(patch_actions),
                                    "skipped_count": len(actions_data) - len(patch_actions),
                                    "new_version": version_ref.version,
                                    "dataset_id": ds_id,
                                },
                                ensure_ascii=False,
                                default=str,
                            ),
                            tool_call_id=tool_call_id,
                        )
                    ],
                }
            )

    # ── quarantine 路线 ────────────────────────────────────────────────────
    if action == "quarantine":
        if not row_ids:
            return Command(
                update={
                    "messages": [
                        ToolMessage(
                            content="row_ids 为空，没有需要隔离的行。",
                            tool_call_id=tool_call_id,
                        )
                    ],
                }
            )

        if not confirmation_id:
            # 第一次调用: 预览隔离
            df = load_dataset(ds_id)
            df = ensure_row_ids(df, ds_id)

            try:
                _clean, quarantine_df = split_dataframe(df, row_ids)
            except ValueError as e:
                return Command(
                    update={
                        "messages": [ToolMessage(content=f"隔离预览失败: {e}", tool_call_id=tool_call_id)],
                    }
                )

            if len(quarantine_df) == 0:
                return Command(
                    update={
                        "messages": [
                            ToolMessage(
                                content=f"未找到匹配 {len(row_ids)} 个 row_ids 的行。",
                                tool_call_id=tool_call_id,
                            )
                        ],
                    }
                )

            preview_rows = []
            for _, row in quarantine_df.iterrows():
                preview_rows.append(
                    {
                        "hole_id": str(row.get("hole_id", "")),
                        "from_depth": str(row.get("from_depth", "")),
                        "to_depth": str(row.get("to_depth", "")),
                    }
                )

            affected_holes = sorted(set(r["hole_id"] for r in preview_rows))
            cid = str(uuid.uuid4())

            save_confirmation(
                PendingConfirmation(
                    confirmation_id=cid,
                    action_type="run_quality_repair_quarantine",
                    preview_payload={
                        "row_ids": row_ids,
                        "quarantine_count": len(quarantine_df),
                        "clean_count": len(_clean),
                        "affected_holes": affected_holes,
                        "preview_rows": preview_rows,
                    },
                    created_at=datetime.now(UTC),
                )
            )

            return Command(
                update={
                    "pending_confirmation": {"confirmation_id": cid, "action_type": "run_quality_repair_quarantine"},
                    "messages": [
                        ToolMessage(
                            content=json.dumps(
                                {
                                    "status": "preview",
                                    "confirmation_id": cid,
                                    "quarantine_count": len(quarantine_df),
                                    "clean_count": len(_clean),
                                    "affected_holes": affected_holes,
                                    "preview_rows": preview_rows,
                                },
                                ensure_ascii=False,
                                default=str,
                            ),
                            tool_call_id=tool_call_id,
                        )
                    ],
                }
            )
        else:
            # 第二次调用: 执行隔离
            try:
                consume_confirmation(confirmation_id, action_type="run_quality_repair_quarantine")
            except (FileNotFoundError, ValueError) as e:
                return Command(
                    update={
                        "messages": [ToolMessage(content=str(e), tool_call_id=tool_call_id)],
                    }
                )

            df = load_dataset(ds_id)
            df = ensure_row_ids(df, ds_id)

            try:
                clean_df, quarantine_df = split_dataframe(df, row_ids)
            except ValueError as e:
                return Command(
                    update={
                        "messages": [ToolMessage(content=str(e), tool_call_id=tool_call_id)],
                    }
                )

            thread_id = runtime.config.get("configurable", {}).get("thread_id") if runtime else None
            clean_ref = save_dataset_snapshot(
                clean_df,
                ds_id,
                reason=f"quarantine: removed {len(row_ids)} rows",
                thread_id=thread_id,
            )

            q_ref = register_dataset(
                path=str(ds_id) if ("/" in str(ds_id) or "\\" in str(ds_id)) else str(ds_id),
                source="quarantined",
                parent_dataset_id=ds_id,
            )

            return Command(
                update={
                    "active_dataset_version": clean_ref.version,
                    "quarantine_dataset_id": q_ref.dataset_id,
                    "messages": [
                        ToolMessage(
                            content=json.dumps(
                                {
                                    "status": "quarantined",
                                    "quarantined_rows": len(row_ids),
                                    "clean_version": clean_ref.version,
                                    "clean_row_count": len(clean_df),
                                    "quarantine_dataset_id": q_ref.dataset_id,
                                },
                                ensure_ascii=False,
                                default=str,
                            ),
                            tool_call_id=tool_call_id,
                        )
                    ],
                }
            )

    # ── reupload 路线 ──────────────────────────────────────────────────────
    if action == "reupload":
        return Command(
            update={
                "active_dataset_id": None,
                "quarantine_dataset_id": None,
                "messages": [
                    ToolMessage(
                        content=json.dumps(
                            {
                                "status": "reupload_pending",
                                "dataset_id": ds_id or "unknown",
                                "reason": reason,
                                "next_step": ("当前数据集已标记为废弃。请修改源数据后重新上传文件，上传后 Agent 将重新执行预处理管线。"),
                            },
                            ensure_ascii=False,
                            default=str,
                        ),
                        tool_call_id=tool_call_id,
                    )
                ],
            }
        )
