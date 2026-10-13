"""
S4 高低品位对比与特征强度分析算子

按 Au 品位阈值分箱 → 计算各特征在不同品位分箱中的命中率和富集比，
识别高品位找矿标志。
"""

import pandas as pd

_DEFAULT_BINS = [0, 0.1, 0.5, float("inf")]
_DEFAULT_LABELS = ["background", "low_anomaly", "high_anomaly"]


def cut_numeric_bins(
    df: pd.DataFrame,
    field: str = "au_grade_numeric",
    bins: list[float] | None = None,
    labels: list[str] | None = None,
) -> pd.DataFrame:
    """按品位字段分箱，添加 grade_bin 列。

    bins 和 labels 默认为三档：背景(<0.1) / 低异常(0.1-0.5) / 高异常(>0.5)。
    """
    bins = bins or list(_DEFAULT_BINS)
    labels = labels or list(_DEFAULT_LABELS)

    if field not in df.columns:
        raise ValueError(f"字段 {field} 不存在。请先执行 normalize_au_grade 生成数值品位列。")

    result = df.copy()
    numeric = pd.to_numeric(result[field], errors="coerce")
    result["grade_bin"] = pd.cut(numeric, bins=bins, labels=labels, right=False)
    return result


def calc_group_hit_rate(df: pd.DataFrame, group_col: str, feature_col: str) -> pd.DataFrame:
    """按分组列统计特征命中率和样本量。

    Returns:
        DataFrame with columns: {group_col}, total, hits, hit_rate
    """
    if group_col not in df.columns or feature_col not in df.columns:
        return pd.DataFrame()

    grouped = df.groupby(group_col, observed=False)
    total = grouped.size().rename("total")
    hits = grouped[feature_col].sum().rename("hits")
    result = pd.concat([total, hits], axis=1).reset_index()
    result["hit_rate"] = (result["hits"] / result["total"].replace(0, None)).round(4)
    return result


def divide_with_zero_protect(numerator: float, denominator: float) -> dict:
    """安全除法。denominator=0 时返回 None 及说明。"""
    if denominator == 0 or denominator is None:
        return {"value": None, "reason": "分母为 0，无法计算富集比"}
    return {"value": round(numerator / denominator, 3)}


def calc_feature_enrichment_ratio(
    df: pd.DataFrame,
    group_col: str,
    feature_cols: list[str],
    base_group: str,
    target_group: str,
) -> list[dict]:
    """计算各特征在 target_group 相对 base_group 的富集比。

    富集比 = (target_group 特征命中率) / (base_group 特征命中率)。

    Returns:
        [{feature_name, base_group, base_hit_rate, base_sample_count,
          target_group, target_hit_rate, target_sample_count,
          enrichment_ratio, interpretation}, ...]
    """
    results = []
    for feature in feature_cols:
        if feature not in df.columns:
            continue
        hr = calc_group_hit_rate(df, group_col, feature)
        if hr.empty:
            continue

        base_row = hr[hr[group_col] == base_group]
        target_row = hr[hr[group_col] == target_group]
        if base_row.empty or target_row.empty:
            continue

        base_rate = float(base_row["hit_rate"].iloc[0])
        base_n = int(base_row["total"].iloc[0])
        target_rate = float(target_row["hit_rate"].iloc[0])
        target_n = int(target_row["total"].iloc[0])

        ratio_result = divide_with_zero_protect(target_rate, base_rate)

        # 解释
        ratio_val = ratio_result["value"]
        if ratio_val is None:
            interp = ratio_result["reason"]
        elif ratio_val >= 3:
            interp = "显著富集：该特征在高品位样品中命中率远高于背景"
        elif ratio_val >= 1.5:
            interp = "中等富集：该特征与高品位存在一定关联"
        elif ratio_val >= 0.8:
            interp = "无显著差异：该特征在各品位段均匀分布"
        else:
            interp = "贫化：该特征在高品位样品中命中率低于背景"

        results.append(
            {
                "feature_name": feature,
                "base_group": base_group,
                "base_hit_rate": base_rate,
                "base_sample_count": base_n,
                "target_group": target_group,
                "target_hit_rate": target_rate,
                "target_sample_count": target_n,
                "enrichment_ratio": ratio_val,
                "interpretation": interp,
            }
        )

    # 按富集比降序排列
    results.sort(key=lambda r: r["enrichment_ratio"] if r["enrichment_ratio"] is not None else -1, reverse=True)
    return results
