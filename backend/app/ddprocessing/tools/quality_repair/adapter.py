"""Bind a repair confirmation to an exact structured table and persist its result."""

import logging
from uuid import uuid4

import pandas as pd
from pydantic import BaseModel, Field

from app.ddprocessing.repositories.confirmation_repository import confirmation_lock, consume_confirmation, load_confirmation, save_confirmation
from app.ddprocessing.repositories.dataset_repository import read_structured_table, save_structured_table_change
from app.ddprocessing.repositories.result_repository import save_repair_log
from app.ddprocessing.schemas.common import PendingConfirmation
from app.ddprocessing.schemas.quality import QualityTableSource, RepairResult
from app.ddprocessing.schemas.structured_tables import BUSINESS_KEYS
from app.ddprocessing.tools.quality_repair.core import (
    PATCH_TABLES,
    RepairOverride,
    TableRepairAction,
    apply_patch,
    plan_patch,
    quarantine_rows,
    quarantine_table,
    select_patch,
)
from app.ddprocessing.tools.runtime import ToolContext, ToolResult

logger = logging.getLogger(__name__)


class BoundPreview(BaseModel):
    dataset_id: str
    table_name: str
    thread_id: str | None
    source: QualityTableSource
    row_ids: list[str] = Field(default_factory=list)
    repair_actions: list[TableRepairAction] = Field(default_factory=list)

    def reference(self) -> dict:
        return {
            "dataset_id": self.dataset_id,
            "table_name": self.table_name,
            "source_revision": self.source.revision,
            "source_sha256": self.source.sha256,
        }


class StructuredRepairResult(RepairResult):
    dataset_id: str
    table_name: str
    source_revision: int
    source_sha256: str
    new_sha256: str
    log: list[TableRepairAction] = Field(default_factory=list)
    quarantined_row_ids: list[str] = Field(default_factory=list)
    quarantine_dataset_id: str | None = None


def _action_type(action: str) -> str:
    return f"run_quality_repair_{action}"


def _select_table(action: str, table_name: str | None, row_ids: list[str]) -> str:
    if action == "quarantine":
        inferred = quarantine_table(row_ids)
        if table_name is not None and table_name != inferred:
            raise ValueError("table_name 与待隔离行所属的标准表不一致。")
        return inferred
    selected = table_name if table_name is not None else "sample_assay"
    if selected not in PATCH_TABLES:
        raise ValueError("修复支持 sample_assay（样长）或 geology_interval（微小重叠和间隙）。")
    return selected


def preview_repair(
    action: str,
    dataset_id: str,
    table_name: str | None,
    row_ids: list[str],
    thread_id: str | None,
) -> dict:
    table_name = _select_table(action, table_name, row_ids)
    table, info = read_structured_table(dataset_id, table_name)
    preview = BoundPreview(
        dataset_id=dataset_id,
        table_name=table_name,
        thread_id=thread_id,
        source=QualityTableSource.model_validate(info),
        row_ids=list(dict.fromkeys(row_ids)),
    )
    if action == "patch":
        preview.repair_actions = plan_patch(table, table_name, preview.row_ids)
        if not preview.repair_actions:
            return {"status": "no_changes", **preview.reference(), "message": "所选表或行没有可自动修复的低风险问题。"}
        details = _patch_details(preview.repair_actions)
    else:
        clean, isolated = quarantine_rows(table, preview.row_ids)
        columns = [column for column in ("row_id", "hole_id", "from_depth", "to_depth") if column in isolated]
        details = {
            "row_ids": preview.row_ids,
            "quarantine_count": len(isolated),
            "clean_count": len(clean),
            "affected_holes": sorted(set(isolated["hole_id"].dropna())) if "hole_id" in isolated else [],
            "preview_rows": isolated[columns].astype(object).where(pd.notna(isolated[columns]), None).to_dict(orient="records"),
        }
    return _save_preview(action, preview, details)


