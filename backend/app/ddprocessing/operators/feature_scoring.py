"""
阶段2 Step2.5 — 成矿有利特征提取与围岩分析算子

本文件实现：
1. score_favorable_lithology       — 单行岩性关键词命中评分（0 或 1）
2. score_favorable_alteration      — 单行蚀变关键词命中评分（0 或 1）
3. calculate_prospectivity_score   — 加权综合成矿有利度评分
4. analyze_feature_strength        — 多阈值特征强度对比（对应 T006）
5. analyze_wallrock_distribution   — 矿化段上下围岩岩性分布（对应 T007）
"""

import pandas as pd

# ── 默认关键词（阶段8 将从 config/rules/*.yaml 加载） ─────────────────────────

_FAVORABLE_LITHOLOGY = [
    "金矿化碎裂岩",
    "碎裂蚀变泥岩",
    "硅化碎裂岩",
    "含炭硅质岩",
    "白云质泥岩",
    "变质粉砂质泥岩",
]

_FAVORABLE_ALTERATION = [
    "黄铁矿化",
    "石英脉",
    "硅化",
    "褐铁矿化",
    "绢云母化",
    "绿泥石化",
]

_MINERALIZATION_KEYWORDS = [
    "金矿化",
    "可见明金",
    "强烈矿化",
    "稠密浸染",
    "黄铁矿化",
    "石英脉",
    "硅化",
    "褐铁矿化",
]


def score_favorable_lithology(df: pd.DataFrame, keywords: list[str] | None = None) -> pd.Series:
    """检查每行的岩性字段是否命中有利岩性关键词，命中返回 1.0，否则 0.0。

    检查的列：lithology, lith_lithology
    """
    if keywords is None:
        keywords = _FAVORABLE_LITHOLOGY

    cols = [c for c in ["lithology", "lith_lithology"] if c in df.columns]
    if not cols:
        return pd.Series(0.0, index=df.index)

    # 拼接每行的岩性文本，任一关键词命中即得 1 分
    combined = df[cols].fillna("").astype(str).agg(" ".join, axis=1)
    pattern = "|".join(keywords)
    return combined.str.contains(pattern, na=False).astype(float)


def score_favorable_alteration(df: pd.DataFrame, keywords: list[str] | None = None) -> pd.Series:
    """检查每行描述文本是否命中有利蚀变关键词，命中返回 1.0，否则 0.0。

    检查的列：lithology_description, lith_lithology_description, detail_description
    """
    if keywords is None:
        keywords = _FAVORABLE_ALTERATION

    cols = [c for c in ["lithology_description", "lith_lithology_description", "detail_description"] if c in df.columns]
    if not cols:
        return pd.Series(0.0, index=df.index)

    combined = df[cols].fillna("").astype(str).agg(" ".join, axis=1)
    pattern = "|".join(keywords)
    return combined.str.contains(pattern, na=False).astype(float)


def calculate_prospectivity_score(df: pd.DataFrame, weights: dict[str, float] | None = None) -> pd.Series:
    """加权综合成矿有利度评分，归一化到 [0, 1]。

    默认权重：au=0.5, lithology=0.3, alteration=0.2
    au 分量先做 min-max 归一化。
    """
    if weights is None:
        weights = {"au": 0.5, "lithology": 0.3, "alteration": 0.2}

    result = pd.Series(0.0, index=df.index)

    # ── Au 分量：min-max 归一化 ──
    if "au_grade_numeric" in df.columns and weights.get("au", 0) > 0:
        au = df["au_grade_numeric"].fillna(0)
        au_min, au_max = au.min(), au.max()
        if au_max > au_min:
            result += weights["au"] * (au - au_min) / (au_max - au_min)

    # ── 岩性分量 ──
    if weights.get("lithology", 0) > 0:
        result += weights["lithology"] * score_favorable_lithology(df)

    # ── 蚀变分量 ──
    if weights.get("alteration", 0) > 0:
        result += weights["alteration"] * score_favorable_alteration(df)

    return result.clip(0.0, 1.0)


