"""DeerFlow binding for drillhole intake."""

import json
from pathlib import Path
from typing import Annotated

from docx import Document
from langchain.tools import InjectedToolCallId
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import Command

from app.ddprocessing.operators._intake_documents import classify_source, parse_document
from app.ddprocessing.tools.ingestion.adapter import ingest
from deerflow.sandbox.tools import get_thread_data, replace_virtual_path
from deerflow.tools.types import Runtime


def _classify_files(file_paths: list[str]) -> dict[str, dict[str, str]]:
    """Retain the classifier entry used by the ingestion verification script."""
    classified: dict[str, dict[str, str]] = {}
    for name in file_paths:
        hole_id, source_type = classify_source(name)
        classified.setdefault(hole_id, {})[source_type] = str(Path(name).resolve())
    return classified


def _parse_construction_docx(path: str) -> list[dict]:
    return parse_document("construction_summary", Document(path), path)


def _parse_geology_interval_docx(path: str) -> list[dict]:
    return parse_document("geology_interval", Document(path), path)


def _parse_sample_assay_docx(path: str) -> list[dict]:
    return parse_document("sample_assay", Document(path), path)


@tool
def run_data_ingestion(
    file_paths: list[str],
    hole_mapping: dict[str, str] | None = None,
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """将用户上传的钻孔原始资料（DOCX 或含 DOCX 的 ZIP）注册为 6 类标准表。

    Args:
        file_paths: 上传的文件路径列表。
        hole_mapping: 可选，用户手动指定 {文件名: 钻孔编号} 的映射。
    """
    thread_data = get_thread_data(runtime) if runtime else None
    paths = [Path(replace_virtual_path(path, thread_data) if thread_data else path) for path in file_paths]
    thread_id = runtime.config.get("configurable", {}).get("thread_id") if runtime else None
    result = ingest(paths, hole_mapping, retain_legacy_files=True, thread_id=thread_id)
    return Command(
        update={
            **result.state_updates,
            "messages": [ToolMessage(content=json.dumps(result.payload, ensure_ascii=False), tool_call_id=tool_call_id)],
        }
    )
