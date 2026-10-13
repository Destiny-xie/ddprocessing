"""数据集工具函数。

包含数据集 ID 解析逻辑，供所有工具统一使用。
"""

from __future__ import annotations

import logging

from app.ddprocessing.repositories.dataset_repository import set_thread_id

logger = logging.getLogger(__name__)


def resolve_dataset_id(dataset_id: str | None, runtime) -> str | None:
    """解析数据集 ID，统一入口供所有工具调用。

    解析优先级：
    1. 显式传入的 dataset_id → 直接返回
    2. runtime.state 中的 active_dataset_id → 从 state 读取
    3. 以上都没有 → 返回 None（由 _resolve_path 的 Mode 2 走 fixture 回退）

    每次调用自动注入 thread_id 到 threading.local，确保 repo 层的
    版本快照查找限定在当前会话范围内。
    """
    # 注入 thread_id 以便 repo 层限定版本快照范围（不跨会话读取）
    thread_id = runtime.config.get("configurable", {}).get("thread_id") if runtime else None
    set_thread_id(thread_id)

    # 优先级 1：调用方显式传入
    if dataset_id:
        return dataset_id

    # 优先级 2：state 中的 active_dataset_id（由 fetch_cleaned_dataset 等工具写入）
    active = runtime.state.get("active_dataset_id") if runtime else None
    if active:
        return active

    # 优先级 3：没有指定数据集，返回 None
    # None 明确表示"未指定"，_resolve_path 在 Mode 2 中可靠地返回 fixture
    return None
