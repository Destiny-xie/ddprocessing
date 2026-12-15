"""Rule routing and QC calculation for in-memory structured drillhole tables."""

from dataclasses import dataclass
from typing import Literal

import pandas as pd

from app.ddprocessing.operators.preprocessing import compute_sample_length, standardize_depth_types
from app.ddprocessing.operators.quality_rules import (
    calc_adjacent_interval_delta,
    detect_collar_coordinate_nulls,
    detect_collar_coordinate_zscore_outliers,
    detect_coord_anomaly,
    detect_core_gt_sample,
    detect_depth_gap_from_delta,
    detect_depth_overlap_from_delta,
    detect_invalid_depth_order,
    detect_sample_length_mismatch,
)
from app.ddprocessing.operators.structured_length_check import LENGTH_INPUT_COLUMNS, detect_structured_length_inconsistency
from app.ddprocessing.operators.structured_survey_angles import SURVEY_INPUT_COLUMNS, detect_structured_survey_angles
from app.ddprocessing.operators.summarize_qc_results import summarize_qc_results
from app.ddprocessing.schemas.quality import QualityIssue, QualityIssueType, QualityReport, QualityRuleRun, QualityTableSource

_LOCATION = ("row_id", "hole_id")
_INTERVAL = (*_LOCATION, "from_depth", "to_depth")
_COORDS = (*_LOCATION, "x", "y", "z")


@dataclass(frozen=True)
class CheckRule:
    report_key: str
    fields: dict[str, tuple[str, ...]]
    default_parameters: tuple[tuple[str, float], ...] = ()


RULES = {
    "sample_length": CheckRule("check_sample_length", {"sample_assay": (*_INTERVAL, "sample_length")}, (("tolerance_m", 0.01),)),
    "depth_overlap": CheckRule("check_depth_overlap", {"geology_interval": _INTERVAL}, (("tolerance_m", 0.01),)),
    "depth_gap": CheckRule("check_depth_gap", {"geology_interval": _INTERVAL}, (("tolerance_m", 0.01),)),
    "invalid_depth_order": CheckRule("check_invalid_depth_order", {"sample_assay": _INTERVAL}),
    "core_gt_sample": CheckRule("check_core_gt_sample", {"sample_assay": (*_INTERVAL, "sample_length", "core_length")}, (("tolerance_m", 0.01),)),
    "coord_anomaly": CheckRule("check_coord_anomaly", {"hole_record": _COORDS}),
    "angle_out_of_range": CheckRule("check_angle_out_of_range", {"survey_record": SURVEY_INPUT_COLUMNS}),
    "length_inconsistency": CheckRule(
        "check_length_inconsistency",
        LENGTH_INPUT_COLUMNS,
        (("tolerance_m", 0.05),),
    ),
    "coord_nulls": CheckRule("check_collar_coordinate_nulls", {"hole_record": _COORDS}),
    "coord_outliers": CheckRule("check_collar_coordinate_outliers", {"hole_record": _COORDS}, (("z_threshold", 3.0),)),
}


def build_report(
    dataset_id: str,
    results: dict[str, list[QualityIssue]],
    status: Literal["completed", "partial"],
    rule_status: dict[str, QualityRuleRun],
) -> QualityReport:
    return QualityReport(
        dataset_id=dataset_id,
        issues=[issue for group in results.values() for issue in group],
        summary=summarize_qc_results(results),
        status=status,
        rule_status=rule_status,
    )


def _attach_source_rows(issues: list[QualityIssue], table: pd.DataFrame, table_name: str) -> None:
    rows_by_hole = table.groupby("hole_id", sort=False)
    for issue in issues:
        rows = rows_by_hole.get_group(issue.hole_id)
        if issue.issue_type == QualityIssueType.depth_gap:
            rows = rows[(rows["to_depth"] == issue.from_depth) | (rows["from_depth"] == issue.to_depth)]
        elif issue.from_depth is not None:
            rows = rows[(rows["from_depth"] == issue.from_depth) & (rows["to_depth"] == issue.to_depth)]
        issue.source_rows = {table_name: rows["row_id"].astype(str).tolist()}
        if issue.machine_fixable:
            issue.machine_fixable = False
            issue.suggested_action = "核对标准表来源行后修正并重新接入。"


