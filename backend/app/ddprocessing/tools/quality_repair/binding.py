"""Agent binding for confirmed structured QC repair and quarantine."""

import json
from typing import Annotated

from langchain.tools import InjectedToolCallId
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import Command

from app.ddprocessing.tools.quality_repair.adapter import execute_repair
from app.ddprocessing.tools.quality_repair.core import RepairOverride
from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime


@tool
def run_quality_repair(
    action: str,
    dataset_id: str | None = None,
    confirmation_id: str = "",
    row_ids: list[str] | None = None,
    skip_issue_ids: list[str] | None = None,
    override_fixes: list[RepairOverride] | None = None,
    reason: str = "",
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
    table_name: str | None = None,
) -> Command:
    """预览并确认单张标准表的修复或行隔离，或标记重传。

    Args:
        action: patch（修复）、quarantine（隔离）、reupload（标记重传）。
        dataset_id: 已登记数据集 ID，省略时使用当前会话的数据集。
        confirmation_id: 显式确认后传入预览返回的 ID。
        row_ids: 预览时限定目标行；隔离时必填且来自同一张表。确认时可省略。
        skip_issue_ids: 从预览中跳过 repair_id，兼容 hole_id:action_type，返回需重新确认的预览。
        override_fixes: 以 repair_id 和 after_value 修改预览样长，返回需重新确认的预览。
        reason: 操作原因。
        table_name: patch 默认 sample_assay；geology_interval 可修复微小重叠和间隙。隔离默认从 row_id 推断。
    """
    ds_id = resolve_dataset_id(dataset_id, runtime) if dataset_id != "" else None
    thread_id = runtime.config.get("configurable", {}).get("thread_id") if runtime else None
    result = execute_repair(action, ds_id, confirmation_id, row_ids, skip_issue_ids, override_fixes, reason, thread_id, table_name)
    return Command(update={
        **result.state_updates,
        "messages": [ToolMessage(content=json.dumps(result.payload, ensure_ascii=False), tool_call_id=tool_call_id)],
    })
