"""
run_lexicon_management — 词典管理 Tool

管理词典操作: 扫描未登记词、提取指标关键词、执行词典映射替换。
合并 feature_lexicon.py 的 3 个工具。
"""

import json
from typing import Annotated

from langchain.tools import InjectedToolCallId
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import Command

from app.ddprocessing.operators.text_features import (
    extract_indicator_keywords,
    extract_unique_tokens,
    filter_unmapped_terms,
)
from app.ddprocessing.repositories.dataset_repository import (
    load_dataset,
)
from app.ddprocessing.repositories.lexicon_repository import load_lexicon
from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime

_DOMAINS = ["lithology", "alteration", "mineral", "structure"]
_TEXT_COLS = ["lithology_description", "detail_description"]

_VALID_ACTIONS = {"scan", "keywords", "apply"}


@tool
def run_lexicon_management(
    action: str,
    dataset_id: str | None = None,
    domains: list[str] | None = None,
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """管理词典操作: 扫描未登记词、提取指标关键词。

    Args:
        action: 操作类型 — "scan" / "keywords"。apply 已废弃，请改用 run_terminology_normalization。
        dataset_id: 数据集标识（可选，默认从 state 读取）
        domains: 词典领域列表，默认全部
    """
    if action not in _VALID_ACTIONS:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"无效 action: {action!r}，合法值: {sorted(_VALID_ACTIONS)}",
                        tool_call_id=tool_call_id,
                    )
                ],
            }
        )

    # ── apply 已废弃（deprecated）──────────────────────────────────────
    # 旧 apply 采用顺序替换且覆盖源列，无预览确认与审计。
    # 术语规范化统一改由 run_terminology_normalization（preview→确认→apply）承担。
    if action == "apply":
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=("action='apply' 已废弃。地质术语规范化请使用 run_terminology_normalization(action='preview') 预览，用户确认后再 apply(confirmation_id=...)。"),
                        tool_call_id=tool_call_id,
                    )
                ],
            }
        )

    domains = domains or _DOMAINS
    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)

    # ── scan: 扫描未登记词 ────────────────────────────────────────────────
    if action == "scan":
        cols = [c for c in _TEXT_COLS if c in df.columns]
        all_tokens = extract_unique_tokens(df, cols)

        result = {}
        total = 0
        for domain in domains:
            lexicon = load_lexicon(domain)
            unmapped = sorted(filter_unmapped_terms(all_tokens, lexicon))
            result[domain] = unmapped
            total += len(unmapped)

        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=json.dumps(
                            {
                                "status": "ok",
                                "total_geo_tokens": len(all_tokens),
                                "total_unmapped": total,
                                "unmapped_by_domain": result,
                                "note": "未登记词暂不自动推荐；如需统一术语请使用 run_terminology_normalization(action='preview') 预览确认。",
                            },
                            ensure_ascii=False,
                        ),
                        tool_call_id=tool_call_id,
                    )
                ],
            }
        )

    # ── keywords: 提取指标关键词 ──────────────────────────────────────────
    if action == "keywords":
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

        indicators = extract_indicator_keywords(df, keyword_config)
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=json.dumps(
                            {
                                "status": "ok",
                                "indicators": {
                                    indicator: {
                                        "hit_count": int(s.sum()),
                                        "hit_ratio": round(float(s.sum() / len(s)), 3),
                                    }
                                    for indicator, s in indicators.items()
                                },
                            },
                            ensure_ascii=False,
                        ),
                        tool_call_id=tool_call_id,
                    )
                ],
            }
        )
