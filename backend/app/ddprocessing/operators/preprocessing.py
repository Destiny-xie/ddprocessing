"""
阶段2 Step2.1 — 数据预处理算子

本文件实现钻孔数据在进入质控和矿化识别之前的五项预处理：
1. normalize_au_grade      — 品位字段规范化（<0.10 → 0.05，取检出限一半）
2. fill_missing_au_grade   — 缺失品位填充（默认 0.001g/t）
3. align_lithology_upward  — 缺失岩性向上对齐（按钻孔分组，不跨孔）
4. standardize_depth_types — 深度列类型统一为 float64
5. compute_sample_length   — 计算理论样长并与记录值对比，标记偏差

所有函数均为纯函数：输入 DataFrame，返回含新增列的 DataFrame，不修改原始数据。
"""

import pandas as pd

# 需要统一转为 float64 的深度相关列
_DEPTH_COLUMNS = [
    "from_depth",
    "to_depth",
    "sample_length",
    "core_length",
    "total_depth",
    "measured_depth",
]


def normalize_au_grade(df: pd.DataFrame, half_detection_limit: bool = True) -> pd.DataFrame:
    """将 au_grade 列中的特殊格式（如 "<0.10"）规范化为数值。

    处理逻辑：
    - "<0.10" 等低于检出限的前缀值：
      提取数值部分后，取检出限的一半（地质行业标准做法，避免人为拔高数据）。
      如 "<0.10" → au_grade_numeric = 0.05
    - 纯数字字符串 "0.85" → 直接转为 float
    - 空值/无法解析 → au_grade_numeric 为 NaN，留待后续 fill_missing_au_grade 处理
    - 原始字符串保留在 au_grade 列不变，供审计追溯

    Args:
        half_detection_limit: 是否取检出限的一半。True（默认）时 <0.10 → 0.05；
                              False 时 <0.10 → 0.10（取上限）。

    Returns:
        新增以下两列的 DataFrame：
        - au_grade_numeric: float
          规范化后的 Au 品位数值(g/t)。低于检出限的取检出限一半（或上限），
          正常值直接转为 float，无法解析的为 NaN。
          后续所有品位相关计算（均值、阈值判断）均基于此列。
        - au_below_detection: bool
          是否低于检出限。True 表示该样品的 Au 含量低于实验室检出下限，
          原始值为 "<0.10" 等格式。在统计和识别时需特殊对待。
    """
    result = df.copy()

    # 初始化新列
    result["au_grade_numeric"] = float("nan")
    # au_grade_numeric: 规范化后的品位数值，是后续所有品位计算的基础列
    result["au_below_detection"] = False
    # au_below_detection: True 表示该样品品位低于检出限，原始值以 "<" 开头

    au_series = result["au_grade"].astype(str)
    mask_valid = au_series.notna() & (au_series != "nan") & (au_series != "None")

    # ── 低于检出限的 "<0.10" 格式：取检出限的一半 ──
    below_mask = mask_valid & au_series.str.startswith("<")
    if below_mask.any():
        # 正则提取 < 后面的数值，如 "<0.10" → "0.10"
        extracted = au_series[below_mask].str.extract(r"<(\d+\.?\d*)", expand=False)
        detection_limit = pd.to_numeric(extracted, errors="coerce")
        # 取检出限的一半，避免人为拔高品位数据
        result.loc[below_mask, "au_grade_numeric"] = detection_limit / 2 if half_detection_limit else detection_limit
        result.loc[below_mask, "au_below_detection"] = True

    # ── 纯数字字符串：直接转 float ──
    numeric_mask = mask_valid & (~below_mask)
    if numeric_mask.any():
        result.loc[numeric_mask, "au_grade_numeric"] = pd.to_numeric(au_series[numeric_mask], errors="coerce")

    return result


