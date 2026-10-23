"""Business logic for terminology-normalization review artifacts.

语义：不可变表 revision + 就地覆盖标准字段。
- r1.csv：数据接入原始结果；
- preview：读最新 revision，计算"当前字段值 → 规范化建议值"的差异（不写表）；
- apply：复制 source revision 完整副本，按 row_id+field **就地替换**用户确认的标准字段
  （rock_name / description），未命中内容保持不变；写入新 revision rN+1；
- normalized_* 平行列不再落库；仅 preview 候选值（suggested_*）出现在 Tool 输出与
  审查记录中，供展示与确认。
- 审计由 TerminologyFieldChange（before/after/changes）独立承载，不依赖 normalized_* 列。
"""

from __future__ import annotations

import json
import uuid
from collections import Counter

import pandas as pd

from app.ddprocessing.operators.terminology_normalization import (
    LexiconEntry,
    lexicon_fingerprint,
    normalize_text,
    source_rows_fingerprint,
)
from app.ddprocessing.schemas.terminology import (
    TerminologyChangeRecord,
    TerminologyFieldChange,
    TerminologyNormalizedRow,
    TerminologyReview,
)

TEXT_FIELDS = ("rock_name", "description")
# 定名审查契约允许修改的字段：只允许文本字段，禁止 row_id/hole_id/layer_no/from_depth 等业务键与深度。
MUTABLE_FIELDS = frozenset(TEXT_FIELDS)


def _value_or_none(value: object) -> object | None:
    return None if pd.isna(value) else value


def _source_records(df: pd.DataFrame, fields: list[str]) -> list[dict[str, object]]:
    return [
        {
            "row_id": _value_or_none(row["row_id"]),
            **{field: _value_or_none(row[field]) for field in fields},
        }
        for _, row in df.iterrows()
    ]


def build_terminology_review(
    df: pd.DataFrame,
    *,
    dataset_id: str,
    source_table: str,
    source_revision: int,
    source_artifact_hash: str,
    domains: list[str],
    entries: tuple[LexiconEntry, ...],
) -> TerminologyReview:
    """Create a deterministic, fully auditable preview without mutating ``df``.

    变化判断：对最新 revision 的**当前字段值**执行规范化，比较 规范化建议值 vs 当前值。
    不再依赖 normalized_* 列。
    """

    if "row_id" not in df.columns:
        raise ValueError("术语规范化要求数据集包含稳定 row_id")
    if df["row_id"].isna().any() or df["row_id"].astype(str).duplicated().any():
        raise ValueError("术语规范化要求 row_id 非空且唯一")
    fields = [field for field in TEXT_FIELDS if field in df.columns]
    if not fields:
        raise ValueError("数据集缺少可规范化字段，至少需要 rock_name 或 description")
    if not entries:
        raise ValueError("所选领域词典为空，无法生成规范化预览")

    records = _source_records(df, fields)

    normalized_rows: list[TerminologyNormalizedRow] = []
    mapping_counts: Counter[str] = Counter()
    domain_counts: Counter[str] = Counter()
    affected_rows = 0
    format_only_rows = 0
    remapped_rows = 0

    for source in records:
        row_changes: list[TerminologyChangeRecord] = []
        field_changes: list[TerminologyFieldChange] = []
        output_values: dict[str, str | None] = {}
        lexical_changed = False
        any_changed = False
        row_remapped = False
        row_has_format_only = False
        for field in fields:
            current_text = source[field] if isinstance(source[field], str) else None
            suggested = normalize_text(source[field], entries)
            output_values[f"original_{field}"] = None if source[field] is None else str(source[field])
            output_values[f"suggested_{field}"] = suggested.text
            field_changed = suggested.text != current_text
            any_changed = any_changed or field_changed
            if not field_changed:
                continue
            # 术语级 delta：对**当前值**重新规范化得到的 changes = "真正新增的匹配"；
            # 为空但字段确实变化（且新值有词法变化）→ 词典 remap（target 被改）。
            current_result = normalize_text(current_text, entries)
            if current_result.changes:
                effective_changes = current_result.changes
            elif suggested.changes:
                effective_changes = suggested.changes
                row_remapped = True
            else:
                # 纯形式差异（如不间断空格/零宽空格），无语法替换：仍计入 field_changes，
                # 确保 apply 把规范化后的文本写入 rN（不丢失形式归一化结果）。
                effective_changes = ()
                row_has_format_only = True
            f_changes: list[TerminologyChangeRecord] = []
            for change in effective_changes:
                lexical_changed = True
                f_changes.append(
                    TerminologyChangeRecord(
                        domain=change.domain,
                        field=field,
                        source_term=change.source_term,
                        target_term=change.target_term,
                        start=change.start,
                        end=change.end,
                    )
                )
                mapping_counts[f"{change.source_term}->{change.target_term}"] += 1
                domain_counts[change.domain] += 1
            row_changes.extend(f_changes)
            field_changes.append(
                TerminologyFieldChange(
                    field=field,
                    before=current_text,
                    after=suggested.text,
                    changes=f_changes,
                )
            )
        if any_changed:
            affected_rows += 1
            if row_remapped:
                remapped_rows += 1
            elif not lexical_changed and row_has_format_only:
                format_only_rows += 1
        normalized_rows.append(
            TerminologyNormalizedRow(
                row_id=str(source["row_id"]),
                original_rock_name=output_values.get("original_rock_name"),
                original_description=output_values.get("original_description"),
                suggested_rock_name=output_values.get("suggested_rock_name"),
                suggested_description=output_values.get("suggested_description"),
                changes=row_changes,
                field_changes=field_changes,
            )
        )

    summary = {
        "row_count": len(df),
        "affected_rows": affected_rows,
        "term_replacement_count": sum(mapping_counts.values()),
        "format_only_rows": format_only_rows,
        "remapped_rows": remapped_rows,
        "by_domain": dict(sorted(domain_counts.items())),
        "by_mapping": dict(sorted(mapping_counts.items())),
    }
    # 指纹：基于"当前值 → 建议值"的逐字段变化，不依赖 normalized_* 列
    review_fields = [f"suggested_{field}" for field in fields]
    # 归一化结果指纹：基于最终写入内容（field_changes 的 before/after），
    # 绑定 confirmation 防止写入内容被篡改。
    suggested_records = [{"row_id": r.row_id, **{f"suggested_{field}": getattr(r, f"suggested_{field}") for field in fields}} for r in normalized_rows]
    return TerminologyReview(
        review_id=f"termreview_{uuid.uuid4().hex[:12]}",
        dataset_id=dataset_id,
        source_table=source_table,
        source_revision=source_revision,
        source_artifact_hash=source_artifact_hash,
        source_fingerprint=source_rows_fingerprint(records, fields),
        lexicon_fingerprint=lexicon_fingerprint(entries),
        normalized_fingerprint=source_rows_fingerprint(suggested_records, review_fields),
        write_fingerprint=_write_fingerprint(normalized_rows),
        domains=domains,
        fields=fields,
        summary=summary,
        rows=normalized_rows,
    )


