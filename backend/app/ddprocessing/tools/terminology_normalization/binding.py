"""DeerFlow binding for the terminology-normalization tool."""

import json
from typing import Annotated

from langchain.tools import InjectedToolCallId
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import Command

from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime

from .adapter import execute_normalization


@tool
def run_terminology_normalization(
    action: str,
    dataset_id: str | None = None,
    domains: list[str] | None = None,
    confirmation_id: str = "",
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """预览或应用地质术语规范化，绑定 geology_interval 表 revision。

    Args:
        action: ``preview`` 生成逐行规范化结果，``apply`` 原子写入新表 revision。
        dataset_id: 数据集标识；默认读取 Agent state 的 active_dataset_id。
        domains: 可选词典领域列表，默认使用岩性、蚀变、矿物、构造四类。
        confirmation_id: apply 时必填，必须来自当前数据集 geology_interval 表的 preview。
    """

    result = execute_normalization(action, resolve_dataset_id(dataset_id, runtime), domains, confirmation_id)
    return Command(update={
        **result.state_updates,
        "messages": [ToolMessage(content=json.dumps(result.payload, ensure_ascii=False), tool_call_id=tool_call_id)],
    })
