"""Business logic for terminology-normalization review artifacts."""

from __future__ import annotations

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
    TerminologyNormalizedRow,
    TerminologyReview,
)

TEXT_FIELDS = ("rock_name", "description")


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
    source_version: int | None,
    domains: list[str],
    entries: tuple[LexiconEntry, ...],
) -> TerminologyReview:
    """Create a deterministic, fully auditable preview without mutating ``df``."""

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

    for source in records:
        row_changes: list[TerminologyChangeRecord] = []
        output_values: dict[str, str | None] = {}
        lexical_changed = False
        any_changed = False
        for field in fields:
            result = normalize_text(source[field], entries)
            output_values[f"original_{field}"] = None if source[field] is None else str(source[field])
            output_values[f"normalized_{field}"] = result.text
            original = None if source[field] is None else str(source[field])
            any_changed = any_changed or result.text != original
            lexical_changed = lexical_changed or bool(result.changes)
            for change in result.changes:
                row_changes.append(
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
        if any_changed:
            affected_rows += 1
            if not lexical_changed:
                format_only_rows += 1
        normalized_rows.append(
            TerminologyNormalizedRow(
                row_id=str(source["row_id"]),
                original_rock_name=output_values.get("original_rock_name"),
                original_description=output_values.get("original_description"),
                normalized_rock_name=output_values.get("normalized_rock_name"),
                normalized_description=output_values.get("normalized_description"),
                changes=row_changes,
            )
        )

    summary = {
        "row_count": len(df),
        "affected_rows": affected_rows,
        "term_replacement_count": sum(mapping_counts.values()),
        "format_only_rows": format_only_rows,
        "by_domain": dict(sorted(domain_counts.items())),
        "by_mapping": dict(sorted(mapping_counts.items())),
    }
    normalized_fields = [f"normalized_{field}" for field in fields]
    normalized_records = [row.model_dump(mode="python") for row in normalized_rows]
    return TerminologyReview(
        review_id=f"termreview_{uuid.uuid4().hex[:12]}",
        dataset_id=dataset_id,
        source_version=source_version,
        source_fingerprint=source_rows_fingerprint(records, fields),
        lexicon_fingerprint=lexicon_fingerprint(entries),
        normalized_fingerprint=source_rows_fingerprint(normalized_records, normalized_fields),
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


def apply_review_columns(df: pd.DataFrame, review: TerminologyReview) -> pd.DataFrame:
    """Add normalized columns from an approved review while preserving originals."""

    if df["row_id"].isna().any() or df["row_id"].astype(str).duplicated().any():
        raise ValueError("当前数据集 row_id 非空唯一约束不满足")
    review_by_id = {row.row_id: row for row in review.rows}
    current_ids = set(df["row_id"].astype(str))
    if current_ids != set(review_by_id):
        raise ValueError("当前数据集行集合已变化，请重新生成术语规范化预览")

    result = df.copy()
    row_ids = result["row_id"].astype(str)
    if "rock_name" in review.fields:
        result["normalized_rock_name"] = row_ids.map(lambda row_id: review_by_id[row_id].normalized_rock_name)
    if "description" in review.fields:
        result["normalized_description"] = row_ids.map(lambda row_id: review_by_id[row_id].normalized_description)
    return result
