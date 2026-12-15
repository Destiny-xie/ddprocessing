import pandas as pd
import pytest

from app.ddprocessing.operators.quality_rules import ContractError
from app.ddprocessing.operators.structured_length_check.operator import detect_structured_length_inconsistency
from app.ddprocessing.schemas.quality import QualityIssueLevel


@pytest.fixture
def tables():
    return (
        pd.DataFrame([{"row_id": "h", "hole_id": "01", "total_depth": "100.00"}]),
        pd.DataFrame([
            {"row_id": "s_first", "hole_id": "01", "to_depth": "10"},
            {"row_id": "s_last", "hole_id": "01", "to_depth": "98"},
        ]),
        pd.DataFrame([
            {"row_id": "a_last", "hole_id": "01", "to_depth": "99.9"},
            {"row_id": "a_first", "hole_id": "01", "to_depth": "9"},
        ]),
    )


def test_contract(tables):
    issues, uncovered, comparable = detect_structured_length_inconsistency(*tables)
    assert comparable and uncovered == []
    assert issues[0].rule_id == "LENGTH_CONSISTENCY_001"


def test_typical(tables):
    issues, _, _ = detect_structured_length_inconsistency(*tables)
    assert len(issues) == 1 and issues[0].level == QualityIssueLevel.medium


def test_boundary(tables):
    assert detect_structured_length_inconsistency(*(table.iloc[:0] for table in tables)) == ([], [], False)


def test_invalid_input_and_error(tables):
    with pytest.raises(ContractError, match="hole_record.*total_depth") as error:
        detect_structured_length_inconsistency(tables[0].drop(columns="total_depth"), *tables[1:])
    assert error.value.error_code == "QC_OPERATOR_INPUT_INVALID"


def test_output_schema_and_semantics(tables):
    issue, = detect_structured_length_inconsistency(*tables)[0]
    assert issue.hole_id == "01"
    assert issue.source_rows == {"sample_assay": ["a_last"], "hole_record": ["h"], "survey_record": ["s_last"]}


def test_input_mutation(tables):
    before = [table.copy(deep=True) for table in tables]
    detect_structured_length_inconsistency(*tables)
    for original, after in zip(before, tables, strict=True):
        pd.testing.assert_frame_equal(original, after)


def test_reproducibility(tables):
    original = detect_structured_length_inconsistency(*tables)
    assert original == detect_structured_length_inconsistency(*(table.iloc[::-1] for table in tables))


def test_nan_inf(tables):
    tables[1]["to_depth"] = ["NaN", "inf"]
    assert detect_structured_length_inconsistency(*tables) == ([], ["01"], False)


def test_dtype(tables):
    numeric = [table.assign(**{field: table[field].astype(float)}) for table, field in zip(tables, ["total_depth", "to_depth", "to_depth"], strict=True)]
    assert detect_structured_length_inconsistency(*tables) == detect_structured_length_inconsistency(*numeric)


def test_numeric_tolerance(tables):
    with pytest.raises(ContractError, match="容差"):
        detect_structured_length_inconsistency(*tables, tolerance_m=-1.0)


def test_boundary_stability(tables):
    assert detect_structured_length_inconsistency(*tables, tolerance_m=2.0)[0][0].level == QualityIssueLevel.low
    assert detect_structured_length_inconsistency(*tables, tolerance_m=1.999)[0][0].level == QualityIssueLevel.medium


def test_golden_or_reference_validation(tables):
    # Hand calculation for terminal depths 99.9, 100 and 98 m.
    issue, = detect_structured_length_inconsistency(*tables)[0]
    assert "最大差异 2.00m" in issue.detail
    assert "D3_形态表最大深度=98.0m" in issue.detail


def test_profile_version(tables):
    # The structured survey profile uses the interval endpoint.
    tables[1]["measured_depth"] = "100"
    result = detect_structured_length_inconsistency(*tables)[0][0]
    assert "D3_形态表最大深度=98.0m" in result.detail


def test_known_failure_cases(tables):
    extra = pd.DataFrame([{"row_id": "a_other", "hole_id": "02", "to_depth": "5"}])
    issues, uncovered, comparable = detect_structured_length_inconsistency(*tables[:2], pd.concat([tables[2], extra]))
    assert comparable and uncovered == ["02"]
    assert {issue.hole_id for issue in issues} == {"01"}
