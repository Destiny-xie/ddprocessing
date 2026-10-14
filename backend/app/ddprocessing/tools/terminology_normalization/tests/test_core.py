from __future__ import annotations

import pandas as pd
import pytest

from app.ddprocessing.operators.terminology_normalization import prepare_lexicon_entries
from app.ddprocessing.tools.terminology_normalization.core import (
    apply_review_columns,
    build_terminology_review,
    current_source_fingerprint,
)

_HASH = "dummy-source-hash"


def _entries():
    return prepare_lexicon_entries(
        {
            "structure": {"破碎带": "碎裂岩带"},
            "mineral": {"黄铁": "黄铁矿"},
        }
    )


def _review_kwargs(dataset_id="ingestion_test", source_revision=1, source_artifact_hash=_HASH):
    return {
        "dataset_id": dataset_id,
        "source_table": "geology_interval",
        "source_revision": source_revision,
        "source_artifact_hash": source_artifact_hash,
    }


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
        **_review_kwargs(),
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
        **_review_kwargs(),
        domains=["structure", "mineral"],
        entries=_entries(),
    )

    row1 = review.rows[0]
    row2 = review.rows[1]
    assert row1.original_rock_name == "破碎带"
    assert row2.original_rock_name == "砂岩"
    assert row1.original_description == "含黄铁矿"
    assert row2.original_description == "见黄铁"
    assert row1.normalized_rock_name == "碎裂岩带"
    assert row2.normalized_rock_name == "砂岩"
    assert row1.normalized_description == "含黄铁矿"
    assert row2.normalized_description == "见黄铁矿"
    assert row1.suggested_name is None
    assert row1.parsed_elements is None


def test_change_detection_uses_normalized_columns():
    """已含 normalized_* 列（上次 apply 结果）时，同一词典再次 preview 无变化。

    affected_rows=0 触发 no_changes（binding 判定依据）。
    term_replacement_count 表示"词典匹配次数"，即使与已规范值一致也可能 >0，
    但它不参与 no_changes 判定——真正的变化判定看 affected_rows。
    """
    df = pd.DataFrame(
        [
            {"row_id": "r1", "rock_name": "破碎带", "description": "含黄铁矿", "normalized_rock_name": "碎裂岩带", "normalized_description": "含黄铁矿"},
            {"row_id": "r2", "rock_name": "砂岩", "description": "见黄铁", "normalized_rock_name": "砂岩", "normalized_description": "见黄铁矿"},
        ]
    )
    review = build_terminology_review(
        df,
        **_review_kwargs(source_revision=2),
        domains=["structure", "mineral"],
        entries=_entries(),
    )
    # 已规范列与词典结果一致 → 无受影响行（no_changes）
    assert review.summary["affected_rows"] == 0


def test_change_detection_when_lexicon_changed():
    """词典变化导致不同规范化值 → 允许产生新变化。"""
    df = pd.DataFrame(
        [
            {"row_id": "r1", "rock_name": "破碎带", "normalized_rock_name": "碎裂岩带"},
        ]
    )
    # 新词典：破碎带→断裂带（与已规范值不同）
    new_entries = prepare_lexicon_entries({"structure": {"破碎带": "断裂带"}})
    review = build_terminology_review(
        df,
        **_review_kwargs(source_revision=2),
        domains=["structure"],
        entries=new_entries,
    )
    assert review.summary["affected_rows"] == 1


def test_current_fingerprint_detects_stale_preview():
    source = pd.DataFrame([{"row_id": "r1", "rock_name": "破碎带"}])
    review = build_terminology_review(
        source,
        **_review_kwargs(),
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
            **_review_kwargs(),
            domains=["structure"],
            entries=_entries(),
        )
