"""
run_quality_check — 全面质控检测 Tool

对数据集执行全部 11 项质控检测，输出分级汇总报告。
内部编排所有检测算子 + 汇总算子。

六段式:
  Input Adapter:  load_dataset(dataset_id) → DataFrame
  Validation:     检查必填列存在
  Processing:     11 项检测 + 汇总
  Operator Calls: 所有检测算子 + summarize_qc_results
  Result Assembly: 格式化为 Agent 可读报告
  Output:         保存 QualityReport JSON + 返回展示文本
"""

from langchain_core.tools import tool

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
    detect_length_inconsistency,
    detect_sample_length_mismatch,
    detect_survey_angle_ranges,
)
from app.ddprocessing.operators.summarize_qc_results import summarize_qc_results
from app.ddprocessing.repositories.dataset_repository import load_dataset
from app.ddprocessing.repositories.result_repository import save_quality_report
from app.ddprocessing.schemas.quality import QualityReport


def _prep(df):
    """数据预处理：标准化深度 + 计算样长。"""
    df = standardize_depth_types(df)
    return compute_sample_length(df)


def _format_qc_report(results: dict, summary) -> str:
    """格式化质控报告为 Agent 可读文本。"""
    lines = [
        "## 质控检测报告\n",
        f"**总计**: {summary.total_issues} 项异常",
        f"- Fatal: {summary.fatal_count} 项",
        f"- High: {summary.high_count} 项",
        f"- Medium: {summary.medium_count} 项",
        f"- Low: {summary.low_count} 项\n",
    ]

    # 按可自动修复/需人工处理分组
    fixable = []
    manual = []
    for rule_name, issues in results.items():
        for issue in issues:
            entry = f"[{issue.level.value.upper()}] {issue.hole_id}: {issue.detail}"
            if issue.machine_fixable:
                fixable.append(entry)
            else:
                manual.append(entry)

    if fixable:
        lines.append("### ✅ 可自动修复（{len(fixable)} 项）")
        lines.extend(f"- {e}" for e in fixable)
        lines.append("")

    if manual:
        lines.append("### ⚠️ 需人工处理（{len(manual)} 项）")
        lines.extend(f"- {e}" for e in manual)
        lines.append("")

    return "\n".join(lines)


@tool
def run_quality_check(dataset_id: str | None = None) -> dict:
    """对数据集执行全部 11 项质控检测，输出分级汇总报告。

    覆盖: 样长偏差、深度重叠、深度间隙、深度逆序、岩心超长、
          坐标异常、角度异常、三表孔长不一致、坐标缺失、坐标离群、测斜角。

    Args:
        dataset_id: 数据集标识（可选，默认从 state 读取）
    """
    df = load_dataset(dataset_id)
    df = _prep(df)
    delta_df = calc_adjacent_interval_delta(df)

    results = {
        "check_sample_length": detect_sample_length_mismatch(df),
        "check_depth_overlap": detect_depth_overlap_from_delta(delta_df),
        "check_depth_gap": detect_depth_gap_from_delta(delta_df),
        "check_invalid_depth_order": detect_invalid_depth_order(df),
        "check_core_gt_sample": detect_core_gt_sample(df),
        "check_coord_anomaly": detect_coord_anomaly(df),
        "check_angle_out_of_range": detect_survey_angle_ranges(df),
        "check_length_inconsistency": detect_length_inconsistency(df),
        "check_collar_coordinate_nulls": detect_collar_coordinate_nulls(df),
        "check_collar_coordinate_outliers": detect_collar_coordinate_zscore_outliers(df),
    }

    all_issues = []
    for issues in results.values():
        all_issues.extend(issues)

    summary = summarize_qc_results(results)
    report_id = save_quality_report(
        QualityReport(
            dataset_id=dataset_id or "default",
            issues=all_issues,
            summary=summary,
        )
    )

    display = _format_qc_report(results, summary)

    return {
        "summary": summary.model_dump(mode="json"),
        "report_id": report_id,
        "by_check": {k: len(v) for k, v in results.items()},
        "issues": [i.model_dump(mode="json") for i in all_issues],
        "display": display,
    }
