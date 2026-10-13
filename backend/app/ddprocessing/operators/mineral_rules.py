"""
阶段2 Step2.4 — 矿化识别规则算子

本文件实现矿化段识别的核心算法，按调用顺序：
1. identify_by_grade           — 基于 Au 品位阈值标注候选段
2. merge_continuous_intervals  — 合并相邻候选段（夹石穿越），品位按样长加权平均
3. apply_lithology_weight      — 岩性关键词命中加权
4. apply_alteration_weight     — 蚀变关键词命中加权
5. apply_description_weight    — 描述文本关键词加权
6. score_confidence            — 综合评分 → 置信等级
7. classify_interval_type      — 判定矿化段类型（疑似矿化/疑似异常/重点复核）
8. downgrade_for_quality_issues — 根据未确认质控问题降级

识别边界（硬约束）：
- 只能输出 suspected_mineralization / suspected_anomaly / key_review
- 严禁出现 confirmed_orebody 等确定性矿体词汇
- 数据质量未确认的区段必须降级为 key_review
"""

import pandas as pd

from app.ddprocessing.schemas.mineralization import (
    ConfidenceLevel,
    HitEvidence,
    IntervalType,
)

# ── 默认关键词列表 ────────────────────────────────────────────────────────────
# 后续阶段这些值将从 config/rules/*.yaml 加载，当前硬编码用于算子开发和测试

DEFAULT_LITHOLOGY_KEYWORDS = [
    "金矿化碎裂岩",
    "碎裂蚀变泥岩",
    "硅化碎裂岩",
    "含炭硅质岩",
]

DEFAULT_ALTERATION_KEYWORDS = [
    "黄铁矿化",
    "石英脉",
    "硅化",
    "褐铁矿化",
    "绢云母化",
]

DEFAULT_DESCRIPTION_KEYWORDS = [
    "可见明金",
    "强烈矿化",
    "稠密浸染",
    "金矿化",
]


def identify_by_grade(df: pd.DataFrame, au_threshold: float) -> pd.DataFrame:
    """基于 Au 品位阈值标注候选矿化段。

    在 DataFrame 上新增 is_candidate 布尔列：
    - au_grade_numeric >= au_threshold → True
    - 低于检出限（au_below_detection=True）→ False，不参与候选
    - au_grade_numeric 为 NaN → False
    """
    result = df.copy()

    if "au_grade_numeric" not in result.columns:
        from app.ddprocessing.operators.preprocessing import normalize_au_grade

        result = normalize_au_grade(result)

    result["is_candidate"] = (result.get("au_grade_numeric", float("nan")) >= au_threshold) & (~result.get("au_below_detection", False)) & (result["au_grade_numeric"].notna())

    return result