def _patch_details(actions: list[TableRepairAction]) -> dict:
    rows = {edit.row_id for action in actions for edit in action.edits}
    derives_thickness = any(edit.field in ("from_depth", "to_depth") for action in actions for edit in action.edits)
    return {
        "issue_count": len(actions),
        "action_count": len(actions),
        "affected_holes": sorted({item.hole_id for item in actions}),
        "repair_actions": [item.model_dump(mode="json") for item in actions],
        "estimated_changes": f"预计修复 {len(actions)} 项，修改 {len(rows)} 行。",
        "derived_fields": ["thickness"] if derives_thickness else [],
    }


def _save_preview(action: str, preview: BoundPreview, details: dict) -> dict:
    confirmation_id = str(uuid4())
    save_confirmation(
        PendingConfirmation(
            confirmation_id=confirmation_id,
            action_type=_action_type(action),
            preview_payload=preview.model_dump(mode="json"),
        )
    )
    return {"status": "preview", "confirmation_id": confirmation_id, **preview.reference(), **details}


def _load_bound_preview(
    action: str,
    confirmation_id: str,
    dataset_id: str,
    table_name: str | None,
    row_ids: list[str] | None,
    thread_id: str | None,
) -> BoundPreview:
    pending = load_confirmation(confirmation_id)
    if pending.consumed or pending.action_type != _action_type(action):
        raise ValueError("确认单已使用或动作不匹配，请重新预览。")
    preview = BoundPreview.model_validate(pending.preview_payload)
    if preview.dataset_id != dataset_id or preview.thread_id != thread_id:
        raise ValueError("确认单属于其他数据集或会话。")
    if preview.table_name not in BUSINESS_KEYS or (table_name is not None and table_name != preview.table_name):
        raise ValueError("确认单与目标标准表不匹配。")
    if row_ids is not None and set(row_ids) != set(preview.row_ids):
        raise ValueError("指定行与预览不匹配，请重新预览。")
    return preview


def confirm_repair(
    action: str,
    dataset_id: str,
    table_name: str | None,
    row_ids: list[str] | None,
    thread_id: str | None,
    confirmation_id: str,
    skip_ids: list[str],
    overrides: list[RepairOverride],
    reason: str,
) -> dict:
    with confirmation_lock(confirmation_id):
        preview = _load_bound_preview(action, confirmation_id, dataset_id, table_name, row_ids, thread_id)
        table_name = preview.table_name
        table, info = read_structured_table(dataset_id, table_name)
        if QualityTableSource.model_validate(info) != preview.source:
            raise ValueError("来源表已变化，请重新预览。")

        actions = []
        isolated = None
        if action == "patch":
            actions = select_patch(preview.repair_actions, skip_ids, overrides)
            if not actions:
                consume_confirmation(confirmation_id, action_type=_action_type(action))
                return {"status": "no_changes", **preview.reference(), "message": "没有选中可执行的修复项。"}
            changed = apply_patch(table, table_name, actions)
            if actions != preview.repair_actions:
                updated = preview.model_copy(update={"repair_actions": actions})
                revised = _save_preview(action, updated, _patch_details(actions))
                consume_confirmation(confirmation_id, action_type=_action_type(action))
                return {**revised, "message": "修复范围或写入值已变化，请确认更新后的预览。"}
        else:
            changed, isolated = quarantine_rows(table, preview.row_ids)

        committed = save_structured_table_change(
            dataset_id,
            table_name,
            changed,
            expected_revision=preview.source.revision,
            expected_sha256=preview.source.sha256,
            reason=reason or f"quality_{action}",
            confirmation_id=confirmation_id,
            isolated_rows=isolated,
        )
        revision = committed["revision"]
        quarantine = committed.get("quarantine")
        audit = StructuredRepairResult(
            confirmation_id=confirmation_id,
            applied_count=len(actions),
            skipped_count=len(preview.repair_actions) - len(actions),
            log=actions,
            new_version=revision,
            dataset_id=dataset_id,
            table_name=table_name,
            source_revision=committed["parent_revision"],
            source_sha256=committed["parent_sha256"],
            new_sha256=committed["sha256"],
            quarantined_row_ids=preview.row_ids if quarantine else [],
            quarantine_dataset_id=quarantine["dataset_id"] if quarantine else None,
        )
        result = {
            **preview.reference(),
            "status": "quarantined" if quarantine else "applied",
            "confirmation_id": confirmation_id,
            "parent_revision": committed["parent_revision"],
            "parent_sha256": committed["parent_sha256"],
            "new_revision": revision,
            "new_version": revision,
            "new_artifact_hash": committed["sha256"],
            "applied_count": audit.applied_count,
            "skipped_count": audit.skipped_count,
        }
        if quarantine:
            result.update(
                quarantine_dataset_id=quarantine["dataset_id"],
                quarantine_artifact=quarantine,
                quarantined_rows=quarantine["row_count"],
                clean_version=revision,
                clean_row_count=len(changed),
            )
        warnings = []
        try:
            result["repair_log_id"] = save_repair_log(audit, dataset_id=dataset_id, version=revision)
        except OSError:
            logger.exception("Could not persist structured QC repair audit")
            warnings.append("表版本已提交，修复日志写入失败。")
        try:
            consume_confirmation(confirmation_id, action_type=_action_type(action))
        except (OSError, ValueError):
            logger.exception("Could not finalize structured QC repair confirmation")
            warnings.append("表版本已提交，确认状态更新失败。")
        if warnings:
            result["warnings"] = warnings
        return result


