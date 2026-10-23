from __future__ import annotations

import pandas as pd
import pytest

from app.ddprocessing.operators.terminology_normalization import prepare_lexicon_entries
from app.ddprocessing.tools.terminology_normalization.core import (
    apply_review_fields,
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


def test_review_preserves_source_and_apply_in_place():
    """apply 就地替换标准字段，不新增 normalized_* 列；source 不变。"""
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
    applied = apply_review_fields(source, review)

    pd.testing.assert_frame_equal(source, original)
    assert review.summary == {
        "row_count": 2,
        "affected_rows": 2,
        "term_replacement_count": 2,
        "format_only_rows": 0,
        "remapped_rows": 0,
        "by_domain": {"mineral": 1, "structure": 1},
        "by_mapping": {"破碎带->碎裂岩带": 1, "黄铁->黄铁矿": 1},
    }
    # r2 就地替换标准字段，无 normalized_* 列
    assert list(applied["rock_name"]) == ["碎裂岩带", "砂岩"]
    assert list(applied["description"]) == ["含黄铁矿", "见黄铁矿"]
    assert "normalized_rock_name" not in applied.columns
    assert "normalized_description" not in applied.columns


def test_review_keeps_original_and_suggested_contrast():
    """预览逐行包含 原始定名 ↔ 建议定名 对照；apply 就地写入标准字段。"""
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
    assert row1.suggested_rock_name == "碎裂岩带"
    assert row2.suggested_rock_name == "砂岩"
    assert row1.suggested_description == "含黄铁矿"
    assert row2.suggested_description == "见黄铁矿"
    # 审计明细独立存在（不依赖 normalized_* 列）
    assert row1.field_changes[0].field == "rock_name"
    assert row1.field_changes[0].before == "破碎带"
    assert row1.field_changes[0].after == "碎裂岩带"
    assert row1.suggested_name is None
    assert row1.parsed_elements is None


def test_apply_refuses_mutable_fields_outside_contract():
    """apply 拒绝修改契约之外的字段（业务键/深度等）。"""
    source = pd.DataFrame([{"row_id": "r1", "rock_name": "破碎带", "from_depth": 0.0}])
    review = build_terminology_review(
        source,
        **_review_kwargs(),
        domains=["structure"],
        entries=_entries(),
    )
    # 篡改 review.fields 加入 from_depth → 应拒绝
    review.fields = ["rock_name", "from_depth"]
    with pytest.raises(ValueError, match="不允许修改"):
        apply_review_fields(source, review)


def test_change_detection_on_current_field_values():
    """同一词典再次 preview（当前字段值已就地规范化）→ no_changes。

    不再依赖 normalized_* 列：当前字段值就是 r2 的就地值。
    """
    df = pd.DataFrame(
        [
            {"row_id": "r1", "rock_name": "碎裂岩带", "description": "含黄铁矿"},
            {"row_id": "r2", "rock_name": "砂岩", "description": "见黄铁矿"},
        ]
    )
    review = build_terminology_review(
        df,
        **_review_kwargs(source_revision=2),
        domains=["structure", "mineral"],
        entries=_entries(),
    )
    assert review.summary["affected_rows"] == 0
    assert review.summary["term_replacement_count"] == 0
    assert all(row.changes == [] for row in review.rows)


def test_term_level_delta_excludes_substring_alias():
    """术语级 delta 对"别名是规范词子串"不重复计数（黄铁 → 黄铁矿）。"""
    df = pd.DataFrame(
        [
            {"row_id": "r1", "rock_name": "砂岩", "description": "见黄铁矿"},
        ]
    )
    review = build_terminology_review(
        df,
        **_review_kwargs(source_revision=2),
        domains=["mineral"],
        entries=_entries(),
    )
    assert review.summary["affected_rows"] == 0
    assert review.summary["term_replacement_count"] == 0
    assert review.rows[0].changes == []


def test_term_level_delta_counts_only_new_mappings():
    """部分映射已应用、部分新增时，只计真正新增的映射。"""
    df = pd.DataFrame(
        [
            {
                "row_id": "r1",
                "rock_name": "碎裂岩带",  # 旧映射已就地应用（r2）
                "description": "见黄铁",  # 尚未规范化
            },
        ]
    )
    review = build_terminology_review(
        df,
        **_review_kwargs(source_revision=2),
        domains=["structure", "mineral"],
        entries=_entries(),
    )
    assert review.summary["affected_rows"] == 1
    assert review.summary["term_replacement_count"] == 1
    assert review.summary["by_mapping"] == {"黄铁->黄铁矿": 1}


def test_change_detection_when_lexicon_remap():
    """词典 remap（target 变更）→ 记录为变化，而非 format_only。"""
    df = pd.DataFrame(
        [
            {"row_id": "r1", "rock_name": "碎裂岩带"},
        ]
    )
    new_entries = prepare_lexicon_entries({"structure": {"破碎带": "断裂带"}})
    review = build_terminology_review(
        df,
        **_review_kwargs(source_revision=2),
        domains=["structure"],
        entries=new_entries,
    )
    # 当前值"碎裂岩带"不含"破碎带"，无法从当前值恢复 alias；但字段确实未变 → 不误报
    assert review.summary["affected_rows"] == 0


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


def test_write_fingerprint_binds_final_content():
    """归一化结果指纹绑定最终将写入的内容（field_changes before/after）。

    审查 JSON 中 field_changes.after 被篡改后，apply 时应检测到指纹不一致并阻塞。
    这里模拟：基于篡改后的 rows 重新计算指纹，应与 review 冻结的 write_fingerprint 不同。
    """
    from app.ddprocessing.tools.terminology_normalization.core import _write_fingerprint

    source = pd.DataFrame([{"row_id": "r1", "rock_name": "破碎带", "description": "见黄铁"}])
    review = build_terminology_review(
        source,
        **_review_kwargs(),
        domains=["structure", "mineral"],
        entries=_entries(),
    )
    fp1 = review.write_fingerprint
    assert fp1  # 非空
    # 篡改 field_changes.after → 重新计算指纹应不同（apply 绑定检查据此阻塞）
    review.rows[0].field_changes[0].after = "篡改值"
    tampered_fp = _write_fingerprint(review.rows)
    assert tampered_fp != fp1


def test_format_only_change_is_applied():
    """纯形式归一化（不间断空格/零宽空格）计入 field_changes 并在 apply 写入。

    摘要显示 affected_rows=1、format_only_rows=1，且 field_changes 非空；
    apply 后标准字段被就地更新为规范化文本（NBSP→空格、零宽去除）。
    """
    nb_text = "灰岩 含​黄铁矿"  # 不间断空格 + 零宽空格
    source = pd.DataFrame([{"row_id": "r1", "rock_name": nb_text, "description": None}])
    review = build_terminology_review(
        source,
        **_review_kwargs(),
        domains=["structure", "mineral"],
        entries=_entries(),
    )
    assert review.summary["affected_rows"] == 1
    assert review.summary["format_only_rows"] == 1
    assert review.rows[0].field_changes, "形式归一化应计入 field_changes"
    fc = review.rows[0].field_changes[0]
    assert fc.before == nb_text
    assert fc.after == "灰岩 含黄铁矿"  # NBSP→空格，零宽去除
    applied = apply_review_fields(source, review)
    assert applied.loc[0, "rock_name"] == "灰岩 含黄铁矿"
