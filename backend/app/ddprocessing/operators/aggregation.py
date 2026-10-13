"""
阶段2 Step2.6 — 统计聚合算子

本文件实现分组统计和指标计算的基础函数，为 statistics service 提供底层能力：
1. group_by_dimension      — 按指定列名分组
2. calculate_count         — 各分组行数统计
3. calculate_total_thickness — 各分组累计厚度（to_depth - from_depth 之和）
4. calculate_average_thickness — 各分组平均厚度
5. calculate_average_grade — 各分组样长加权平均 Au 品位
6. calculate_max_grade     — 各分组最高 Au 品位
7. build_thickness_bins    — 厚度分箱（用于直方图）

品位计算说明：
所有平均品位均使用样长加权平均：
    avg_au = Σ(au_grade_numeric_i × sample_length_i) / Σ(sample_length_i)
这与 mineral_rules.py 中的矿化段加权平均算法保持一致，
避免短样高品位异常值在算术平均中过度影响结果。
"""

import pandas as pd

# ── 支持的维度列名映射 ──
_DIMENSION_COLUMNS = {
    "hole_id": "hole_id",
    "lithology": "lithology",
    "formation_code": "formation_code",
    "alteration": "lithology",  # 蚀变没有独立列，service 层处理关键词提取
    "depth_bin": None,  # 深度分箱需 service 层先构建 depth_bin 列
}


def group_by_dimension(df: pd.DataFrame, dimension: str):
    """按指定维度分组，返回 GroupBy 对象。

    dimension 支持: hole_id / lithology / formation_code / alteration / depth_bin
    """
    col = _DIMENSION_COLUMNS.get(dimension, dimension)
    if col is None:
        raise ValueError(f"dimension={dimension} 需要 service 层预先构建对应的列")
    if col not in df.columns:
        raise ValueError(f"分组列 '{col}' 不在 DataFrame 中，可用列: {list(df.columns)}")
    return df.groupby(col)


def calculate_count(grouped: pd.core.groupby.DataFrameGroupBy) -> pd.DataFrame:
    """各分组行数统计。"""
    return grouped.size().reset_index(name="count")


def calculate_total_thickness(grouped: pd.core.groupby.DataFrameGroupBy) -> pd.DataFrame:
    """各分组累计厚度(m) = sum(to_depth - from_depth)。"""
    thickness_sum = grouped.apply(
        lambda g: (g["to_depth"].astype(float) - g["from_depth"].astype(float)).sum(),
        include_groups=False,
    )
    return thickness_sum.reset_index(name="total_thickness_m")


def calculate_average_thickness(grouped: pd.core.groupby.DataFrameGroupBy) -> pd.DataFrame:
    """各分组平均厚度(m) = mean(to_depth - from_depth)。"""
    avg = grouped.apply(
        lambda g: (g["to_depth"].astype(float) - g["from_depth"].astype(float)).mean(),
        include_groups=False,
    )
    return avg.reset_index(name="avg_thickness_m")


def calculate_average_grade(grouped: pd.core.groupby.DataFrameGroupBy) -> pd.DataFrame:
    """各分组样长加权平均 Au 品位(g/t)。

    公式：avg_au = Σ(au_grade_numeric × sample_length) / Σ(sample_length)
    忽略 au_grade_numeric 为 NaN 的行。
    如果列不存在，返回 NaN。
    """

    def _weighted_avg(g):
        if "au_grade_numeric" not in g.columns or "sample_length" not in g.columns:
            return float("nan")
        # 剔除品位为 NaN 的行
        valid = g.dropna(subset=["au_grade_numeric"])
        if valid.empty:
            return float("nan")
        lengths = valid["sample_length"].astype(float)
        length_sum = lengths.sum()
        if length_sum == 0:
            return float("nan")
        return (valid["au_grade_numeric"] * lengths).sum() / length_sum

    avg = grouped.apply(_weighted_avg, include_groups=False)
    return avg.reset_index(name="avg_au_gpt")


def calculate_max_grade(grouped: pd.core.groupby.DataFrameGroupBy) -> pd.DataFrame:
    """各分组最高 Au 品位(g/t) = max(au_grade_numeric)。"""

    def _safe_max(g):
        if "au_grade_numeric" not in g.columns:
            return float("nan")
        return g["au_grade_numeric"].max()

    mx = grouped.apply(_safe_max, include_groups=False)
    return mx.reset_index(name="max_au_gpt")