def execute_repair(
    action: str,
    dataset_id: str | None,
    confirmation_id: str,
    row_ids: list[str] | None,
    skip_issue_ids: list[str] | None,
    override_fixes: list[RepairOverride] | None,
    reason: str,
    thread_id: str | None,
    table_name: str | None,
) -> ToolResult:
    if action not in {"patch", "quarantine", "reupload"}:
        return ToolResult({"status": "blocked", "error": "action 必须是 patch、quarantine 或 reupload。"})
    ds_id = dataset_id
    if action == "reupload":
        return ToolResult(
            {"status": "reupload_pending", "dataset_id": ds_id, "reason": reason, "next_step": "请修正源资料并重新接入。"},
            {
                "active_dataset_id": None,
                "active_dataset_version": None,
                "quarantine_dataset_id": None,
                "pending_confirmation": None,
            },
        )
    if not ds_id:
        return ToolResult({"status": "blocked", "error": "请先接入结构化数据集。"})
    if (skip_issue_ids or override_fixes) and (action != "patch" or not confirmation_id):
        return ToolResult({"status": "blocked", "error": "跳过项和自定义值只能在确认修复时提交。"})

    state = {}
    try:
        if confirmation_id:
            result = confirm_repair(
                action,
                ds_id,
                table_name,
                row_ids,
                thread_id,
                confirmation_id,
                skip_issue_ids or [],
                override_fixes or [],
                reason,
            )
            if result["status"] in {"applied", "quarantined", "no_changes"}:
                state["pending_confirmation"] = None
                if action == "quarantine":
                    state["quarantine_dataset_id"] = result["quarantine_dataset_id"]
        else:
            result = preview_repair(action, ds_id, table_name, row_ids or [], thread_id)
        if result["status"] == "preview":
            state["pending_confirmation"] = {
                "confirmation_id": result["confirmation_id"],
                "action_type": f"run_quality_repair_{action}",
            }
    except (FileNotFoundError, ValueError, TypeError) as exc:
        result = {"status": "blocked", "error": str(exc)}
    except OSError:
        logger.exception("Structured QC repair I/O failure")
        result = {"status": "failed", "error": "表或确认单读取、保存失败。"}
    return ToolResult(result, state)


def run(
    context: ToolContext,
    action: str,
    dataset_id: str | None = None,
    confirmation_id: str = "",
    row_ids: list[str] | None = None,
    skip_issue_ids: list[str] | None = None,
    override_fixes: list[RepairOverride] | None = None,
    reason: str = "",
    table_name: str | None = None,
) -> ToolResult:
    if confirmation_id:
        try:
            context.require_confirmation(confirmation_id)
        except ValueError as exc:
            return ToolResult({"status": "blocked", "error": str(exc)})
    with context.storage():
        return execute_repair(
            action, context.resolve_dataset_id(dataset_id), confirmation_id, row_ids,
            skip_issue_ids, override_fixes, reason, context.conversation_id, table_name,
        )
