"""Read the selected standard tables and persist the requested chart artifact."""

import json
import logging
import re
from pathlib import Path
from typing import Literal
from xml.etree.ElementTree import ParseError, parse

from pydantic import ValidationError

from app.ddprocessing.operators.borehole_column import TRACK_TABLES, ContractError, build_borehole_column
from app.ddprocessing.repositories.borehole_column_repository import save_borehole_column
from app.ddprocessing.repositories.dataset_repository import read_structured_table
from app.ddprocessing.schemas.borehole_column import BoreholeColumnRequest
from app.ddprocessing.tools.runtime import ToolContext

from .core import build_payload
from .core_render import LEGEND_KEYS, SVG_NS, render_svg

logger = logging.getLogger(__name__)

_LEGEND_DIR = Path(__file__).with_name("assets")
_PATH_COMMANDS = re.compile(r"[MmLlHhVvCcSsQqTtAaZz0-9eE,.\s+-]+")


def _load_patterns() -> dict[str, tuple[str, ...]]:
    """Copy only trusted path geometry into the generated SVG."""
    patterns = {}
    for key in LEGEND_KEYS:
        root = parse(_LEGEND_DIR / f"{key}.svg").getroot()
        paths = tuple(node.get("d", "") for node in root.iter(f"{{{SVG_NS}}}path"))
        if not paths or not all(_PATH_COMMANDS.fullmatch(path) for path in paths):
            raise ValueError(f"岩性图例路径无效: {key}")
        patterns[key] = paths
    return patterns


def _error(status: str, code: str, message: str, **fields) -> dict:
    return {"status": status, "error_code": code, "error": message, **fields}


def execute(
    hole_id: str,
    dataset_id: str | None,
    elements: list[str] | None,
    output_format: Literal["svg", "json"],
    *,
    output_dir: Path | None = None,
) -> dict:
    try:
        request = BoreholeColumnRequest(hole_id=hole_id, dataset_id=dataset_id, elements=elements, output_format=output_format)
    except ValidationError as exc:
        return _error("blocked", "COLUMN_INVALID_REQUEST", "孔号、数据集 ID、元素列或输出格式无效。",
                      invalid_fields=[str(item["loc"][0]) for item in exc.errors(include_input=False)])
    if request.dataset_id is None:
        return _error("blocked", "COLUMN_DATASET_REQUIRED", "请先接入标准表或指定一个已登记的数据集。")

    tables = {}
    sources = {}
    for table in ("hole_record", *TRACK_TABLES):
        try:
            frame, version = read_structured_table(request.dataset_id, table)
        except FileNotFoundError:
            if table == "hole_record":
                return _error("blocked", "COLUMN_COLLAR_MISSING", "未找到已登记数据集的孔口标准表。", table=table)
            sources[table] = {"status": "missing", "revision": None, "sha256": None}
            continue
        except (OSError, ValueError):
            logger.warning("Could not read borehole column source: %s", table, exc_info=True)
            return _error("failed", "COLUMN_SOURCE_READ_FAILED", "来源标准表读取或完整性校验失败。", table=table)
        tables[table] = frame
        sources[table] = {"status": "read", "revision": version["revision"], "sha256": version["sha256"]}

    try:
        profile = build_borehole_column(tables, request.hole_id, request.elements)
    except ContractError as exc:
        return _error("blocked", exc.code, str(exc), table=exc.table)
    payload = build_payload(request, profile, sources)
    try:
        if request.output_format == "svg":
            metadata = {key: payload[key] for key in ("schema_version", "dataset_id", "hole_id", "parameters", "sources")}
            content = render_svg(profile, metadata, _load_patterns())
        else:
            content = json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2)
        payload["artifact"] = save_borehole_column(content, request.output_format, output_dir)
    except (OSError, ValueError, ParseError):
        logger.warning("Could not publish borehole column artifact", exc_info=True)
        return _error("failed", "COLUMN_ARTIFACT_FAILED", "柱状图图例读取、绘制或保存失败。")
    return payload


def run(
    context: ToolContext,
    hole_id: str,
    dataset_id: str | None = None,
    elements: list[str] | None = None,
    output_format: Literal["svg", "json"] = "svg",
) -> dict:
    """Execute using only the host-provided workspace and current dataset."""
    with context.storage():
        return execute(hole_id, context.resolve_dataset_id(dataset_id), elements, output_format)
