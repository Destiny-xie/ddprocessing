"""
run_feature_scoring — 特征评分 Tool

对数据集执行岩性评分、蚀变评分、成矿有利度、特征强度、围岩分析。
合并 feature_extract.py 的 5 个工具。
"""

from langchain_core.tools import tool

from app.ddprocessing.operators.feature_scoring import (
    analyze_feature_strength,
    analyze_wallrock_distribution,
    calculate_prospectivity_score,
    score_favorable_alteration,
    score_favorable_lithology,
)
from app.ddprocessing.operators.mineral_rules import identify_by_grade, merge_continuous_intervals
from app.ddprocessing.operators.preprocessing import normalize_au_grade, standardize_depth_types
from app.ddprocessing.repositories.dataset_repository import load_dataset
from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime

_VALID_ACTIONS = {"lithology", "alteration", "prospectivity", "strength", "wallrock"}


def _prep(df):
    df = standardize_depth_types(df)
    return normalize_au_grade(df)


@tool
def run_feature_scoring(
    action: str,
    dataset_id: str | None = None,
    top_n: int = 10,
    thresholds: list[float] | None = None,
    au_threshold: float = 0.5,
    buffers: list[float] | None = None,
    runtime: Runtime = None,
) -> dict:
    """对数据集执行特征评分分析。

    Args:
        action: 评分类型 — "lithology" / "alteration" / "prospectivity" / "strength" / "wallrock"
        dataset_id: 数据集标识（可选，默认从 state 读取）
        top_n: 成矿有利度返回 Top N 行（默认 10）
        thresholds: 特征强度分析阈值，默认 [0.1, 0.5]
        au_threshold: 围岩分析矿化品位阈值（默认 0.5）
        buffers: 围岩分析 buffer 距离列表，默认 [5, 10, 15, 20]
    """
    if action not in _VALID_ACTIONS:
        return {
            "error": f"无效 action: {action!r}，合法值: {_VALID_ACTIONS}",
        }

    if thresholds is None:
        thresholds = [0.1, 0.5]
    if buffers is None:
        buffers = [5, 10, 15, 20]

    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)
    df = _prep(df)

    # ── lithology: 岩性评分 ────────────────────────────────────────
    if action == "lithology":
        scores = score_favorable_lithology(df)
        return {
            "action": "lithology",
            "hit_count": int((scores > 0).sum()),
            "total_rows": len(scores),
            "hit_ratio": round(float((scores > 0).sum() / len(scores)), 3),
        }

    # ── alteration: 蚀变评分 ────────────────────────────────────────
    if action == "alteration":
        scores = score_favorable_alteration(df)
        return {
            "action": "alteration",
            "hit_count": int((scores > 0).sum()),
            "total_rows": len(scores),
            "hit_ratio": round(float((scores > 0).sum() / len(scores)), 3),
        }

    # ── prospectivity: 综合成矿有利度 ───────────────────────────────
    if action == "prospectivity":
        df["prosp_score"] = calculate_prospectivity_score(df)
        top = df.nlargest(top_n, "prosp_score")[["hole_id", "from_depth", "to_depth", "au_grade_numeric", "prosp_score"]]
        return {
            "action": "prospectivity",
            "top_n": top_n,
            "results": top.to_dict(orient="records"),
        }

    # ── strength: 多阈值特征强度 ────────────────────────────────────
    if action == "strength":
        result = analyze_feature_strength(df, au_thresholds=thresholds)
        return {
            "action": "strength",
            "thresholds": thresholds,
            "results": result,
        }

    # ── wallrock: 围岩分析 ──────────────────────────────────────────
    if action == "wallrock":
        df = identify_by_grade(df, au_threshold=au_threshold)
        intervals = merge_continuous_intervals(df)
        result = analyze_wallrock_distribution(df, intervals, buffers)
        return {
            "action": "wallrock",
            "au_threshold": au_threshold,
            "buffers": buffers,
            "interval_count": len(intervals),
            "results": result,
        }
