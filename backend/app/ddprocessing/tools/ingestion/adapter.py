"""Read a selected upload set and register its structured drillhole tables."""

from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path
from typing import BinaryIO
from zipfile import BadZipFile, ZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from lxml.etree import XMLSyntaxError

from app.ddprocessing.operators import summarize_structured_tables
from app.ddprocessing.operators._intake_documents import classify_source, parse_document
from app.ddprocessing.repositories.dataset_repository import register_structured_dataset
from app.ddprocessing.tools.runtime import ToolContext, ToolResult

from .core import build_tables


def _uploaded_paths(file_paths: list[str], uploads_dir: Path | None) -> list[Path]:
    if uploads_dir is None:
        raise ValueError("缺少当前会话的上传目录。")
    root = uploads_dir.resolve()
    paths = []
    for entry in file_paths:
        path = (root / entry).resolve()
        if not path.is_relative_to(root):
            raise ValueError("上传文件路径超出当前会话的上传目录。")
        paths.append(path)
    return list(dict.fromkeys(paths))


def _documents(path: Path) -> Iterator[tuple[str, str | BinaryIO]]:
    if path.suffix.lower() == ".docx":
        yield path.name, str(path)
    elif path.suffix.lower() == ".zip":
        with ZipFile(path) as archive:
            for member in archive.infolist():
                if member.is_dir() or Path(member.filename).suffix.lower() != ".docx":
                    continue
                with archive.open(member) as stream:
                    yield Path(member.filename).name, stream
    else:
        raise ValueError("钻孔原始资料接入支持 DOCX 和包含 DOCX 的 ZIP。")


def _read_sources(paths: list[Path], hole_mapping: dict[str, str]) -> tuple[list[dict], dict[str, list[str]], list[str]]:
    records = []
    holes: dict[str, list[str]] = defaultdict(list)
    seen = set()
    warnings = []
    for path in paths:
        try:
            source_count = 0
            for name, source in _documents(path):
                source_count += 1
                hole, kind = classify_source(name)
                mapped_hole = hole_mapping.get(name)
                if kind == "unknown":
                    warnings.append(f"{name} 的文件名无法识别为钻孔资料。")
                    continue
                try:
                    rows = parse_document(kind, Document(source), name)
                except (OSError, BadZipFile, PackageNotFoundError, XMLSyntaxError, ValueError, KeyError) as exc:
                    warnings.append(f"{name} 解析失败（{type(exc).__name__}）。")
                    continue
                if mapped_hole:
                    for row in rows:
                        row["hole_id"] = mapped_hole
                source_holes = {str(row["hole_id"]) for row in rows if row.get("hole_id")}
                if not source_holes:
                    warnings.append(f"{name} 未解析出带钻孔编号的记录。")
                    continue
                for hole_id in sorted(source_holes):
                    key = (hole_id, kind)
                    if key in seen:
                        raise DuplicateSourceError(f"{hole_id} 有多份同类资料（{kind}），请选择一份后重试。")
                    seen.add(key)
                    holes[hole_id].append(kind)
                records.extend(row for row in rows if row.get("hole_id"))
                if not mapped_hole and hole != "UNKNOWN" and hole not in source_holes:
                    warnings.append(f"{name} 的文件名孔号与表内孔号不同，已采用表内孔号。")
            if not source_count:
                warnings.append(f"{path.name} 未找到 DOCX 资料。")
        except (OSError, BadZipFile, ValueError) as exc:
            warnings.append(f"{path.name} 读取失败（{type(exc).__name__}）。")
    return records, dict(holes), warnings


class DuplicateSourceError(Exception):
    """The upload selection contains competing sources for one table and hole."""


def ingest(
    paths: list[Path],
    hole_mapping: dict[str, str] | None = None,
    *,
    retain_legacy_files: bool = False,
    thread_id: str | None = None,
) -> ToolResult:
    if not paths:
        return ToolResult({"status": "error", "message": "请选择当前会话上传的钻孔 DOCX 或 ZIP。"})
    try:
        rows, holes, warnings = _read_sources(paths, hole_mapping or {})
    except DuplicateSourceError as exc:
        return ToolResult({"status": "error", "message": str(exc)})
    tables, table_warnings = build_tables(rows)
    warnings.extend(table_warnings)
    if all(table.empty for table in tables.values()):
        return ToolResult({"status": "error", "message": "未解析出可接入的钻孔记录。", "parse_warnings": warnings})

    summary = summarize_structured_tables(tables)
    summary["total_holes"] = len(holes)
    try:
        dataset_id = register_structured_dataset(tables, summary, retain_legacy_files=retain_legacy_files, thread_id=thread_id)
    except (OSError, ValueError):
        return ToolResult({"status": "error", "message": "标准表保存失败，请重试。", "parse_warnings": warnings})
    return ToolResult(
        {
            "status": "ready",
            "dataset_id": dataset_id,
            "version": 1,
            "summary": summary,
            "holes": holes,
            "tables": {name: len(table) for name, table in tables.items()},
            "table_states": {"geological_event": "not_requested"},
            "parse_warnings": warnings,
            "display": (
                f"已接入 {summary['total_holes']} 个钻孔、{summary['total_layers']} 个分层、"
                f"{summary['total_samples']} 个样品。数据集 {dataset_id}。"
            ),
        },
        {"active_dataset_id": dataset_id, "active_dataset_version": 1},
    )


def run(context: ToolContext, file_paths: list[str], hole_mapping: dict[str, str] | None = None) -> ToolResult:
    try:
        paths = _uploaded_paths(file_paths, context.uploads_dir)
    except (OSError, ValueError) as exc:
        return ToolResult({"status": "error", "message": str(exc)})
    with context.storage():
        return ingest(paths, hole_mapping)
