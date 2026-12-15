import pandas as pd
import pytest

from app.ddprocessing.operators.quality_rules import ContractError
from app.ddprocessing.operators.structured_survey_angles.operator import detect_structured_survey_angles
from app.ddprocessing.schemas.quality import QualityIssueLevel, QualityIssueType


@pytest.fixture
def table():
    return pd.DataFrame([
        ("first", "01", 0, 10, -90, 0),
        ("upper", "01", 10, 20, 90, 359.9),
        ("invalid", "01", 20, 30, 91, 360),
    ], columns=["row_id", "hole_id", "from_depth", "to_depth", "inclination", "azimuth"])


def test_contract(table):
    issues, comparable = detect_structured_survey_angles(table)
    assert comparable and all(issue.issue_type == QualityIssueType.angle_out_of_range for issue in issues)


def test_typical(table):
    assert detect_structured_survey_angles(table.iloc[:2]) == ([], True)


def test_boundary(table):
    assert detect_structured_survey_angles(table.iloc[:0]) == ([], False)


def test_invalid_input_and_error(table):
    with pytest.raises(ContractError, match="survey_record.*azimuth") as error:
        detect_structured_survey_angles(table.drop(columns="azimuth"))
    assert error.value.error_code == "QC_OPERATOR_INPUT_INVALID"


def test_output_schema_and_semantics(table):
    issues, _ = detect_structured_survey_angles(table)
    assert {issue.level for issue in issues} == {QualityIssueLevel.high}
    assert all(issue.source_rows == {"survey_record": ["invalid"]} for issue in issues)


def test_input_mutation(table):
    original = table.copy(deep=True)
    detect_structured_survey_angles(table)
    pd.testing.assert_frame_equal(table, original)


def test_reproducibility(table):
    assert detect_structured_survey_angles(table) == detect_structured_survey_angles(table.copy())


def test_nan_inf(table):
    one = table.iloc[:1].assign(inclination=float("nan"), azimuth=float("inf"))
    issues, comparable = detect_structured_survey_angles(one)
    assert comparable and len(issues) == 1 and "azimuth" in issues[0].detail


def test_dtype(table):
    assert detect_structured_survey_angles(table) == detect_structured_survey_angles(table.astype(str))


def test_numeric_tolerance(table):
    inside = table.iloc[:1].assign(inclination=89.999, azimuth=359.999)
    outside = inside.assign(inclination=90.001, azimuth=-0.001)
    assert detect_structured_survey_angles(inside) == ([], True)
    assert len(detect_structured_survey_angles(outside)[0]) == 2


def test_boundary_stability(table):
    inside = table.iloc[:1].assign(inclination=90, azimuth=0)
    outside = inside.assign(azimuth=360)
    assert detect_structured_survey_angles(inside) == ([], True)
    assert len(detect_structured_survey_angles(outside)[0]) == 1


def test_golden_or_reference_validation(table):
    # Manual classification: [-90, 0] and [90, 359.9] pass, [91, 360] fails both.
    issues, comparable = detect_structured_survey_angles(table)
    assert comparable and len(issues) == 2
    assert all(issue.from_depth == 20 and issue.to_depth == 30 for issue in issues)


def test_profile_version(table):
    table["x_angle"] = "200"
    table["z_angle"] = "200"
    assert detect_structured_survey_angles(table.iloc[:2]) == ([], True)


def test_known_failure_cases(table):
    missing = table.iloc[:1].assign(inclination="unknown", azimuth="")
    assert detect_structured_survey_angles(missing) == ([], False)
