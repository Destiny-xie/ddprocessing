"""LangChain binding for preview-and-confirm terminology normalization.

该 Tool 绑定 geology_interval 表的表级 revision（不再是根数据集版本）：
- preview 读取 geology_interval 的 latest revision（经 load_table_revision）
- apply 校验 confirmation + latest==source_revision 后，原子写入新表 revision
- 不再调用 save_dataset_snapshot()，不更新 active_dataset_version，不生成根级 vN.csv
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Annotated

from langchain.tools import InjectedToolCallId
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import Command

from app.ddprocessing.operators.terminology_normalization import prepare_lexicon_entries
from app.ddprocessing.repositories.confirmation_repository import (
    consume_confirmation,
    load_confirmation,
    save_confirmation,
)
from app.ddprocessing.repositories.dataset_repository import (
    load_table_revision,
    save_table_revision,
)
from app.ddprocessing.repositories.lexicon_repository import load_lexicon
from app.ddprocessing.repositories.terminology_review_repository import (
    load_terminology_review,
    mark_terminology_review_applied,
    save_terminology_review,
)
from app.ddprocessing.schemas.common import PendingConfirmation
from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime

from .core import apply_review_fields, build_terminology_review, current_source_fingerprint

_DOMAINS = ("lithology", "alteration", "mineral", "structure")
_VALID_ACTIONS = {"preview", "apply"}
_CONFIRMATION_ACTION = "run_terminology_normalization_apply"
_TABLE = "geology_interval"


def _message(content: dict | str, tool_call_id: str, **state_updates) -> Command:
    text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False, default=str)
    return Command(
        update={
            **state_updates,
            "messages": [ToolMessage(content=text, tool_call_id=tool_call_id)],
        }
    )


def _load_entries(domains: list[str]):
    invalid = sorted(set(domains) - set(_DOMAINS))
    if invalid:
        raise ValueError(f"不支持的词典领域: {invalid}；合法值: {list(_DOMAINS)}")
    mappings = {domain: load_lexicon(domain) for domain in domains}
    return prepare_lexicon_entries(mappings)


@tool
def run_terminology_normalization(
    action: str,
    dataset_id: str | None = None,
    domains: list[str] | None = None,
    confirmation_id: str = "",
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """预览或应用地质术语规范化，绑定 geology_interval 表 revision。

    Args:
        action: ``preview`` 生成逐行规范化结果，``apply`` 原子写入新表 revision。
        dataset_id: 数据集标识；默认读取 Agent state 的 active_dataset_id。
        domains: 可选词典领域列表，默认使用岩性、蚀变、矿物、构造四类。
        confirmation_id: apply 时必填，必须来自当前数据集 geology_interval 表的 preview。
    """

    if action not in _VALID_ACTIONS:
        return _message({"status": "error", "error": f"无效 action: {action!r}", "valid_actions": sorted(_VALID_ACTIONS)}, tool_call_id)

    ds_id = resolve_dataset_id(dataset_id, runtime)
    if not ds_id:
        return _message(
            {"status": "blocked", "error": "术语规范化只接受已注册数据集，请先完成数据接入。"},
            tool_call_id,
            terminology_review_status="blocked",
        )

    selected_domains = list(dict.fromkeys(domains or _DOMAINS))

    if action == "preview":
        try:
            entries = _load_entries(selected_domains)
            df, rev_info = load_table_revision(ds_id, _TABLE)
            source_revision = int(rev_info["revision"])
            source_artifact_hash = str(rev_info["sha256"])
            review = build_terminology_review(
                df,
                dataset_id=ds_id,
                source_table=_TABLE,
                source_revision=source_revision,
                source_artifact_hash=source_artifact_hash,
                domains=selected_domains,
                entries=entries,
            )
        except (FileNotFoundError, ValueError) as exc:
            return _message(
                {"status": "blocked", "error": str(exc)},
                tool_call_id,
                terminology_review_status="blocked",
            )

        if review.summary["affected_rows"] == 0:
            return _message(
                {
                    "status": "no_changes",
                    "dataset_id": ds_id,
                    "table_name": _TABLE,
                    "source_revision": source_revision,
                    "summary": review.summary,
                    "note": "现有词典对该表最新 revision 未产生任何变化，未创建确认单，也不会生成新 revision。",
                },
                tool_call_id,
                terminology_review_status="no_changes",
                terminology_review_summary=review.summary,
                pending_confirmation=None,
            )

        save_terminology_review(review)
        cid = str(uuid.uuid4())
        save_confirmation(
            PendingConfirmation(
                confirmation_id=cid,
                action_type=_CONFIRMATION_ACTION,
                preview_payload={
                    "review_id": review.review_id,
                    "dataset_id": review.dataset_id,
                    "table_name": review.source_table,
                    "source_revision": review.source_revision,
                    "source_artifact_hash": review.source_artifact_hash,
                    "source_fingerprint": review.source_fingerprint,
                    "lexicon_fingerprint": review.lexicon_fingerprint,
                    "normalized_fingerprint": review.normalized_fingerprint,
                    "write_fingerprint": review.write_fingerprint,
                    "summary": review.summary,
                },
                created_at=datetime.now(UTC),
            )
        )
        samples = []
        for row in review.rows:
            # 有修改明细（含纯形式变化）即进入预览样例，确保 Agent 可展示 before/after
            if not row.field_changes:
                continue
            samples.append(
                {
                    "row_id": row.row_id,
                    "original_rock_name": row.original_rock_name,
                    "suggested_rock_name": row.suggested_rock_name,
                    "original_description": row.original_description,
                    "suggested_description": row.suggested_description,
                    "changes": [change.model_dump(mode="json") for change in row.changes],
                    "field_changes": [fc.model_dump(mode="json") for fc in row.field_changes],
                }
            )
            if len(samples) >= 20:
                break
        return _message(
            {
                "status": "preview",
                "dataset_id": ds_id,
                "table_name": _TABLE,
                "source_revision": source_revision,
                "source_artifact_hash": source_artifact_hash,
                "review_id": review.review_id,
                "confirmation_id": cid,
                "normalized_fingerprint": review.normalized_fingerprint,
                "summary": review.summary,
                "change_samples": samples,
                "limitations": [
                    "当前词典是项目内已有的临时词典，不代表行业标准。",
                    "仅做确定性文字替换，不发现词典外术语，也不判断地质语义。",
                    "应用后直接替换 rock_name / description 标准字段，原始内容保留在上一不可变 revision。",
                ],
                "note": "请审核预览；确认后以 action='apply' 并携带 confirmation_id 再次调用。",
            },
            tool_call_id,
            terminology_review_id=review.review_id,
            terminology_review_status="ready",
            terminology_review_summary=review.summary,
            pending_confirmation={"confirmation_id": cid, "action_type": _CONFIRMATION_ACTION},
        )

    if not confirmation_id:
        return _message(
            {"status": "blocked", "error": "apply 必须提供 preview 返回的 confirmation_id。"},
            tool_call_id,
            terminology_review_status="blocked",
        )

    try:
        pending = load_confirmation(confirmation_id)
        if pending.action_type != _CONFIRMATION_ACTION:
            raise ValueError(f"confirmation action_type 不匹配: {pending.action_type}")
        if pending.consumed:
            raise ValueError("confirmation_id 已被使用，不可重复执行")
        review_id = str(pending.preview_payload.get("review_id", ""))
        review = load_terminology_review(review_id)
        # 重新计算归一化结果指纹：若审查 JSON 中 field_changes.after 被篡改，
        # 重算指纹与冻结的 write_fingerprint 不一致 → 立即阻塞，不写入篡改值。
        from .core import _write_fingerprint

        if _write_fingerprint(review.rows) != review.write_fingerprint:
            raise ValueError("审查内容（field_changes）已被修改，请重新生成术语规范化预览")
        expected_binding = {
            "review_id": review.review_id,
            "dataset_id": review.dataset_id,
            "table_name": review.source_table,
            "source_revision": review.source_revision,
            "source_artifact_hash": review.source_artifact_hash,
            "source_fingerprint": review.source_fingerprint,
            "lexicon_fingerprint": review.lexicon_fingerprint,
            "normalized_fingerprint": review.normalized_fingerprint,
            "write_fingerprint": review.write_fingerprint,
        }
        if any(pending.preview_payload.get(key) != value for key, value in expected_binding.items()):
            raise ValueError("confirmation_id 与术语审查内容不匹配")
        if review.status != "ready":
            raise ValueError(f"审查记录状态不是 ready: {review.status}")
        if review.dataset_id != ds_id:
            raise ValueError("confirmation_id 不属于当前数据集")
        if review.source_table != _TABLE:
            raise ValueError(f"confirmation_id 绑定表不匹配: {review.source_table}")
        df, rev_info = load_table_revision(ds_id, _TABLE)
        if int(rev_info["revision"]) != review.source_revision:
            raise ValueError("表 revision 在预览后已变化，请重新生成术语规范化预览")
        if str(rev_info["sha256"]) != review.source_artifact_hash:
            raise ValueError("表内容在预览后已变化，请重新生成术语规范化预览")
        fingerprint = current_source_fingerprint(df, review.fields)
        if fingerprint != review.source_fingerprint:
            raise ValueError("表内容在预览后已变化，请重新生成术语规范化预览")
        result = apply_review_fields(df, review)
    except (FileNotFoundError, ValueError) as exc:
        return _message(
            {"status": "blocked", "error": str(exc)},
            tool_call_id,
            terminology_review_status="blocked",
        )

    # Consume only after every validation has passed.
    try:
        consume_confirmation(confirmation_id, action_type=_CONFIRMATION_ACTION)
    except (FileNotFoundError, ValueError, OSError) as exc:
        return _message(
            {"status": "failed", "error": f"确认单消费失败，未写入新 revision: {exc}"},
            tool_call_id,
            terminology_review_status="failed",
        )

    try:
        new_rev_info = save_table_revision(
            ds_id,
            _TABLE,
            result,
            expected_revision=review.source_revision,
            reason=(f"terminology_normalization: {review.summary['affected_rows']} rows, {review.summary['term_replacement_count']} replacements, review={review.review_id}"),
            review_id=review.review_id,
            confirmation_id=confirmation_id,
        )
    except (FileExistsError, OSError) as exc:
        # revision 目标已存在（孤儿/覆盖冲突）或 I/O 失败 → 需人工检查，按 failed 上报
        return _message(
            {
                "status": "failed",
                "error": f"术语规范化结果写入失败: {exc}",
                "note": "确认单已消费；请检查存储后重新生成预览，避免重复写入。",
            },
            tool_call_id,
            terminology_review_status="failed",
            pending_confirmation=None,
        )
    except ValueError as exc:
        # revision 冲突 / 指针损坏 / 表名非法 → stale/blocked，应重新预览
        return _message(
            {
                "status": "blocked",
                "error": f"术语规范化写入被阻塞（stale/冲突）: {exc}",
                "note": "请重新生成预览后再执行 apply。",
            },
            tool_call_id,
            terminology_review_status="blocked",
            pending_confirmation=None,
        )

    try:
        mark_terminology_review_applied(
            review.review_id,
            applied_revision=int(new_rev_info["revision"]),
            applied_artifact_hash=str(new_rev_info["sha256"]),
        )
    except (FileNotFoundError, OSError, ValueError) as exc:
        return _message(
            {
                "status": "applied_with_audit_warning",
                "dataset_id": ds_id,
                "table_name": _TABLE,
                "source_revision": review.source_revision,
                "new_revision": int(new_rev_info["revision"]),
                "review_id": review.review_id,
                "summary": review.summary,
                "warning": f"表 revision 已写入，但审查记录状态更新失败: {exc}",
            },
            tool_call_id,
            terminology_review_id=review.review_id,
            terminology_review_status="applied_with_audit_warning",
            terminology_review_summary=review.summary,
            pending_confirmation=None,
        )

    return _message(
        {
            "status": "applied",
            "dataset_id": ds_id,
            "table_name": _TABLE,
            "source_revision": review.source_revision,
            "new_revision": int(new_rev_info["revision"]),
            "new_artifact_hash": str(new_rev_info["sha256"]),
            "review_id": review.review_id,
            "normalized_fingerprint": review.normalized_fingerprint,
            "summary": review.summary,
            "modified_fields": [f.field for row in review.rows for f in row.field_changes],
            "original_content_preserved_in_source_revision": f"r{review.source_revision}.csv",
        },
        tool_call_id,
        terminology_review_id=review.review_id,
        terminology_review_status="applied",
        terminology_review_summary=review.summary,
        pending_confirmation=None,
    )
