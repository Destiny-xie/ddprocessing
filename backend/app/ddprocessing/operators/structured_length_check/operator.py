"""Compare the three depth measures in a structured drillhole dataset."""

import math

import numpy as np
import pandas as pd

from app.ddprocessing.operators.quality_rules import ContractError, _compare_hole_lengths
from app.ddprocessing.schemas.quality import QualityIssue

LENGTH_INPUT_COLUMNS = {
    "hole_record": ("row_id", "hole_id", "total_depth"),
    "survey_record": ("row_id", "hole_id", "to_depth"),
    "sample_assay": ("row_id", "hole_id", "to_depth"),
}


def detect_structured_length_inconsistency(
    hole_record: pd.DataFrame,
    survey_record: pd.DataFrame,
    sample_assay: pd.DataFrame,
    tolerance_m: float = 0.05,
) -> tuple[list[QualityIssue], list[str], bool]:
    """Compare complete three-table coverage per hole and return uncovered holes."""
    if not math.isfinite(tolerance_m) or tolerance_m < 0:
        raise ContractError("孔长差异容差必须是非负有限数值。")
    sources = (
        ("sample_assay", sample_assay, "to_depth", "d1_sample_max_depth"),
        ("hole_record", hole_record, "total_depth", "d2_collar_total_depth"),
        ("survey_record", survey_record, "to_depth", "d3_survey_measured_depth"),
    )
    depths = []
    source_ids = {}
    all_holes: set[str] = set()

    for table_name, table, field, metric in sources:
        columns = LENGTH_INPUT_COLUMNS[table_name]
        if missing := set(columns) - set(table.columns):
            raise ContractError(f"{table_name} 缺少字段: {', '.join(sorted(missing))}")
        rows = table[list(columns)].dropna(subset=["hole_id"]).reset_index(drop=True)
        all_holes.update(rows["hole_id"])
        rows[field] = pd.to_numeric(rows[field], errors="coerce")
        rows = rows[np.isfinite(rows[field])]
        grouped = rows.groupby("hole_id", sort=True)[field]
        # Hole records are unique per hole. For measured intervals use the row
        # reaching the maximum depth, breaking ties by input order.
        selected = rows.loc[grouped.idxmax()].set_index("hole_id")
        source_ids[table_name] = selected["row_id"]
        depths.append(selected[field].rename(metric))

    comparable = pd.concat(depths, axis=1, join="inner").sort_index()
    issues = _compare_hole_lengths(comparable, tolerance_m)
    for issue in issues:
        issue.source_rows = {name: [str(ids.loc[issue.hole_id])] for name, ids in source_ids.items()}
    return issues, sorted(all_holes.difference(comparable.index)), not comparable.empty
