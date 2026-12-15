"""Prepare and apply a revision-bound geological terminology review."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.ddprocessing.operators.terminology_normalization import prepare_lexicon_entries
from app.ddprocessing.repositories.confirmation_repository import (
    confirmation_lock,
    consume_confirmation,
    load_confirmation,
    save_confirmation,
)
from app.ddprocessing.repositories.dataset_repository import (
    load_table_revision,
    read_structured_table,
    save_table_revision,
)
from app.ddprocessing.repositories.lexicon_repository import load_lexicon
from app.ddprocessing.repositories.terminology_review_repository import (
    load_terminology_review,
    mark_terminology_review_applied,
    save_terminology_review,
)
from app.ddprocessing.schemas.common import PendingConfirmation
from app.ddprocessing.tools.runtime import ToolContext, ToolResult

from .core import _write_fingerprint, apply_review_fields, build_terminology_review, current_source_fingerprint

_DOMAINS = ("lithology", "alteration", "mineral", "structure")
_VALID_ACTIONS = {"preview", "apply"}
_CONFIRMATION_ACTION = "run_terminology_normalization_apply"
_TABLE = "geology_interval"


def _result(content: dict, **state_updates) -> ToolResult:
    return ToolResult(content, state_updates)


def _load_entries(domains: list[str]):
    invalid = sorted(set(domains) - set(_DOMAINS))
    if invalid:
        raise ValueError(f"不支持的词典领域: {invalid}；合法值: {list(_DOMAINS)}")
    mappings = {domain: load_lexicon(domain) for domain in domains}
    return prepare_lexicon_entries(mappings)


def execute_normalization(
    action: str,
    ds_id: str | None,
    domains: list[str] | None,
    confirmation_id: str,
    thread_id: str | None = None,
) -> ToolResult:
    if action not in _VALID_ACTIONS:
        return _result({"status": "error", "error": f"无效 action: {action!r}", "valid_actions": sorted(_VALID_ACTIONS)})

    if not ds_id:
        return _result(
            {"status": "blocked", "error": "术语规范化只接受已注册数据集，请先完成数据接入。"},
            terminology_review_status="blocked",
        )

    selected_domains = list(dict.fromkeys(domains or _DOMAINS))

    if action == "preview":
        try:
            entries = _load_entries(selected_domains)
            df, rev_info = _read_source(ds_id, thread_id)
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
            return _result(
                {"status": "blocked", "error": str(exc)},
                terminology_review_status="blocked",
            )

        if review.summary["affected_rows"] == 0:
            return _result(
                {
                    "status": "no_changes",
                    "dataset_id": ds_id,
                    "table_name": _TABLE,
                    "source_revision": source_revision,
                    "summary": review.summary,
                    "note": "现有词典对该表最新 revision 未产生任何变化，未创建确认单，也不会生成新 revision。",
                },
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
                    "thread_id": thread_id,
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
        return _result(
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
                "note": "请审核预览并明确确认后再应用。",
            },
            terminology_review_id=review.review_id,
            terminology_review_status="ready",
            terminology_review_summary=review.summary,
            pending_confirmation={"confirmation_id": cid, "action_type": _CONFIRMATION_ACTION},
        )

    if not confirmation_id:
        return _result(
            {"status": "blocked", "error": "apply 必须提供 preview 返回的 confirmation_id。"},
            terminology_review_status="blocked",
        )

    try:
        with confirmation_lock(confirmation_id):
            return _apply(ds_id, confirmation_id, thread_id)
    except (ValueError, FileNotFoundError) as exc:
        return _result({"status": "blocked", "error": str(exc)}, terminology_review_status="blocked")
    except OSError:
        return _result({"status": "failed", "error": "读取或保存术语确认记录失败。"}, terminology_review_status="failed")


def _read_source(dataset_id: str, thread_id: str | None):
    if thread_id is None:
        return load_table_revision(dataset_id, _TABLE)
    table, source = read_structured_table(dataset_id, _TABLE)
    if source["revision"] is None:
        raise ValueError("术语规范化需要已初始化版本的地质分层表。")
    return table, source


def _apply(ds_id: str, confirmation_id: str, thread_id: str | None) -> ToolResult:
    try:
        pending = load_confirmation(confirmation_id)
        if pending.preview_payload.get("thread_id") != thread_id:
            raise ValueError("确认单属于其他会话。")
        if pending.action_type != _CONFIRMATION_ACTION:
            raise ValueError(f"confirmation action_type 不匹配: {pending.action_type}")
        if pending.consumed:
            raise ValueError("confirmation_id 已被使用，不可重复执行")
        review_id = str(pending.preview_payload.get("review_id", ""))
        review = load_terminology_review(review_id)
        # 重新计算归一化结果指纹：若审查 JSON 中 field_changes.after 被篡改，
        # 重算指纹与冻结的 write_fingerprint 不一致 → 立即阻塞，不写入篡改值。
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
        df, rev_info = _read_source(ds_id, thread_id)
        if int(rev_info["revision"]) != review.source_revision:
            raise ValueError("表 revision 在预览后已变化，请重新生成术语规范化预览")
        if str(rev_info["sha256"]) != review.source_artifact_hash:
            raise ValueError("表内容在预览后已变化，请重新生成术语规范化预览")
        fingerprint = current_source_fingerprint(df, review.fields)
        if fingerprint != review.source_fingerprint:
            raise ValueError("表内容在预览后已变化，请重新生成术语规范化预览")
        result = apply_review_fields(df, review)
    except (FileNotFoundError, ValueError) as exc:
        return _result(
            {"status": "blocked", "error": str(exc)},
            terminology_review_status="blocked",
        )

    # Consume only after every validation has passed.
    try:
        consume_confirmation(confirmation_id, action_type=_CONFIRMATION_ACTION)
    except (FileNotFoundError, ValueError, OSError) as exc:
        return _result(
            {"status": "failed", "error": f"确认单消费失败，未写入新 revision: {exc}"},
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
        return _result(
            {
                "status": "failed",
                "error": f"术语规范化结果写入失败: {exc}",
                "note": "确认单已消费；请检查存储后重新生成预览，避免重复写入。",
            },
            terminology_review_status="failed",
            pending_confirmation=None,
        )
    except ValueError as exc:
        # revision 冲突 / 指针损坏 / 表名非法 → stale/blocked，应重新预览
        return _result(
            {
                "status": "blocked",
                "error": f"术语规范化写入被阻塞（stale/冲突）: {exc}",
                "note": "请重新生成预览后再执行 apply。",
            },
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
        return _result(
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
            terminology_review_id=review.review_id,
            terminology_review_status="applied_with_audit_warning",
            terminology_review_summary=review.summary,
            pending_confirmation=None,
        )

    return _result(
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
        terminology_review_id=review.review_id,
        terminology_review_status="applied",
        terminology_review_summary=review.summary,
        pending_confirmation=None,
    )


def run(
    context: ToolContext,
    action: str,
    dataset_id: str | None = None,
    domains: list[str] | None = None,
    confirmation_id: str = "",
) -> ToolResult:
    if action == "apply":
        try:
            context.require_confirmation(confirmation_id)
        except ValueError as exc:
            return _result({"status": "blocked", "error": str(exc)}, terminology_review_status="blocked")
    try:
        with context.storage():
            return execute_normalization(
                action, context.resolve_dataset_id(dataset_id), domains, confirmation_id, context.conversation_id,
            )
    except OSError:
        return _result({"status": "failed", "error": "读取标准表或保存术语预览失败。"}, terminology_review_status="failed")
