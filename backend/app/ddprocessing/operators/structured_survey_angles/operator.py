"""Check angle ranges on individual measurements in the standard survey table."""

import pandas as pd

from app.ddprocessing.operators.quality_rules import ContractError
from app.ddprocessing.schemas.quality import QualityIssue, QualityIssueLevel, QualityIssueType

SURVEY_INPUT_COLUMNS = ("row_id", "hole_id", "from_depth", "to_depth", "inclination", "azimuth")


def detect_structured_survey_angles(survey_record: pd.DataFrame) -> tuple[list[QualityIssue], bool]:
    """Check signed inclination and azimuth for every survey interval."""
    if missing := set(SURVEY_INPUT_COLUMNS) - set(survey_record.columns):
        raise ContractError(f"survey_record 缺少字段: {', '.join(sorted(missing))}")
    rows = survey_record[list(SURVEY_INPUT_COLUMNS)].dropna(subset=["hole_id"]).copy()
    for column in ("from_depth", "to_depth"):
        rows[column] = pd.to_numeric(rows[column], errors="coerce")
    issues = []
    comparable = False
    for column, lower, upper, inclusive in (
        ("inclination", -90, 90, "both"),
        ("azimuth", 0, 360, "left"),
    ):
        angles = pd.to_numeric(rows[column], errors="coerce")
        comparable |= bool(angles.notna().any())
        invalid = angles.notna() & ~angles.between(lower, upper, inclusive=inclusive)
        right_bracket = "]" if inclusive == "both" else ")"
        for row, angle in zip(rows.loc[invalid].itertuples(index=False), angles.loc[invalid], strict=True):
            issues.append(
                QualityIssue(
                    rule_id="SURVEY_XANGLE_002",
                    hole_id=str(row.hole_id),
                    from_depth=float(row.from_depth) if pd.notna(row.from_depth) else None,
                    to_depth=float(row.to_depth) if pd.notna(row.to_depth) else None,
                    issue_type=QualityIssueType.angle_out_of_range,
                    level=QualityIssueLevel.high,
                    detail=f"{column} = {angle}°，超出 [{lower}, {upper}{right_bracket} 范围",
                    suggested_action="暂停，需人工核对测斜数据和孔轨迹计算",
                    source_rows={"survey_record": [str(row.row_id)]},
                )
            )
    return issues, comparable
