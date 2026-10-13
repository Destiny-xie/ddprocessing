"""
S4 高低品位对比与特征强度分析工具

- split_samples_by_threshold_tool    按 Au 阈值分箱统计
- calc_feature_enrichment_ratio_tool 计算特征富集比
"""

from langchain_core.tools import tool

from app.ddprocessing.operators.grade_contrast import (
    _DEFAULT_BINS,
    calc_feature_enrichment_ratio,
    cut_numeric_bins,
)
from app.ddprocessing.operators.preprocessing import normalize_au_grade
from app.ddprocessing.repositories.dataset_repository import load_dataset
from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime

_DEFAULT_FEATURE_COLS = [
    "pyrite",
    "silicification",
    "limonite",
    "chlorite",
    "calcite",
    "quartz_vein",
    "sericite",
    "arsenopyrite",
]


@tool
def split_samples_by_threshold_tool(
    dataset_id: str | None = None,
    thresholds: list[float] | None = None,
    runtime: Runtime = None,
) -> dict:
    """按 Au 品位阈值将样品分箱统计。

    默认分箱：背景(<0.1g/t) / 低异常(0.1-0.5g/t) / 高异常(≥0.5g/t)。
    thresholds 自定义阈值，如 [0, 0.2, 1.0, inf]。

    Args:
        dataset_id: 数据集标识
        thresholds: 自定义品位阈值列表，None 使用默认值
    """
    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)

    bins = list(thresholds) if thresholds else list(_DEFAULT_BINS)
    # Ensure the last bin is unbounded — append inf if missing.
    if bins and bins[-1] != float("inf"):
        bins.append(float("inf"))
    labels = [f"<{bins[1]}" if i == 0 else f"≥{bins[i]}" if len(bins) == 2 and i == 0 else f"[{bins[i]},{bins[i + 1]})" for i in range(len(bins) - 1)]
    # Fix last label when bins[...] is inf.
    if len(bins) >= 2:
        labels[-1] = f"≥{bins[-2]}" if bins[-2] != float("inf") else labels[-1]

    if "au_grade_numeric" not in df.columns:
        df = normalize_au_grade(df)

    if "au_grade_numeric" not in df.columns:
        return {"error": "数据中无 au_grade_numeric 列，请检查数据预处理"}

    binned = cut_numeric_bins(df, "au_grade_numeric", bins, labels)
    counts = binned["grade_bin"].value_counts().sort_index().to_dict()
    total = len(binned)

    return {
        "thresholds": {labels[i]: f"[{bins[i]}, {bins[i + 1]})" for i in range(len(bins) - 1)},
        "counts": {str(k): int(v) for k, v in counts.items()},
        "ratios": {str(k): round(v / total, 3) for k, v in counts.items()},
        "total": total,
    }


@tool
def calc_feature_enrichment_ratio_tool(
    dataset_id: str | None = None,
    feature_cols: list[str] | None = None,
    base_group: str = "background",
    target_group: str = "high_anomaly",
    thresholds: list[float] | None = None,
    runtime: Runtime = None,
) -> dict:
    """计算各地质特征在高品位 vs 背景样品中的富集比。

    用于识别哪些特征与高品位 Au 强相关（如黄铁矿化在高品位样品中命中率是背景的 3 倍）。

    Args:
        dataset_id: 数据集标识
        feature_cols: 要分析的特征列名列表，None 使用默认成矿指标
        base_group: 基准组（通常为 background）
        target_group: 目标组（通常为 high_anomaly）
        thresholds: 自定义阈值，None 使用默认
    """
    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)

    # 确保数值品位列存在
    if "au_grade_numeric" not in df.columns:
        df = normalize_au_grade(df)

    # 分箱 — generate labels from bins so custom thresholds don't
    # mislabel groups (e.g. ≥0.5 as "low_anomaly" instead of "high_anomaly").
    bins = list(thresholds) if thresholds else list(_DEFAULT_BINS)
    if bins and bins[-1] != float("inf"):
        bins.append(float("inf"))
    labels = []
    for i in range(len(bins) - 1):
        if i == 0:
            labels.append(f"<{bins[i + 1]}")
        elif bins[i + 1] == float("inf"):
            labels.append(f"≥{bins[i]}")
        else:
            labels.append(f"[{bins[i]},{bins[i + 1]})")
    df = cut_numeric_bins(df, "au_grade_numeric", bins, labels)

    # Fall back: base_group → first bin (lowest grade), target_group → last bin (highest grade).
    if base_group not in labels:
        base_group = labels[0]
    if target_group not in labels:
        target_group = labels[-1]

    # 提取成矿指标特征列
    cols = feature_cols or _DEFAULT_FEATURE_COLS
    from app.ddprocessing.operators.text_features import extract_indicator_keywords

    keyword_config = {
        "pyrite": ["黄铁矿", "黄铁"],
        "silicification": ["硅化"],
        "limonite": ["褐铁矿"],
        "chlorite": ["绿泥石"],
        "calcite": ["方解石"],
        "quartz_vein": ["石英脉"],
        "sericite": ["绢云母"],
        "arsenopyrite": ["毒砂"],
    }
    indicators = extract_indicator_keywords(df, {k: v for k, v in keyword_config.items() if k in cols})
    for name, series in indicators.items():
        df[name] = series.astype(int)

    results = calc_feature_enrichment_ratio(df, "grade_bin", cols, base_group, target_group)

    return {
        "base_group": base_group,
        "target_group": target_group,
        "thresholds_used": {labels[i]: f"[{bins[i]}, {bins[i + 1]})" for i in range(len(bins) - 1)},
        "results": results,
    }