def merge_continuous_intervals(df: pd.DataFrame, waste_thickness_m: float = 2.0) -> list[dict]:
    """将相邻候选段合并为矿化段（**累计夹石厚度** <= waste_thickness_m 时可穿越）。

    对每个钻孔，按深度排序后单次线性扫描。维护一个"当前正在构建的矿化段"：
    - 遇到候选行 → 纳入当前段，重置累计夹石厚度
    - 遇到非候选行 → 将本段厚度累加到累计夹石厚度，
      累计值 <= waste_thickness_m 时作为夹石穿越继续延伸，
      一旦累计值超过阈值则结算当前段（断开）。

    注意：是**连续夹石的累计厚度**，而非单个非候选段的厚度。
    例如两个相邻 1.5m 夹石段在 waste_thickness_m=2.0 时累计 3.0m > 2.0m，
    应断开而不是各自穿越。

    品位计算使用样长加权平均（地质行业标准）：
        avg_au = Σ(au_grade_numeric_i × sample_length_i) / Σ(sample_length_i)
    这样 5m 段对平均品位的贡献是 0.5m 段的 10 倍，避免短样高品位异常值扭曲结果。

    Returns:
        矿化段 dict 列表。
    """
    if "is_candidate" not in df.columns:
        return []

    df = df.copy()
    df["from_depth"] = pd.to_numeric(df["from_depth"], errors="coerce")
    df["to_depth"] = pd.to_numeric(df["to_depth"], errors="coerce")
    # 样长列：优先用 sample_length，不存在则用 depth 差
    if "sample_length" in df.columns:
        df["_length"] = pd.to_numeric(df["sample_length"], errors="coerce")
    else:
        df["_length"] = df["to_depth"] - df["from_depth"]
    df = df.dropna(subset=["from_depth", "to_depth", "_length"])

    intervals: list[dict] = []

    for hole_id, group in df.groupby("hole_id"):
        group = group.sort_values("from_depth").reset_index(drop=True)

        in_segment = False
        cum_waste: float = 0.0  # 当前段内的累计夹石厚度
        seg_indices: list[int] = []  # 当前段内候选行的 index
        seg_start: float = 0.0
        seg_end: float = 0.0

        def _finalize():
            """结算当前段：按样长加权计算平均品位，取候选行深度边界。"""
            nonlocal in_segment
            if not seg_indices:
                in_segment = False
                return

            cand = group.loc[seg_indices]
            grades = cand["au_grade_numeric"]
            lengths = cand["_length"]

            # 样长加权平均品位
            length_sum = lengths.sum()
            if length_sum > 0 and grades.notna().any():
                weighted_avg = (grades.fillna(0) * lengths).sum() / length_sum
            else:
                weighted_avg = 0.0

            intervals.append(
                {
                    "hole_id": str(hole_id),
                    "from_depth": seg_start,
                    "to_depth": seg_end,
                    "thickness_m": round(seg_end - seg_start, 3),
                    "max_au": round(float(grades.max()), 4) if grades.notna().any() else 0.0,
                    "avg_au": round(float(weighted_avg), 4),
                    "hit_evidence": [],
                    "confidence": ConfidenceLevel.low,
                    "interval_type": IntervalType.suspected_anomaly,
                    "needs_review": False,
                    "review_reason": None,
                }
            )
            in_segment = False
            seg_indices.clear()

        for idx in range(len(group)):
            row = group.loc[idx]
            is_cand = bool(row["is_candidate"])
            row_from = float(row["from_depth"])
            row_to = float(row["to_depth"])

            if is_cand:
                if not in_segment:
                    in_segment = True
                    seg_start = row_from
                seg_end = row_to
                seg_indices.append(idx)
                cum_waste = 0.0  # 遇到候选行，重置累计夹石厚度
            elif in_segment:
                # 非候选行：累加夹石厚度
                cum_waste += row_to - row_from
                if cum_waste <= waste_thickness_m:
                    seg_end = row_to  # 累计夹石未超阈值，穿越
                else:
                    _finalize()  # 累计夹石超阈值，断开

        # 钻孔末尾结算最后一段
        if in_segment:
            _finalize()

    return intervals


def _keyword_evidence(iv: dict, df: pd.DataFrame, text_cols: list[str], keywords: list[str]) -> tuple[float, list[str]]:
    """计算矿化段区间内的关键词证据，返回 (score[0,1], 命中的关键词列表)。

    评分公式（同时反映证据多样性 + 覆盖率，天然在 [0,1]）：
        score = 0.6 × (命中关键词种类数 / 关键词总数)   # 多样性
              + 0.4 × (区间内含关键词的行数 / 区间总行数) # 覆盖率
    """
    mask = (df["hole_id"] == iv["hole_id"]) & (df["from_depth"].astype(float) >= iv["from_depth"]) & (df["to_depth"].astype(float) <= iv["to_depth"])
    rows = df[mask]
    if rows.empty or not text_cols or not keywords:
        return 0.0, []

    combined = " ".join(rows[col].dropna().astype(str).str.cat(sep=" ") for col in text_cols)
    hit_keywords = [kw for kw in keywords if kw in combined]
    if not hit_keywords:
        return 0.0, []

    # 多样性：命中关键词种类相对关键词总数的比例
    diversity = len(hit_keywords) / len(keywords)

    # 覆盖率：区间内有多少行含有任一命中关键词
    sub = rows[text_cols].fillna("").astype(str)
    hit_mask = pd.Series(False, index=sub.index)
    for kw in hit_keywords:
        for col in text_cols:
            hit_mask |= sub[col].str.contains(kw, na=False)
    coverage = float(hit_mask.mean()) if len(hit_mask) else 0.0

    return round(0.6 * diversity + 0.4 * coverage, 3), hit_keywords


