"""
阶段7 — 矿化识别工具

每个函数独立暴露为 BaseTool，Agent 按 v2.0 三步工作流调用。

config.yaml 注册示例:
  use: app.ddprocessing.tools.mineralization:merge_adjacent_intervals_tool
"""

from langchain_core.tools import tool

from app.ddprocessing.operators.mineral_rules import (
    apply_alteration_weight,
    apply_description_weight,
    apply_lithology_weight,
    build_score_explanation,
    calc_grade_thickness,
    classify_interval_type,
    deduct_score_by_penalty,
    identify_by_grade,
    linear_weighted_sum,
    merge_continuous_intervals,
)
from app.ddprocessing.operators.preprocessing import (
    compute_sample_length,
    normalize_au_grade,
    standardize_depth_types,
)
from app.ddprocessing.repositories.dataset_repository import load_dataset
from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime


def _prep(df):
    df = standardize_depth_types(df)
    return normalize_au_grade(df)


# ── v2.0 A7 矿化识别工具 ────────────────────────────────────────────────────


@tool
def merge_adjacent_intervals_tool(
    dataset_id: str | None = None,
    au_threshold: float = 0.5,
    max_cumulative_waste_m: float = 2.0,
    runtime: Runtime = None,
) -> dict:
    """累计夹石穿越合并矿化段。详细参数说明见 mineralization SKILL.md。"""
    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)
    df = _prep(df)
    df = identify_by_grade(df, au_threshold=au_threshold)
    intervals = merge_continuous_intervals(df, waste_thickness_m=max_cumulative_waste_m)
    return {"intervals": intervals, "interval_count": len(intervals), "threshold": au_threshold, "max_cumulative_waste_m": max_cumulative_waste_m}


@tool
def score_mineralization_confidence_tool(
    dataset_id: str | None = None,
    interval_refs: list[dict] | None = None,
    au_threshold: float = 0.5,
    runtime: Runtime = None,
) -> dict:
    """多证据线性加权评分。权重配置和评分维度见 mineralization SKILL.md。"""
    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)
    df = _prep(df)

    import pathlib

    import yaml

    cfg = yaml.safe_load((pathlib.Path(__file__).parent.parent / "config" / "rules" / "mineralization_v2.yaml").read_text("utf-8"))

    intervals = interval_refs or merge_continuous_intervals(identify_by_grade(df, au_threshold=au_threshold))
    if not intervals:
        return {"intervals": [], "note": "未识别到矿化段"}

    for iv in intervals:
        # Ensure expected keys exist (intervals from merge may lack them).
        iv.setdefault("hit_evidence", [])
        iv.setdefault("lithology_score", 0.0)
        iv.setdefault("alteration_score", 0.0)
        iv.setdefault("description_score", 0.0)
        iv = calc_grade_thickness(iv, df)
        iv = apply_lithology_weight([iv], df)[0]
        iv = apply_alteration_weight([iv], df)[0]
        iv = apply_description_weight([iv], df)[0]
        evidence = {
            "grade_thickness": min(iv.get("grade_thickness", 0) / 10.0, 1.0),
            "lithology": iv.get("lithology_score", 0),
            "alteration": iv.get("alteration_score", 0),
            "mineral_keywords": iv.get("description_score", 0),
            # structure 为预留维度：当前数据模型无构造列，恒为 0.0。
            # 未来加入构造/断层等数据源后，在此接入对应得分。
            "structure": 0.0,
        }
        score = linear_weighted_sum(evidence, cfg["weights"])
        iv["score_components"] = evidence
        iv["final_score"] = score
        t = cfg["confidence_thresholds"]
        iv["confidence"] = "high" if score >= t["high"] else "medium" if score >= t["medium"] else "low" if score >= t["low"] else "review_required"
        iv["interval_type"] = classify_interval_type(iv, au_threshold)

    return {"intervals": [build_score_explanation(iv) for iv in intervals], "weights_used": cfg["weights"]}


@tool
def apply_quality_penalty_tool(
    interval_refs: list[dict],
    dataset_id: str | None = None,
    runtime: Runtime = None,
) -> dict:
    """对已评分矿化段施加质控惩罚扣分。扣分规则见 mineralization SKILL.md。"""
    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)
    df_qc = standardize_depth_types(df)
    df_qc = compute_sample_length(df_qc)

    from app.ddprocessing.operators.quality_rules import (
        detect_angle_out_of_range,
        detect_coord_anomaly,
        detect_core_gt_sample,
        detect_depth_overlap,
        detect_invalid_depth_order,
        detect_sample_length_mismatch,
    )

    qc_issues = detect_depth_overlap(df_qc) + detect_sample_length_mismatch(df_qc) + detect_coord_anomaly(df_qc) + detect_angle_out_of_range(df_qc) + detect_core_gt_sample(df_qc) + detect_invalid_depth_order(df_qc)

    import pathlib

    import yaml

    penalty = yaml.safe_load((pathlib.Path(__file__).parent.parent / "config" / "rules" / "mineralization_v2.yaml").read_text("utf-8"))["quality_penalty"]

    for iv in interval_refs:
        score, reasons = deduct_score_by_penalty(iv.get("final_score", 0), qc_issues, iv, penalty)
        iv["final_score"] = score
        iv["penalty_reasons"] = reasons
        if reasons and reasons[0].startswith("fatal"):
            iv["confidence"] = "review_required"
            iv["interval_type"] = "key_review"

    # Persist results so delivery readiness check can find them.
    from app.ddprocessing.repositories.result_repository import _save_json

    result_id = _save_json(
        "mineralization",
        {
            "dataset_id": ds_id,
            "rule_id": "mineralization_v2",
            "intervals": interval_refs,
        },
    )

    return {"intervals": interval_refs, "result_id": result_id}