def analyze_feature_strength(df: pd.DataFrame, au_thresholds: list[float]) -> dict:
    """多阈值特征强度对比（对应 Agent 测试任务 T006）。

    对每个 Au 阈值：
    1. 筛选 au_grade_numeric >= threshold 的行
    2. 统计岩性分布（各岩性占比排名）
    3. 统计矿化/蚀变关键词出现频率排名

    Returns:
        {
            "0.1": {
                "candidate_count": 15,
                "lithology_ranking": [{"name": "金矿化碎裂岩", "count": 8, "ratio": 0.53}, ...],
                "keyword_ranking": [{"name": "黄铁矿化", "count": 12, "ratio": 0.80}, ...],
            },
            "0.5": {...},
        }
    """
    if "au_grade_numeric" not in df.columns:
        return {}

    results: dict = {}
    all_keywords = _MINERALIZATION_KEYWORDS
    desc_cols = [c for c in ["lithology_description", "lith_lithology_description"] if c in df.columns]

    for threshold in au_thresholds:
        key = str(threshold)
        # 筛选候选行
        cand = df[df["au_grade_numeric"] >= threshold]
        total = len(cand)

        if total == 0:
            results[key] = {"candidate_count": 0, "lithology_ranking": [], "keyword_ranking": []}
            continue

        # ── 岩性分布排名 ──
        lith_col = "lithology" if "lithology" in cand.columns else None
        if lith_col:
            lith_counts = cand[lith_col].value_counts()
            lith_ranking = [{"name": name, "count": int(cnt), "ratio": round(cnt / total, 3)} for name, cnt in lith_counts.head(10).items()]
        else:
            lith_ranking = []

        # ── 关键词频率排名 ──
        if desc_cols:
            combined = cand[desc_cols].fillna("").astype(str).agg(" ".join, axis=1)
            kw_ranking = []
            for kw in all_keywords:
                cnt = combined.str.contains(kw, na=False).sum()
                if cnt > 0:
                    kw_ranking.append({"name": kw, "count": int(cnt), "ratio": round(cnt / total, 3)})
            kw_ranking.sort(key=lambda x: x["count"], reverse=True)
        else:
            kw_ranking = []

        results[key] = {
            "candidate_count": total,
            "lithology_ranking": lith_ranking,
            "keyword_ranking": kw_ranking,
        }

    return results


def analyze_wallrock_distribution(
    df: pd.DataFrame,
    intervals: list[dict],
    buffers: list[float] | None = None,
) -> list[dict]:
    """矿化段上下围岩岩性分布分析（对应 Agent 测试任务 T007）。

    对每个矿化段，分析其上盘（hanging_wall）和下盘（foot_wall）
    在指定 buffer 距离内的岩性分布。

    Args:
        intervals: 矿化段 dict 列表（来自 merge_continuous_intervals）。
        buffers: buffer 距离列表(m)，默认 [5, 10, 15, 20]。

    Returns:
        [{interval_id, hole_id, from_depth, to_depth,
          wallrock: {5: {hanging_wall: {...}, foot_wall: {...}}, ...}}]
    """
    if buffers is None:
        buffers = [5, 10, 15, 20]

    df = df.copy()
    df["from_depth"] = pd.to_numeric(df["from_depth"], errors="coerce")
    df["to_depth"] = pd.to_numeric(df["to_depth"], errors="coerce")
    lith_col = "lithology" if "lithology" in df.columns else None

    results: list[dict] = []
    for iv in intervals:
        hole_id = iv["hole_id"]
        iv_from = iv["from_depth"]
        iv_to = iv["to_depth"]
        hole_data = df[df["hole_id"] == hole_id]

        entry: dict = {
            "interval_id": f"{hole_id}_{iv_from}_{iv_to}",
            "hole_id": hole_id,
            "from_depth": iv_from,
            "to_depth": iv_to,
            "wallrock": {},
        }

        for buf in buffers:
            buf_key = int(buf)
            # 上盘：矿化段起始深度向上 buf 米范围
            hw = hole_data[(hole_data["to_depth"] <= iv_from) & (hole_data["from_depth"] >= iv_from - buf)]
            # 下盘：矿化段终止深度向下 buf 米范围
            fw = hole_data[(hole_data["from_depth"] >= iv_to) & (hole_data["to_depth"] <= iv_to + buf)]

            entry["wallrock"][buf_key] = {
                "hanging_wall": _count_lithology(hw, lith_col),
                "foot_wall": _count_lithology(fw, lith_col),
            }

        results.append(entry)

    return results


def _count_lithology(subset: pd.DataFrame, lith_col: str | None) -> dict:
    """统计子集中各岩性的数量和占比。"""
    if lith_col is None or subset.empty:
        return {}
    counts = subset[lith_col].value_counts()
    total = len(subset)
    return {name: {"count": int(cnt), "ratio": round(cnt / total, 3)} for name, cnt in counts.items()}