def apply_lithology_weight(intervals: list[dict], df: pd.DataFrame, keywords: list[str] | None = None) -> list[dict]:
    """检查每个矿化段深度范围内的岩性字段，命中关键词则增加证据并计分。

    检查的列：lithology, lith_lithology, lithology_around_5m, lithology_around_10m
    写回 iv["lithology_score"] ∈ [0,1]。
    """
    if keywords is None:
        keywords = DEFAULT_LITHOLOGY_KEYWORDS

    lith_cols = [c for c in ["lithology", "lith_lithology", "lithology_around_5m", "lithology_around_10m"] if c in df.columns]

    for iv in intervals:
        iv.setdefault("hit_evidence", [])
        score, hit_keywords = _keyword_evidence(iv, df, lith_cols, keywords)
        iv["lithology_score"] = score
        for kw in hit_keywords:
            iv["hit_evidence"].append(HitEvidence(field="lithology", value=kw, description=f"岩性命中关键词：{kw}"))

    return intervals


def apply_alteration_weight(intervals: list[dict], df: pd.DataFrame, keywords: list[str] | None = None) -> list[dict]:
    """检查矿化段深度范围内的描述文本，命中蚀变关键词则增加证据并计分。

    检查的列：lithology_description, lith_lithology_description, detail_description
    写回 iv["alteration_score"] ∈ [0,1]。
    """
    if keywords is None:
        keywords = DEFAULT_ALTERATION_KEYWORDS

    desc_cols = [c for c in ["lithology_description", "lith_lithology_description", "detail_description"] if c in df.columns]

    for iv in intervals:
        iv.setdefault("hit_evidence", [])
        score, hit_keywords = _keyword_evidence(iv, df, desc_cols, keywords)
        iv["alteration_score"] = score
        for kw in hit_keywords:
            iv["hit_evidence"].append(HitEvidence(field="alteration", value=kw, description=f"蚀变命中关键词：{kw}"))

    return intervals


def apply_description_weight(intervals: list[dict], df: pd.DataFrame, keywords: list[str] | None = None) -> list[dict]:
    """检查描述文本中的矿化相关关键词（如"可见明金""强烈矿化"）。

    检查的列：lithology_description, lith_lithology_description, detail, detail_description
    写回 iv["description_score"] ∈ [0,1]。
    """
    if keywords is None:
        keywords = DEFAULT_DESCRIPTION_KEYWORDS

    desc_cols = [c for c in ["lithology_description", "lith_lithology_description", "detail", "detail_description"] if c in df.columns]

    for iv in intervals:
        iv.setdefault("hit_evidence", [])
        score, hit_keywords = _keyword_evidence(iv, df, desc_cols, keywords)
        iv["description_score"] = score
        for kw in hit_keywords:
            iv["hit_evidence"].append(HitEvidence(field="description", value=kw, description=f"描述命中关键词：{kw}"))

    return intervals


# ── v2.0 A7 新增：累计夹石、品位厚度、线性评分、惩罚扣分、评分解释 ──────────