def build_thickness_bins(df: pd.DataFrame, bins: list[float] | None = None) -> pd.DataFrame:
    """将每段的厚度分入指定区间，用于直方图统计。

    新增 thickness_bin_label（如 "2-5m"）和 thickness_bin（整数索引）两列。

    Args:
        bins: 分箱边界列表，默认 [0, 2, 5, 10, 20, 50]。
    """
    if bins is None:
        bins = [0, 2, 5, 10, 20, 50]

    result = df.copy()
    result["thickness_m"] = result["to_depth"].astype(float) - result["from_depth"].astype(float)

    labels = [f"{bins[i]}-{bins[i + 1]}m" for i in range(len(bins) - 1)]
    result["thickness_bin_label"] = pd.cut(result["thickness_m"], bins=bins, labels=labels, right=True, include_lowest=True)
    result["thickness_bin"] = pd.cut(result["thickness_m"], bins=bins, labels=False, right=True, include_lowest=True)

    return result


# ── v2.0 A8 通用聚合 ──────────────────────────────────────────────────────────

ALLOWED_GROUPBY_COLUMNS = {
    "hole_id",
    "lithology",
    "lith_lithology",
    "formation_code",
    "formation_name",
    "exploration_id",
}

ALLOWED_METRICS = {
    "count",
    "total_thickness",
    "avg_thickness",
    "avg_au",
    "max_au",
}


def execute_groupby_aggregation(
    df: pd.DataFrame,
    groupby_cols: list[str],
    metrics: list[str],
) -> pd.DataFrame:
    """通用分组聚合。

    Agent 传语义名（count/avg_au 等），内部自动匹配列和公式。

    Args:
        df: 已预处理的 DataFrame。
        groupby_cols: 分组列列表，必须在 ALLOWED_GROUPBY_COLUMNS 中。
        metrics: 指标名列表，必须在 ALLOWED_METRICS 中。

    Returns:
        DataFrame，包含分组列 + 各 metric 列。
    """
    # 校验分组列
    for col in groupby_cols:
        if col not in ALLOWED_GROUPBY_COLUMNS:
            raise ValueError(f"分组列 '{col}' 不在白名单中。可用: {sorted(ALLOWED_GROUPBY_COLUMNS)}")
        if col not in df.columns:
            raise ValueError(f"分组列 '{col}' 不在 DataFrame 中")

    # 校验 metrics
    if not metrics:
        raise ValueError("metrics 不能为空")
    for m in metrics:
        if m not in ALLOWED_METRICS:
            raise ValueError(f"指标 '{m}' 不在白名单中。可用: {sorted(ALLOWED_METRICS)}")

    # 分组
    grouped = df.groupby(groupby_cols, dropna=False)

    # 逐 metric 聚合
    parts: list[pd.DataFrame] = []
    for m in metrics:
        if m == "count":
            result = grouped.size().reset_index(name="count")

        elif m == "total_thickness":
            # Σ sample_length
            result = grouped["sample_length"].apply(lambda g: g.astype(float).sum(), include_groups=False).reset_index(name="total_thickness")

        elif m == "avg_thickness":
            # mean(sample_length)
            result = grouped["sample_length"].apply(lambda g: g.astype(float).mean(), include_groups=False).reset_index(name="avg_thickness")

        elif m == "max_au":

            def _max(g):
                if "au_grade_numeric" not in g.columns:
                    return float("nan")
                return g["au_grade_numeric"].max()

            result = grouped.apply(_max, include_groups=False).reset_index(name="max_au")

        elif m == "avg_au":
            # 样长加权平均: Σ(au × len) / Σ(len)
            def _wavg(g):
                if "au_grade_numeric" not in g.columns:
                    return float("nan")
                valid = g.dropna(subset=["au_grade_numeric"])
                if valid.empty:
                    return float("nan")
                lengths = valid["sample_length"].astype(float)
                total_len = lengths.sum()
                if total_len == 0:
                    return float("nan")
                return (valid["au_grade_numeric"].astype(float) * lengths).sum() / total_len

            result = grouped.apply(_wavg, include_groups=False).reset_index(name="avg_au")

        else:
            raise ValueError(f"未知指标: {m}")

        parts.append(result)

    # 合并多 metric 结果
    if len(parts) == 1:
        return parts[0]
    final = parts[0]
    for r in parts[1:]:
        final = final.merge(r, on=groupby_cols, how="outer")
    return final
