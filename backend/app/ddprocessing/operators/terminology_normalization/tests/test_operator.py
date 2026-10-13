from __future__ import annotations

import pytest

from app.ddprocessing.operators.terminology_normalization import (
    lexicon_fingerprint,
    normalize_text,
    prepare_lexicon_entries,
    source_rows_fingerprint,
)


def test_normalize_text_is_leftmost_longest_and_auditable():
    entries = prepare_lexicon_entries(
        {
            "structure": {"破碎带": "碎裂岩带", "破碎": "碎裂"},
            "alteration": {"绢英岩化": "绢云母化"},
        }
    )

    result = normalize_text("强绢英岩化，见破碎带", entries)

    assert result.text == "强绢云母化，见碎裂岩带"
    assert [(item.source_term, item.target_term) for item in result.changes] == [
        ("绢英岩化", "绢云母化"),
        ("破碎带", "碎裂岩带"),
    ]


def test_existing_canonical_suffix_is_not_duplicated():
    entries = prepare_lexicon_entries({"mineral": {"黄铁": "黄铁矿"}})

    result = normalize_text("黄铁矿化与黄铁", entries)

    assert result.text == "黄铁矿化与黄铁矿"
    assert len(result.changes) == 1
    assert result.changes[0].start == 5


def test_noop_and_none_are_safe_and_reproducible():
    entries = prepare_lexicon_entries({"mineral": {"黄铁矿": "黄铁矿"}})

    first = normalize_text("黄铁矿", entries)
    second = normalize_text("黄铁矿", entries)

    assert first == second
    assert first.text == "黄铁矿"
    assert first.changes == ()
    assert normalize_text(None, entries).text is None


def test_conflicting_aliases_and_mapping_chains_fail_closed():
    with pytest.raises(ValueError, match="映射冲突"):
        prepare_lexicon_entries({"a": {"破碎带": "碎裂岩带"}, "b": {"破碎带": "断裂带"}})

    with pytest.raises(ValueError, match="非幂等映射链"):
        prepare_lexicon_entries({"a": {"A": "B", "B": "C"}})


def test_fingerprints_are_stable_and_change_with_inputs():
    entries = prepare_lexicon_entries({"mineral": {"黄铁": "黄铁矿"}})
    rows = [{"row_id": "r1", "description": "黄铁"}]

    assert lexicon_fingerprint(entries) == lexicon_fingerprint(entries)
    assert source_rows_fingerprint(rows, ["description"]) == source_rows_fingerprint(rows, ["description"])
    assert source_rows_fingerprint(rows, ["description"]) != source_rows_fingerprint([{"row_id": "r1", "description": "黄铁矿"}], ["description"])


# Named contract-matrix tests keep governance requirements executable and easy
# to locate; detailed edge cases live in the focused tests above.
def test_contract():
    assert normalize_text("黄铁", prepare_lexicon_entries({"mineral": {"黄铁": "黄铁矿"}})).text == "黄铁矿"


def test_typical():
    test_normalize_text_is_leftmost_longest_and_auditable()


def test_boundary():
    test_existing_canonical_suffix_is_not_duplicated()


def test_invalid_input_and_error():
    test_conflicting_aliases_and_mapping_chains_fail_closed()


def test_output_schema_and_semantics():
    result = normalize_text("破碎带", prepare_lexicon_entries({"structure": {"破碎带": "碎裂岩带"}}))
    assert result.text == "碎裂岩带" and result.changes[0].domain == "structure"


def test_input_mutation():
    mappings = {"structure": {"破碎带": "碎裂岩带"}}
    prepare_lexicon_entries(mappings)
    assert mappings == {"structure": {"破碎带": "碎裂岩带"}}


def test_reproducibility():
    test_fingerprints_are_stable_and_change_with_inputs()
