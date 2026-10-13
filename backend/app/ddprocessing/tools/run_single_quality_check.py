"""
run_single_quality_check — 单项质控检测 Tool

按规则 ID 选择性执行单项或多项质控检测。
取代原有的 11 个独立 check_* 工具。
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
from app.ddprocessing.repositories.dataset_repository import load_dataset

# 规则 ID 到检测算子的映射
_RULE_DETECTOR_MAP = {
    "sample_length": detect_sample_length_mismatch,
    "depth_overlap": detect_depth_overlap_from_delta,
    "depth_gap": detect_depth_gap_from_delta,
    "invalid_depth_order": detect_invalid_depth_order,
    "core_gt_sample": detect_core_gt_sample,
    "coord_anomaly": detect_coord_anomaly,
    "angle_out_of_range": detect_survey_angle_ranges,
    "length_inconsistency": detect_length_inconsistency,
    "coord_nulls": detect_collar_coordinate_nulls,
    "coord_outliers": detect_collar_coordinate_zscore_outliers,
}

_AVAILABLE_RULES = list(_RULE_DETECTOR_MAP.keys())


def _prep(df):
    """数据预处理：标准化深度 + 计算样长。"""
    df = standardize_depth_types(df)
    return compute_sample_length(df)


@tool
def run_single_quality_check(
    rule_ids: list[str],
    dataset_id: str | None = None,
    tolerance_m: float = 0.01,
) -> dict:
    """按规则 ID 选择性执行单项或多项质控检测。

    可用规则 ID:
      - sample_length: 样长与计算值是否一致
      - depth_overlap: 相邻段深度重叠
      - depth_gap: 相邻段深度间隙
      - invalid_depth_order: 起始深度 >= 终止深度
      - core_gt_sample: 岩矿心长大于样长
      - coord_anomaly: 孔位坐标量级异常
      - angle_out_of_range: 测斜角范围
      - length_inconsistency: 三表孔长不一致
      - coord_nulls: 坐标 X/Y/Z 缺失
      - coord_outliers: 孔位坐标 Z-score 离群

    Args:
        rule_ids: 要执行的规则 ID 列表，如 ["sample_length", "depth_overlap"]
        dataset_id: 数据集标识（可选，默认从 state 读取）
        tolerance_m: 容忍阈值(m)，默认 0.01
    """
    # 校验规则 ID
    unknown = [r for r in rule_ids if r not in _RULE_DETECTOR_MAP]
    if unknown:
        return {
            "error": f"未知规则 ID: {unknown}",
            "available_rules": _AVAILABLE_RULES,
        }

    df = load_dataset(dataset_id)
    df = _prep(df)

    # 需要 delta 的规则
    needs_delta = {"depth_overlap", "depth_gap"}
    delta_df = None
    if needs_delta & set(rule_ids):
        delta_df = calc_adjacent_interval_delta(df)

    results = {}
    for rule_id in rule_ids:
        detector = _RULE_DETECTOR_MAP[rule_id]
        if rule_id in needs_delta:
            issues = detector(delta_df, tolerance_m)
        elif rule_id in ("sample_length", "core_gt_sample", "length_inconsistency"):
            issues = detector(df, tolerance_m)
        elif rule_id == "coord_outliers":
            issues = detector(df, 3.0)
        else:
            issues = detector(df)
        results[rule_id] = [i.model_dump(mode="json") for i in issues]

    return {
        "results": results,
        "total_issues": sum(len(v) for v in results.values()),
    }