def _execute_rule(
    rule_id: str,
    tables: dict[str, pd.DataFrame],
    run: QualityRuleRun,
) -> list[QualityIssue]:
    if rule_id == "length_inconsistency":
        issues, run.uncovered_holes, comparable = detect_structured_length_inconsistency(**tables, **run.parameters)
        if not comparable:
            run.status = "skipped_not_applicable"
            run.message = "没有同时具备三个有限深度值的钻孔。"
        return issues

    (table_name, table), = tables.items()
    if rule_id == "angle_out_of_range":
        issues, comparable = detect_structured_survey_angles(table)
        if not comparable:
            run.status = "skipped_not_applicable"
            run.message = "没有可比较的测斜角值。"
        return issues

    table = standardize_depth_types(table)
    if rule_id in {"sample_length", "core_gt_sample", "invalid_depth_order"}:
        columns = [column for column in RULES[rule_id].fields[table_name] if column not in _LOCATION]
        if table[columns].dropna().empty:
            run.status = "skipped_not_applicable"
            run.message = "没有可比较的样品深度或长度。"
            return []
    if rule_id == "coord_outliers":
        points = table[["x", "y", "z"]].apply(pd.to_numeric, errors="coerce").dropna()
        if len(points) < 3:
            run.status = "skipped_not_applicable"
            run.message = "坐标离群检查至少需要三条完整孔口坐标。"
            return []
    if rule_id in {"depth_gap", "depth_overlap"}:
        delta = calc_adjacent_interval_delta(table)
        if delta.empty or not delta["delta"].notna().any():
            run.status = "skipped_not_applicable"
            run.message = "没有可比较的相邻区间。"
            return []
        detector = detect_depth_gap_from_delta if rule_id == "depth_gap" else detect_depth_overlap_from_delta
        issues = detector(delta, **run.parameters)
    elif rule_id == "sample_length":
        issues = detect_sample_length_mismatch(compute_sample_length(table, **run.parameters), **run.parameters)
    else:
        detectors = {
            "invalid_depth_order": detect_invalid_depth_order,
            "core_gt_sample": detect_core_gt_sample,
            "coord_anomaly": detect_coord_anomaly,
            "coord_nulls": detect_collar_coordinate_nulls,
            "coord_outliers": detect_collar_coordinate_zscore_outliers,
        }
        issues = detectors[rule_id](table, **run.parameters)

    _attach_source_rows(issues, table, table_name)
    return issues


def check_rule(
    rule_id: str,
    tables: dict[str, pd.DataFrame],
    sources: dict[str, QualityTableSource],
    read_errors: dict[str, tuple[str, str]],
    tolerance_m: float | None,
) -> tuple[list[QualityIssue], QualityRuleRun]:
    rule = RULES[rule_id]
    parameters = dict(rule.default_parameters)
    if tolerance_m is not None and "tolerance_m" in parameters:
        parameters["tolerance_m"] = tolerance_m
    run = QualityRuleRun(status="executed", required_tables=tuple(rule.fields), sources=sources, parameters=parameters)
    if read_errors:
        run.status = "failed" if any(status == "failed" for status, _ in read_errors.values()) else "blocked_missing_table"
        run.error_code = "QC_TABLE_READ_FAILED" if run.status == "failed" else "QC_TABLE_MISSING"
        run.message = "；".join(message for _, message in read_errors.values())
        return [], run

    missing = []
    for name, fields in rule.fields.items():
        if missing_columns := set(fields) - set(tables[name].columns):
            missing.append(f"{name}: {', '.join(sorted(missing_columns))}")
    if missing:
        run.status = "failed"
        run.error_code = "QC_REQUIRED_FIELDS_MISSING"
        run.message = "缺少必填字段 " + "；".join(missing)
        return [], run
    empty = [name for name, table in tables.items() if table.empty]
    if empty:
        run.status = "skipped_not_applicable"
        run.message = f"没有输入记录：{', '.join(empty)}"
        return [], run
    invalid_identity = [
        name
        for name, table in tables.items()
        if table[["row_id", "hole_id"]].isna().any().any() or table["row_id"].duplicated().any()
    ]
    if invalid_identity:
        run.status = "failed"
        run.error_code = "QC_ROW_ID_INVALID"
        run.message = f"行 ID 或孔号缺失，或行 ID 重复：{', '.join(invalid_identity)}"
        return [], run

    try:
        return _execute_rule(rule_id, tables, run), run
    except (KeyError, TypeError, ValueError) as exc:
        run.status = "failed"
        run.error_code = "QC_RULE_EXECUTION_FAILED"
        run.message = f"规则执行失败：{exc}"
        return [], run
