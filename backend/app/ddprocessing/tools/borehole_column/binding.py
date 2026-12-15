"""DeerFlow compatibility binding for the single-hole chart tool."""

import json
from pathlib import Path
from typing import Annotated, Literal

from langchain.tools import InjectedToolCallId
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import Command

from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.config.paths import get_paths
from deerflow.runtime.user_context import get_effective_user_id
from deerflow.tools.types import Runtime

from .adapter import execute


@tool
def run_borehole_column(
    hole_id: str,
    dataset_id: str | None = None,
    elements: list[str] | None = None,
    output_format: Literal["svg", "json"] = "svg",
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """按钻孔号从已登记标准表生成单孔综合柱状图，返回成果、缺项和来源版本。

    Args:
        hole_id: 标准表内的孔号。
        dataset_id: 数据集标识，省略时使用当前会话的数据集。
        elements: 元素列名，可选；省略时采用采样化验表中的元素列。
        output_format: svg（默认矢量图件）或 json（结构化绘图数据）。
    """
    resolved = resolve_dataset_id(None, runtime) if dataset_id is None else dataset_id
    output_dir = None
    if runtime is not None:
        thread_data = runtime.state.get("thread_data") or {}
        if output_path := thread_data.get("outputs_path"):
            output_dir = Path(output_path)
        elif thread_id := (runtime.config or {}).get("configurable", {}).get("thread_id"):
            output_dir = get_paths().sandbox_outputs_dir(thread_id, user_id=get_effective_user_id())

    payload = execute(hole_id, resolved, elements, output_format, output_dir=output_dir)
    payload.pop("data", None)
    updates = {}
    if output_dir is not None and (artifact := payload.get("artifact")):
        artifact["path"] = f"/mnt/user-data/outputs/{artifact['path']}"
        updates["artifacts"] = [artifact["path"]]
    return Command(update={
        **updates,
        "messages": [ToolMessage(content=json.dumps(payload, ensure_ascii=False), tool_call_id=tool_call_id)],
    })