def fill_missing_au_grade(df: pd.DataFrame, fill_value: float = 0.001) -> pd.DataFrame:
    """将 au_grade_numeric 列中无法解析的缺失值填充为指定值。

    注意：
    - 仅填充确实无法解析的 NaN（如原始值缺失或乱码）
    - 低于检出限的值已有 numeric（取检出限一半），不会被此函数覆盖
    - 填充数量记录到 df.attrs["fill_count"]，供数据画像报告引用

    Args:
        fill_value: 默认填充值(g/t)，默认 0.001（极低值，对统计影响可控）。
    """
    result = df.copy()

    # 确保 au_grade_numeric 列存在
    if "au_grade_numeric" not in result.columns:
        result = normalize_au_grade(result)

    # 仅填充真正缺失的行
    # 低于检出限的值已有 au_grade_numeric（isna=False），不会被覆盖
    missing_mask = result["au_grade_numeric"].isna()
    fill_count = missing_mask.sum()
    result.loc[missing_mask, "au_grade_numeric"] = fill_value

    # 记录填充数量到 attrs，供 ProfilingService 或报告引用
    result.attrs["fill_count"] = int(fill_count)

    return result


def align_lithology_upward(df: pd.DataFrame) -> pd.DataFrame:
    """将 lithology 列的空值按钻孔分组向上对齐（用上方相邻段的值填充）。

    按 hole_id 分组后，在每个组内执行 ffill（forward fill）。
    不同钻孔之间不会互相污染。
    每个钻孔的首行如果为空则保持 NaN（上方无值可继承）。

    同时处理 lith_lithology 列（岩性表中对应字段，加前缀以区分采样表同名字段）。
    """
    result = df.copy()

    # 按钻孔分组后 ffill，避免跨孔污染
    # groupby + transform 比逐行循环高效，且不会跨组串值
    for col in ["lithology", "lith_lithology"]:
        if col in result.columns:
            result[col] = result.groupby("hole_id")[col].transform(lambda g: g.ffill())

    return result


def standardize_depth_types(df: pd.DataFrame) -> pd.DataFrame:
    """确保所有深度相关列为 float64 类型。

    处理的列：
    from_depth, to_depth, sample_length, core_length, total_depth, measured_depth

    无法转换的值（如乱码字符串）→ NaN，不会中断流程，
    后续质控规则 detect_invalid_depth_order 会检出这些异常。
    """
    result = df.copy()

    for col in _DEPTH_COLUMNS:
        if col not in result.columns:
            continue
        # astype(float) 用于快速转换已为数值类型的列，
        # 失败时用 to_numeric(errors="coerce") 兜底，将非法值转 NaN
        try:
            result[col] = result[col].astype(float)
        except (ValueError, TypeError):
            result[col] = pd.to_numeric(result[col], errors="coerce")

    return result


def compute_sample_length(df: pd.DataFrame, tolerance_m: float = 0.01) -> pd.DataFrame:
    """根据深度区间计算理论样长，并与记录样长对比。

    这是后续质控规则 SAMPLE_LENGTH_001 的基础——
    标记为 "deviation" 的行会被 detect_sample_length_mismatch 检出。

    Args:
        tolerance_m: 样长偏差容忍阈值(m)，偏差 > 此值即标记为 deviation。
                     默认 0.01m = 1cm。

    Returns:
        新增以下三列的 DataFrame：
        - computed_sample_length: float
          按深度区间计算的理论样长(m) = to_depth - from_depth。
          用于对照记录样长是否填写正确。
        - sample_length_diff: float
          记录样长与理论样长的偏差绝对值(m) = |sample_length - computed_sample_length|。
          值越小说明记录越准确。
        - sample_length_flag: str
          样长偏差标记。"ok" 表示偏差在容忍范围内，"deviation" 表示偏差超标，
          需要进入质控流程核查。
    """
    result = df.copy()

    # 确保深度列为数值类型后再计算
    result = standardize_depth_types(result)

    # 理论样长 = 终止深度 - 起始深度
    result["computed_sample_length"] = result["to_depth"] - result["from_depth"]
    # computed_sample_length: 理论样长(m)，用于验证 sample_length 填写是否正确

    # 偏差绝对值
    result["sample_length_diff"] = (result["sample_length"] - result["computed_sample_length"]).abs()
    # sample_length_diff: 记录值偏离理论值的大小(m)

    # 根据 tolerance 标记状态
    result["sample_length_flag"] = result["sample_length_diff"].apply(lambda d: "deviation" if pd.notna(d) and d > tolerance_m else "ok")
    # sample_length_flag: "ok"=合格，"deviation"=偏差超标，需进入质控流程

    return result