def current_source_fingerprint(df: pd.DataFrame, fields: list[str]) -> str:
    """Calculate the apply-time source fingerprint using preview semantics."""

    if "row_id" not in df.columns:
        raise ValueError("当前数据集缺少 row_id，不能应用审查结果")
    missing = [field for field in fields if field not in df.columns]
    if missing:
        raise ValueError(f"当前数据集缺少预览字段: {missing}")
    return source_rows_fingerprint(_source_records(df, fields), fields)


def _write_fingerprint(rows: list[TerminologyNormalizedRow]) -> str:
    """归一化结果指纹：基于**最终将写入的内容**（field_changes 的 before/after 值）。

    绑定到 confirmation，防止审查 JSON 中 field_changes.after 被篡改后
    仍通过确认单绑定检查写入修改后的值。
    """
    import hashlib

    write_plan = []
    for row in rows:
        for fc in row.field_changes:
            write_plan.append((row.row_id, fc.field, fc.before, fc.after))
    raw = json.dumps(sorted(write_plan, key=lambda x: (x[0], x[1])), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def apply_review_fields(df: pd.DataFrame, review: TerminologyReview) -> pd.DataFrame:
    """就地替换用户确认的标准字段，生成新 revision 完整快照。

    - 基于 source revision 的完整副本；
    - 只修改 review.fields 声明的文本字段（rock_name / description）；
    - 未命中的单元格保持不变；row_id / hole_id / depth 等业务键与来源字段禁止修改。
    """

    if df["row_id"].isna().any() or df["row_id"].astype(str).duplicated().any():
        raise ValueError("当前数据集 row_id 非空唯一约束不满足")
    review_by_id = {row.row_id: row for row in review.rows}
    current_ids = set(df["row_id"].astype(str))
    if current_ids != set(review_by_id):
        raise ValueError("当前数据集行集合已变化，请重新生成术语规范化预览")
    invalid_fields = set(review.fields) - MUTABLE_FIELDS
    if invalid_fields:
        raise ValueError(f"定名审查不允许修改字段: {sorted(invalid_fields)}")

    result = df.copy()
    row_idx = {str(r): i for i, r in enumerate(result["row_id"].astype(str))}
    for row in review.rows:
        idx = row_idx.get(row.row_id)
        if idx is None:
            continue
        for fchange in row.field_changes:
            field = fchange.field
            if field not in MUTABLE_FIELDS:
                raise ValueError(f"定名审查不允许修改字段: {field}")
            result.at[idx, field] = fchange.after
    return result
