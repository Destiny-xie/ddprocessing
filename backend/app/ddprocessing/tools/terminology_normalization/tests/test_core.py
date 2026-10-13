from __future__ import annotations

import pandas as pd
import pytest

from app.ddprocessing.operators.terminology_normalization import prepare_lexicon_entries
from app.ddprocessing.tools.terminology_normalization.core import (
    apply_review_columns,
    build_terminology_review,
    current_source_fingerprint,
)


def _entries():
    return prepare_lexicon_entries(
        {
            "structure": {"破碎带": "碎裂岩带"},
            "mineral": {"黄铁": "黄铁矿"},
        }
    )


def test_review_preserves_source_and_apply_adds_columns():
    source = pd.DataFrame(
        [
            {"row_id": "r1", "rock_name": "破碎带", "description": "含黄铁矿"},
            {"row_id": "r2", "rock_name": "砂岩", "description": "见黄铁"},
        ]
    )
    original = source.copy(deep=True)

    review = build_terminology_review(
        source,
        dataset_id="ingestion_test",
        source_version=1,
        domains=["structure", "mineral"],
        entries=_entries(),
    )
    applied = apply_review_columns(source, review)

    pd.testing.assert_frame_equal(source, original)
    assert review.summary == {
        "row_count": 2,
        "affected_rows": 2,
        "term_replacement_count": 2,
        "format_only_rows": 0,
        "by_domain": {"mineral": 1, "structure": 1},
        "by_mapping": {"破碎带->碎裂岩带": 1, "黄铁->黄铁矿": 1},
    }
    assert list(applied["rock_name"]) == ["破碎带", "砂岩"]
    assert list(applied["normalized_rock_name"]) == ["碎裂岩带", "砂岩"]
    assert list(applied["normalized_description"]) == ["含黄铁矿", "见黄铁矿"]


def test_review_keeps_original_and_normalized_contrast_fields():
    """预览逐行包含 原始定名↔规范化定名 对照，且 apply 不改变这些字段语义。"""
    source = pd.DataFrame(
        [
            {"row_id": "r1", "rock_name": "破碎带", "description": "含黄铁矿"},
            {"row_id": "r2", "rock_name": "砂岩", "description": "见黄铁"},
        ]
    )
    review = build_terminology_review(
        source,
        dataset_id="ingestion_test",
        source_version=1,
        domains=["structure", "mineral"],
        entries=_entries(),
    )

    row1 = review.rows[0]
    row2 = review.rows[1]
    # 原始字段保留
    assert row1.original_rock_name == "破碎带"
    assert row2.original_rock_name == "砂岩"
    assert row1.original_description == "含黄铁矿"
    assert row2.original_description == "见黄铁"
    # 规范化字段对照
    assert row1.normalized_rock_name == "碎裂岩带"
    assert row2.normalized_rock_name == "砂岩"
    assert row1.normalized_description == "含黄铁矿"
    assert row2.normalized_description == "见黄铁矿"
    # 预留接口字段默认空
    assert row1.suggested_name is None
    assert row1.parsed_elements is None


def test_current_fingerprint_detects_stale_preview():
    source = pd.DataFrame([{"row_id": "r1", "rock_name": "破碎带"}])
    review = build_terminology_review(
        source,
        dataset_id="ingestion_test",
        source_version=1,
        domains=["structure"],
        entries=_entries(),
    )
    changed = source.copy()
    changed.loc[0, "rock_name"] = "断层"

    assert current_source_fingerprint(source, review.fields) == review.source_fingerprint
    assert current_source_fingerprint(changed, review.fields) != review.source_fingerprint


@pytest.mark.parametrize(
    "frame,error",
    [
        (pd.DataFrame([{"rock_name": "破碎带"}]), "row_id"),
        (pd.DataFrame([{"row_id": "r1", "other": "破碎带"}]), "rock_name"),
        (pd.DataFrame([{"row_id": "r1", "rock_name": "A"}, {"row_id": "r1", "rock_name": "B"}]), "唯一"),
    ],
)
def test_review_preconditions_fail_closed(frame, error):
    with pytest.raises(ValueError, match=error):
        build_terminology_review(
            frame,
            dataset_id="ingestion_test",
            source_version=1,
            domains=["structure"],
            entries=_entries(),
        )