def classify_interval_type(interval: dict, au_threshold: float) -> IntervalType:
    """根据置信等级和品位强度判定矿化段类型。

    - review_required → key_review
    - high 且品位显著 → suspected_mineralization
    - 其余 → suspected_anomaly
    """
    if interval.get("confidence") == ConfidenceLevel.review_required:
        return IntervalType.key_review
    avg_au = interval.get("avg_au", 0.0)
    if interval.get("confidence") == ConfidenceLevel.high and (avg_au >= au_threshold * 1.5 or avg_au >= 0.5):
        return IntervalType.suspected_mineralization
    return IntervalType.suspected_anomaly


def calc_grade_thickness(interval: dict, df: pd.DataFrame) -> dict:
    """计算矿化段的品位厚度指标。

    grade_thickness = Σ(au_grade_numeric × sample_length)
    同时计算 thickness、max_au、weighted_avg_au。
    """
    mask = (df["hole_id"] == interval["hole_id"]) & (df["from_depth"].astype(float) >= interval["from_depth"]) & (df["to_depth"].astype(float) <= interval["to_depth"])
    rows = df[mask]
    if rows.empty:
        return {**interval, "thickness": 0, "avg_au": 0, "max_au": 0, "grade_thickness": 0}

    lengths = pd.to_numeric(rows["to_depth"]) - pd.to_numeric(rows["from_depth"])
    grades = pd.to_numeric(rows.get("au_grade_numeric", pd.Series([0] * len(rows))), errors="coerce").fillna(0)

    thickness = float(lengths.sum())
    grade_thickness = float((grades * lengths).sum())
    avg_au = round(grade_thickness / thickness, 3) if thickness > 0 else 0
    max_au = float(grades.max()) if not grades.empty else 0

    interval["thickness"] = round(thickness, 2)
    interval["avg_au"] = avg_au
    interval["max_au"] = round(max_au, 3)
    interval["grade_thickness"] = round(grade_thickness, 3)
    return interval


def linear_weighted_sum(evidence: dict, weights: dict) -> float:
    """多证据线性加权评分。

    evidence = {key: 0~1 归一化分数}
    weights = {key: weight}（权重之和应为 1）

    Returns: 0~1 之间的加权总分
    """
    total = 0.0
    for key, weight in weights.items():
        total += evidence.get(key, 0) * weight
    return round(total, 3)


def deduct_score_by_penalty(score: float, quality_issues: list, interval: dict, penalty_config: dict) -> tuple[float, list[str]]:
    """根据矿化段关联的未处理质控问题扣分或强制复核。

    penalty_config: {"medium": 0.15, "high": 0.35, "fatal": "force_review"}

    Returns:
        (adjusted_score, penalty_reasons)
    """
    reasons = []
    for issue in quality_issues:
        if issue.hole_id != interval.get("hole_id"):
            continue
        # 检查 issue 是否在区间内或有重叠
        if issue.from_depth is not None and issue.to_depth is not None:
            iv_from = interval.get("from_depth", 0)
            iv_to = interval.get("to_depth", 0)
            if issue.to_depth < iv_from or issue.from_depth > iv_to:
                continue  # 不在区间内

        level = issue.level.value
        if level == "fatal":
            return 0.0, ["fatal 级质控问题未处理，强制标记为重点复核"]
        if level in penalty_config and penalty_config[level] != "force_review":
            penalty = penalty_config[level]
            score -= penalty
            reasons.append(f"{level} 级质控问题({issue.rule_id})扣分 {penalty:.2f}")

    return max(0.0, round(score, 3)), reasons


def build_score_explanation(interval: dict) -> dict:
    """构建评分解释，输出每个分项得分和最终等级。"""
    components = interval.get("score_components", {})
    penalty_reasons = interval.get("penalty_reasons", [])
    conf = interval.get("confidence", "low")

    return {
        "hole_id": interval.get("hole_id"),
        "from": interval.get("from_depth"),
        "to": interval.get("to_depth"),
        "thickness_m": interval.get("thickness"),
        "avg_au": interval.get("avg_au"),
        "confidence": conf,
        "interval_type": interval.get("interval_type"),
        "score_breakdown": components,
        "penalties": penalty_reasons,
        "final_score": interval.get("final_score", 0),
    }
