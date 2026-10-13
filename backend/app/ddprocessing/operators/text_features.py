"""
文本特征提取与词典映射算子

v2.0 A5: 提供地质描述文本的 token 提取、词典差集、相似度推荐、
否定词过滤和指标关键词抽取功能。
"""

import re

import pandas as pd

# 地质特征字符 — 用于从描述文本中筛选地质相关 token
_GEO_CHARS = set("岩矿石砂泥质化脉蚀变碎斑岗英解云炭硅钙铁铜金银铅锌锰硫磷萤晶粒片麻理壳")


def _is_geo_token(token: str) -> bool:
    """判断 token 是否与地质相关（至少包含一个地质特征字符）。"""
    return any(c in _GEO_CHARS for c in token)


def extract_unique_tokens(df: pd.DataFrame, text_cols: list[str]) -> set[str]:
    """从指定文本列中提取唯一的、地质相关的 token。

    按常见分隔符（，。；、）切分后，筛选含地质特征字符且长度 ≥ 2 的片段。
    """
    tokens: set[str] = set()
    for col in text_cols:
        if col not in df.columns:
            continue
        for text in df[col].dropna().astype(str):
            for seg in re.split(r"[，。；、\s]+", text):
                seg = seg.strip()
                if len(seg) >= 2 and _is_geo_token(seg):
                    tokens.add(seg)
    return tokens


def filter_unmapped_terms(tokens: set[str], lexicon: dict[str, str]) -> set[str]:
    """过滤出词典中不存在的地质 token（未登记词）。"""
    return {t for t in tokens if t not in lexicon}


def calc_similarity(term: str, candidates: list[str]) -> list[tuple[str, float]]:
    """基于编辑距离计算 term 与候选词的相似度。

    返回按相似度降序排列的 [(candidate, score), ...]。
    """
    results = []
    for c in candidates:
        dist = _levenshtein(term, c)
        max_len = max(len(term), len(c))
        score = 1.0 - dist / max_len if max_len > 0 else 1.0
        results.append((c, score))
    results.sort(key=lambda x: x[1], reverse=True)
    return results


def _levenshtein(s1: str, s2: str) -> int:
    """编辑距离（Levenshtein distance）。"""
    if len(s1) < len(s2):
        return _levenshtein(s2, s1)
    if len(s2) == 0:
        return len(s1)
    prev = list(range(len(s2) + 1))
    curr = [0] * (len(s2) + 1)
    for i, c1 in enumerate(s1):
        curr[0] = i + 1
        for j, c2 in enumerate(s2):
            curr[j + 1] = min(
                curr[j] + 1,
                prev[j + 1] + 1,
                prev[j] + (0 if c1 == c2 else 1),
            )
        prev, curr = curr, prev
    return prev[-1]


def filter_negation_words(tokens: list[str], keyword: str, window: int = 3) -> bool:
    """检查 keyword 前 window 个词内是否存在否定词。

    否定词：未、无、不含、未见、未发现、缺失、不发育。

    Returns:
        True 表示 keyword 被否定（不应标记为命中）
    """
    negation_words = {"未", "无", "不含", "未见", "未发现", "缺失", "不发育"}
    for i, token in enumerate(tokens):
        if token == keyword:
            start = max(0, i - window)
            for j in range(start, i):
                if tokens[j] in negation_words:
                    return True
    return False


def extract_indicator_keywords(df: pd.DataFrame, keyword_config: dict[str, list[str]]) -> dict[str, pd.Series]:
    """从文本列中提取成矿指标关键词。

    合并每行的所有文本列后，对每个指标检查关键词是否出现。

    Args:
        df: 包含文本描述的 DataFrame
        keyword_config: {指标名: [同义词1, 同义词2, ...]}，
            如 {"pyrite": ["黄铁矿", "黄铁"], "silicification": ["硅化"]}

    Returns:
        {指标名: bool Series}
    """
    text_cols = [c for c in ["lithology_description", "detail_description"] if c in df.columns]
    if not text_cols:
        return {}

    combined = df[text_cols[0]].fillna("").astype(str)
    for col in text_cols[1:]:
        combined = combined + " " + df[col].fillna("").astype(str)

    result: dict[str, pd.Series] = {}
    for indicator_name, keywords in keyword_config.items():
        pattern = "|".join(re.escape(k) for k in keywords)
        result[indicator_name] = combined.str.contains(pattern, na=False)

    return result
