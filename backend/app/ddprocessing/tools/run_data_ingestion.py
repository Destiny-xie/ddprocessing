"""
run_data_ingestion — 钻孔数据接入 Tool

将用户上传的钻孔原始资料(DOCX)解析为 6 类标准数据表并注册数据集。
"""

import json
import pathlib
import re
import uuid
import zipfile
from datetime import UTC, datetime
from typing import Annotated

import pandas as pd
from langchain.tools import InjectedToolCallId
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import Command

from app.ddprocessing.operators.build_geological_event_table import build_geological_event_table
from app.ddprocessing.operators.build_geology_interval_table import build_geology_interval_table
from app.ddprocessing.operators.build_hole_record_table import build_hole_record_table
from app.ddprocessing.operators.build_hole_structure_table import build_hole_structure_table
from app.ddprocessing.operators.build_sample_assay_table import build_sample_assay_table
from app.ddprocessing.operators.build_survey_record_table import build_survey_record_table
from app.ddprocessing.operators.summarize_structured_tables import summarize_structured_tables
from app.ddprocessing.repositories.dataset_repository import save_dataset_snapshot
from deerflow.tools.types import Runtime

# ── 文件类别关键词映射（扩展点：新增类型时在此处添加） ────────────────
_FILE_TYPE_KEYWORDS = {
    "分层综合描述": "geology_interval",
    "分层描述": "geology_interval",
    "采样登记": "sample_assay",
    "化验结果": "sample_assay",
    "施工技术汇总": "construction_summary",
    "施工汇总": "construction_summary",
}

# ── OCR 预留接口 ───────────────────────────────────────────────────
_OCR_HOOK = None  # 预留：后续设置为 OCR 处理函数


def set_ocr_hook(hook):
    """设置 OCR 处理函数 hook(image_path) -> str。

    预留接口，当前未实现。
    """
    global _OCR_HOOK
    _OCR_HOOK = hook


# ── 文件归类 ────────────────────────────────────────────────────────


def _classify_files(file_paths: list[str]) -> dict[str, dict[str, str]]:
    """按文件名关键词识别钻孔归属和文件类别。

    Args:
        file_paths: 上传的文件路径列表

    Returns:
        {hole_id: {file_type: file_path}} 的映射

    文件命名规范示例:
        ZK3002钻孔分层综合描述表.docx
        ZK3002_钻孔施工技术汇总表.docx
        ZK3002_钻孔采样登记及化验结果表.docx
    """
    result: dict[str, dict[str, str]] = {}

    for fp in file_paths:
        path = pathlib.Path(fp)
        stem = path.stem
        name = stem  # 不含扩展名

        # 提取钻孔编号：文件开头的大写字母+数字组合
        hole_match = re.match(r"([A-Z]+\d+)", name)
        hole_id = hole_match.group(1) if hole_match else "UNKNOWN"

        # 识别文件类别
        file_type = "unknown"
        for keyword, ftype in _FILE_TYPE_KEYWORDS.items():
            if keyword in name:
                file_type = ftype
                break

        if hole_id not in result:
            result[hole_id] = {}
        result[hole_id][file_type] = str(path.resolve())

    return result


# ── DOCX 解析（施工汇总表） ────────────────────────────────────────


# ── 施工汇总表 Table 0 字段标签映射（规范化去除单位后精确匹配） ────
_FIELD_LABEL_MAP = {
    "钻孔编号": "hole_id",
    "终孔深度": "total_depth",
    "开孔日期": "open_date",
    "终孔日期": "close_date",
    "开孔倾角": "dip",
    "开孔方位角": "azimuth",
}


def _normalize_label(label: str) -> str:
    """规范化字段标签：去除单位、空格、括号。"""
    import unicodedata

    return unicodedata.normalize("NFKC", label).replace("(", "").replace(")", "").replace("（", "").replace("）", "").replace(" ", "").replace("°", "").replace("m", "").replace("M", "")


def _parse_construction_docx(docx_path: str) -> list[dict]:
    """解析施工技术汇总表 DOCX。

    该 DOCX 包含 3 个表格：
    - Table 0: 钻孔基本信息(孔号/坐标/深度/日期/倾角方位角)
    - Table 1: 测斜记录(起止深度/倾角/方位角)
    - Table 2: 钻孔结构(起止深度/孔径/类型)
    """
    from docx import Document

    doc = Document(docx_path)
    rows = []

    if len(doc.tables) < 3:
        return rows

    # Table 0: 钻孔基本信息 (4 rows x 6 cols, key-value pairs)
    t0 = doc.tables[0]
    hole_info = {"hole_id": None, "x": None, "y": None, "z": None, "total_depth": None, "exploration_line": None, "open_date": None, "close_date": None, "dip": None, "azimuth": None}

    # 坐标和勘探线特殊处理（它们不在 _FIELD_LABEL_MAP 中）
    for row in t0.rows:
        cells = [c.text.strip() for c in row.cells]
        for i in range(0, len(cells) - 1, 2):
            raw_key = cells[i]
            val = cells[i + 1] if i + 1 < len(cells) else ""
            norm_key = _normalize_label(raw_key)
            # 精确标签映射优先
            if norm_key in _FIELD_LABEL_MAP:
                field = _FIELD_LABEL_MAP[norm_key]
                hole_info[field] = val
                continue
            # 坐标 / 勘探线等特殊字段
            if "X坐标" in raw_key or ("X" == raw_key.strip() and "坐标" in raw_key):
                hole_info["x"] = val
            elif "Y坐标" in raw_key or ("Y" == raw_key.strip() and "坐标" in raw_key):
                hole_info["y"] = val
            elif "Z坐标" in raw_key or "标高" in raw_key:
                hole_info["z"] = val
            elif "勘探线" in raw_key:
                hole_info["exploration_line"] = val

    if hole_info["hole_id"]:
        hole_info["_source"] = "construction"
        hole_info["_record_type"] = "hole_info"
        rows.append(hole_info)

    # Table 1: 测斜记录 (header + data rows)
    t1 = doc.tables[1]
    for i, row in enumerate(t1.rows):
        if i == 0:
            continue  # skip header
        cells = [c.text.strip() for c in row.cells]
        if len(cells) >= 4 and cells[0]:
            rows.append(
                {
                    "hole_id": hole_info.get("hole_id", ""),
                    "from_depth": cells[0],
                    "to_depth": cells[1],
                    "inclination": cells[2],
                    "azimuth": cells[3] if len(cells) > 3 else "",
                    "_source": "construction",
                    "_record_type": "survey",
                }
            )

    # Table 2: 钻孔结构 (header + data rows)
    t2 = doc.tables[2]
    for i, row in enumerate(t2.rows):
        if i == 0:
            continue  # skip header
        cells = [c.text.strip() for c in row.cells]
        if len(cells) >= 4 and cells[0]:
            rows.append(
                {
                    "hole_id": hole_info.get("hole_id", ""),
                    "from_depth": cells[0],
                    "to_depth": cells[1],
                    "diameter": cells[2],
                    "type": cells[3] if len(cells) > 3 else "",
                    "remark": cells[4] if len(cells) > 4 else "",
                    "_source": "construction",
                    "_record_type": "structure",
                }
            )

    return rows


# ── DOCX 解析（分层描述表） ────────────────────────────────────────


def _parse_geology_interval_docx(docx_path: str) -> list[dict]:
    """解析分层综合描述表 DOCX。

    包含 1 个表格：
    - 层号/起止深度/厚度/采取率/岩性/描述
    """
    from docx import Document

    doc = Document(docx_path)
    # 提取钻孔编号：从文件名或表格标题行
    hole_id_match = re.search(r"([A-Z]+\d+)", pathlib.Path(docx_path).stem)
    hole_id = hole_id_match.group(1) if hole_id_match else ""
    rows = []

    for table in doc.tables:
        for i, row in enumerate(table.rows):
            cells = [c.text.strip() for c in row.cells]

            # 跳过表头行（包含中文表头关键词）
            if i <= 2:
                text = "".join(cells)
                if any(kw in text for kw in ("层号", "深度", "厚度", "采取率", "岩矿石", "岩性", "备注")):
                    continue

            if len(cells) >= 6 and cells[0]:
                try:
                    float(cells[0])  # 层号应该是数字
                except ValueError:
                    continue  # 跳过非数据行

                rows.append(
                    {
                        "hole_id": hole_id,
                        "layer_no": cells[0],
                        "from_depth": cells[1],
                        "to_depth": cells[2],
                        "thickness": cells[3] if len(cells) > 3 else "",
                        "recovery": cells[4] if len(cells) > 4 else "",
                        "rock_name": cells[5] if len(cells) > 5 else "",
                        "description": cells[6] if len(cells) > 6 else "",
                        "remark": cells[7] if len(cells) > 7 else "",
                        "_source": "geology",
                        "_record_type": "interval",
                    }
                )

    return rows


# ── DOCX 解析（采样化验表） ────────────────────────────────────────


def _parse_sample_assay_docx(docx_path: str) -> list[dict]:
    """解析采样登记及化验结果表 DOCX。

    包含 1 个表格，表头含元素列，动态识别。
    """
    from docx import Document

    doc = Document(docx_path)
    hole_id_match = re.search(r"([A-Z]+\d+)", pathlib.Path(docx_path).stem)
    hole_id = hole_id_match.group(1) if hole_id_match else ""
    rows = []

    for table in doc.tables:
        # 解析表头：找到包含"样号"或"样品"的行
        header_cols = []
        data_start = 0

        for i, row in enumerate(table.rows):
            cells = [c.text.strip() for c in row.cells]
            text = "".join(cells)

            # 识别表头行
            if any(kw in text for kw in ("样号", "样品", "采样", "化验")):
                header_cols = cells
                data_start = i + 1
                break

            # 也尝试第 0 行作为表头
            if i == 0 and len(cells) >= 5:
                header_cols = cells
                data_start = 1
                break

        # 映射表头到标准字段
        col_map = {}
        for j, col_name in enumerate(header_cols):
            col_lower = col_name.lower().replace(" ", "").replace("\n", "")
            # 孔段起始 / 孔段终止
            if any(kw in col_lower for kw in ("孔段起始", "起始深度", "自", "从", "from", "起")):
                col_map[j] = "from_depth"
            elif any(kw in col_lower for kw in ("孔段终止", "终止深度", "至", "到", "to", "止")):
                col_map[j] = "to_depth"
            elif any(kw in col_lower for kw in ("样号", "样品编号", "样品号", "样号", "试样编号")):
                col_map[j] = "sample_no"
            elif any(kw in col_lower for kw in ("样长", "长度", "sample_length", "样长m")):
                col_map[j] = "sample_length"
            elif any(kw in col_lower for kw in ("岩心长", "core_length", "岩矿心长")):
                col_map[j] = "core_length"
            elif any(kw in col_lower for kw in ("采取率", "回收率", "recovery")):
                col_map[j] = "recovery"
            elif any(kw in col_lower for kw in ("岩性", "岩矿石", "rock", "岩性描述")):
                col_map[j] = "rock_name"
            elif any(kw in col_lower for kw in ("孔号", "钻孔")):
                col_map[j] = "hole_id"
            else:
                # 元素列：保留原始表头，由 Operator 统一归一化
                # 不做 isascii 过滤，CaF₂(%) 等含 Unicode 下标也能保留
                col_map[j] = f"elem_{col_name.strip()}"

        # 读取数据行
        for i in range(data_start, len(table.rows)):
            cells = [c.text.strip() for c in table.rows[i].cells]
            if not cells[0]:
                continue

            row_data = {"hole_id": hole_id}
            for j, field in col_map.items():
                if j < len(cells):
                    row_data[field] = cells[j]
            # 溯源 + 类型标记
            row_data["_source"] = "sample"
            row_data["_record_type"] = "sample"
            row_data["_source_file"] = pathlib.Path(docx_path).name
            row_data["_source_row"] = i
            rows.append(row_data)

    return rows


# ── 压缩包解压 ─────────────────────────────────────────────────────


def _extract_archive(archive_path: str, extract_to: str) -> list[str]:
    """解压压缩包，返回解压后的文件路径列表。

    支持 .zip 格式，预留 .rar/.7z 扩展。
    """
    path = pathlib.Path(archive_path)
    suffix = path.suffix.lower()
    extracted = []

    if suffix == ".zip":
        with zipfile.ZipFile(archive_path, "r") as zf:
            zf.extractall(extract_to)
            for f in zf.namelist():
                full_path = pathlib.Path(extract_to) / f
                if full_path.suffix.lower() in (".docx", ".xlsx", ".csv", ".pdf"):
                    extracted.append(str(full_path.resolve()))

    # 预留 .rar / .7z 扩展（暂不实现）
    # elif suffix == ".rar": ...
    # elif suffix == ".7z": ...

    return extracted


# ── 主 Tool ─────────────────────────────────────────────────────────

_SUPPORTED_EXTENSIONS = {".docx", ".csv", ".xlsx", ".zip", ".rar", ".7z"}


@tool
def run_data_ingestion(
    file_paths: list[str],
    hole_mapping: dict[str, str] | None = None,
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """将用户上传的钻孔原始资料(DOCX)解析为 6 类标准数据表并注册数据集。

    支持单个或多个钻孔上传，支持 DOCX 直接上传或压缩包上传。
    自动按文件名识别钻孔编号和文件类别。

    Args:
        file_paths: 上传的文件路径列表
        hole_mapping: 可选，用户手动指定 {文件名: 钻孔编号} 的映射
    """
    # ── 0. 虚拟路径映射 ──────────────────────────────────────────
    # 将 /mnt/user-data/ 等虚拟路径映射为实际物理路径
    try:
        from deerflow.sandbox.tools import get_thread_data, replace_virtual_path

        thread_data = get_thread_data(runtime)
        mapped_paths = []
        for fp in file_paths:
            try:
                mapped = replace_virtual_path(fp, thread_data)
                mapped_paths.append(mapped)
            except Exception:
                mapped_paths.append(fp)
    except ImportError:
        mapped_paths = list(file_paths)

    # ── 1. 解压 & 分类 ──────────────────────────────────────────
    all_files = []
    for fp in mapped_paths:
        path = pathlib.Path(fp)
        if path.suffix.lower() in (".zip", ".rar", ".7z"):
            extract_dir = path.parent / f"_extracted_{path.stem}"
            extracted = _extract_archive(fp, str(extract_dir))
            all_files.extend(extracted)
        elif path.suffix.lower() in (".docx", ".csv", ".xlsx"):
            all_files.append(str(path.resolve()))

    if not all_files:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content="未找到可解析的文件。支持的格式: DOCX, CSV, XLSX, ZIP",
                        tool_call_id=tool_call_id,
                    )
                ],
            }
        )

    # ── 2. 文件归类 ──────────────────────────────────────────────
    classified = _classify_files(all_files)

    # 用户手动指定映射覆盖
    if hole_mapping:
        for orig_name, hole_id in hole_mapping.items():
            for hid, file_map in list(classified.items()):
                for ftype, fpath in list(file_map.items()):
                    if orig_name in fpath:
                        if hid != hole_id:
                            # 移到正确的钻孔下
                            if hole_id not in classified:
                                classified[hole_id] = {}
                            classified[hole_id][ftype] = classified[hid].pop(ftype, None)
                            if not classified[hid]:
                                del classified[hid]

    # ── 3. 解析 DOCX ────────────────────────────────────────────
    all_raw_rows: dict[str, list[dict]] = {}
    parse_errors = []

    for hole_id, file_map in classified.items():
        raw_rows = []

        # 解析施工技术汇总表
        cons_path = file_map.get("construction_summary")
        if cons_path and cons_path.endswith(".docx"):
            try:
                raw_rows.extend(_parse_construction_docx(cons_path))
            except Exception as e:
                parse_errors.append(f"{hole_id}_施工汇总: {e}")

        # 解析分层综合描述表
        geo_path = file_map.get("geology_interval")
        if geo_path and geo_path.endswith(".docx"):
            try:
                raw_rows.extend(_parse_geology_interval_docx(geo_path))
            except Exception as e:
                parse_errors.append(f"{hole_id}_分层描述: {e}")

        # 解析采样登记及化验结果表
        sample_path = file_map.get("sample_assay")
        if sample_path and sample_path.endswith(".docx"):
            try:
                raw_rows.extend(_parse_sample_assay_docx(sample_path))
            except Exception as e:
                parse_errors.append(f"{hole_id}_采样化验: {e}")

        # OCR 预留：如果文件是图片且有 OCR hook
        # if _OCR_HOOK is not None:
        #     for ftype, fpath in file_map.items():
        #         if fpath.endswith(('.png', '.jpg', '.jpeg', '.pdf')):
        #             text = _OCR_HOOK(fpath)
        #             # ... 处理 OCR 结果 ...

        if raw_rows:
            all_raw_rows[hole_id] = raw_rows

    if not all_raw_rows:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=json.dumps(
                            {
                                "status": "error",
                                "message": "所有文件解析失败",
                                "parse_errors": parse_errors,
                                "classified": {k: list(v.keys()) for k, v in classified.items()},
                            },
                            ensure_ascii=False,
                        ),
                        tool_call_id=tool_call_id,
                    )
                ],
            }
        )

    # ── 4. 按记录类型分流 + 构建 6 类标准表 ─────────────────────
    # 显式类型路由：先根据业务类型决定记录属于哪张表，再构建。
    _RECORD_TYPE_TO_TABLE = {
        "hole_info": "hole_record",
        "survey": "survey_record",
        "interval": "geology_interval",
        "sample": "sample_assay",
        "structure": "hole_structure",
        "event": "geological_event",
    }

    all_tables = {
        "hole_record": [],
        "survey_record": [],
        "geology_interval": [],
        "sample_assay": [],
        "hole_structure": [],
        "geological_event": [],
    }

    for hole_id, raw_rows in all_raw_rows.items():
        # 按 _record_type 分组
        records_by_type: dict[str, list[dict]] = {
            "hole_info": [],
            "survey": [],
            "interval": [],
            "sample": [],
            "structure": [],
            "event": [],
        }
        for row in raw_rows:
            record_type = row.get("_record_type")
            if record_type not in records_by_type:
                parse_errors.append(f"{hole_id}: 记录缺少有效 _record_type: {record_type!r}")
                continue
            records_by_type[record_type].append(row)

        # 每个 Operator 只接收同质输入
        build_steps = [
            ("hole_record", build_hole_record_table, "hole_info"),
            ("survey_record", build_survey_record_table, "survey"),
            ("geology_interval", build_geology_interval_table, "interval"),
            ("sample_assay", build_sample_assay_table, "sample"),
            ("hole_structure", build_hole_structure_table, "structure"),
            ("geological_event", build_geological_event_table, "event"),
        ]
        for table_key, build_fn, record_type in build_steps:
            try:
                # dataset_id 此时尚未生成，先用占位；注册后再统一重算 row_id
                df = build_fn(records_by_type[record_type], dataset_id="")
                if not df.empty:
                    all_tables[table_key].append(df)
            except Exception as e:
                parse_errors.append(f"{hole_id}_{table_key}: {e}")

    # 合并多钻孔数据
    merged_tables = {}
    for table_name, dfs in all_tables.items():
        if dfs:
            merged_tables[table_name] = pd.concat(dfs, ignore_index=True)
        else:
            merged_tables[table_name] = pd.DataFrame()

    # ── 5. 汇总统计 ──────────────────────────────────────────────
    summary = summarize_structured_tables(merged_tables)

    # ── 6. 注册数据集 + 保存 6 类标准表 ──────────────────────────
    # 选主表
    primary_table = None
    for preferred in ("geology_interval", "hole_record", "sample_assay"):
        if preferred in merged_tables and not merged_tables[preferred].empty:
            primary_table = merged_tables[preferred]
            break

    if primary_table is None:
        primary_table = merged_tables.get("hole_record", pd.DataFrame())

    # 先保存 6 类独立标准表到 tables/ 子目录
    import pathlib as _pathlib

    dataset_id = f"ingestion_{uuid.uuid4().hex[:12]}"
    tables_dir = _pathlib.Path(".deer-flow/ddprocessing/datasets") / dataset_id / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)
    tables_summary = {}

    # 统一 Schema：固定表补齐列头，采样表遵循基础字段 + 动态元素列顺序
    from app.ddprocessing.schemas.structured_tables import FIXED_SCHEMAS, SAMPLE_ASSAY_BASE_FIELDS

    ordered_columns = {}
    for table_name in merged_tables:
        df = merged_tables[table_name]
        if table_name in FIXED_SCHEMAS:
            # 固定表：检查意外列，补齐缺失列
            schema_cols = FIXED_SCHEMAS[table_name]
            unexpected = set(df.columns) - set(schema_cols)
            if unexpected:
                parse_errors.append(f"{table_name}: 发现未在 Schema 中的列 {sorted(unexpected)}，已保留")
                # 保留意外列（追加在标准列后），不静默删除
                ordered_columns[table_name] = list(schema_cols) + sorted(unexpected)
            else:
                ordered_columns[table_name] = list(schema_cols)
        elif table_name == "sample_assay":
            # 采样表：基础字段（含 row_id 在前）+ 动态元素列
            base = list(SAMPLE_ASSAY_BASE_FIELDS)
            dynamic = sorted(set(df.columns) - set(base))
            ordered_columns[table_name] = base + dynamic
        else:
            # 其他动态表：保留现有列
            ordered_columns[table_name] = list(df.columns)

    for table_name, table_df in merged_tables.items():
        # 补齐缺失列（含 row_id），空表也有标准列头
        cols = ordered_columns.get(table_name, list(table_df.columns))
        table_df = table_df.reindex(columns=cols)
        # 写回 merged_tables，确保后续元数据使用最终表结构
        merged_tables[table_name] = table_df
        # 业务键唯一性检查
        from app.ddprocessing.schemas.structured_tables import check_business_key_uniqueness

        conflicts = check_business_key_uniqueness(table_name, table_df)
        if conflicts:
            parse_errors.extend(conflicts)
        csv_path = tables_dir / f"{table_name}.csv"
        table_df.to_csv(str(csv_path), index=False, encoding="utf-8-sig")
        tables_summary[table_name] = len(table_df)

    # 保存主表副本到 dataset 根目录（兼容下游 QC 流程的注册逻辑，legacy 兼容视图）
    primary_csv = _pathlib.Path(".deer-flow/ddprocessing/datasets") / dataset_id / "v1.csv"
    primary_table.to_csv(str(primary_csv), index=False, encoding="utf-8-sig")

    # ── 表级 revision 初始化 ──────────────────────────────────────────────
    # 六表权威事实源保留平铺 CSV（legacy 兼容视图），同时为表级不可变 revision
    # 初始化 r1 权威副本 + revision 指针。当前只初始化地质分层表（定名审查消费），
    # 其他表在对应消费方迁移时按需初始化。
    from app.ddprocessing.repositories.dataset_repository import save_table_revision

    geo_df = merged_tables.get("geology_interval", pd.DataFrame())
    if not geo_df.empty:
        save_table_revision(
            dataset_id,
            "geology_interval",
            geo_df,
            expected_revision=0,
            reason="data_ingestion",
        )

    # 手动注册数据集（指向已存在的 CSV 文件）
    from app.ddprocessing.schemas.common import DatasetRef as _DatasetRef

    meta_dir = _pathlib.Path(".deer-flow/ddprocessing/datasets") / dataset_id
    meta = {
        "dataset_id": dataset_id,
        "source": "ingestion",
        "path": str(primary_csv.resolve()),
        "row_count": len(primary_table),
        "column_count": len(primary_table.columns),
        "created_at": datetime.now(UTC).isoformat(),
    }
    import json as _json

    with open(meta_dir / "meta.json", "w", encoding="utf-8") as f:
        _json.dump(meta, f, ensure_ascii=False, indent=2)

    dataset_ref = _DatasetRef(
        dataset_id=dataset_id,
        name="ingestion",
        version=1,
        source="ingestion",
        row_count=len(primary_table),
        column_count=len(primary_table.columns),
        created_at=datetime.now(UTC),
    )

    thread_id = runtime.config.get("configurable", {}).get("thread_id") if runtime else None

    # 保存主表快照（兼容下游 QC 流程）
    save_dataset_snapshot(
        primary_table,
        dataset_ref.dataset_id,
        reason=f"data_ingestion: {summary['total_holes']} holes, {summary['total_layers']} layers, {summary['total_samples']} samples",
        thread_id=thread_id,
    )

    # 保存表格元数据文件（使用补列后的最终表结构）
    tables_meta = {
        "dataset_id": dataset_ref.dataset_id,
        "tables": {
            k: {
                "row_count": len(v),
                "columns": list(v.columns),
                # 地质事件表当前未实现事件抽取，标记为 not_requested
                **({"materialization_state": "not_requested"} if k == "geological_event" else {}),
            }
            for k, v in merged_tables.items()
        },
        "summary": summary,
    }
    with open(tables_dir / "tables_meta.json", "w", encoding="utf-8") as f:
        _json.dump(tables_meta, f, ensure_ascii=False, indent=2)

    # ── 7. 返回结果 ──────────────────────────────────────────────
    hole_details = {}
    for hole_id in all_raw_rows:
        tables_found = []
        for ftype in classified.get(hole_id, {}):
            tables_found.append(ftype)
        hole_details[hole_id] = tables_found

    message_parts = [
        "## 数据接入完成",
        "",
        "### 汇总统计",
        f"- 钻孔数: {summary['total_holes']}",
        f"- 总进尺: {summary['total_footage_m']:.1f}m",
        f"- 地质分层数: {summary['total_layers']}",
        f"- 化验样品数: {summary['total_samples']}",
        f"- 测斜记录数: {summary['total_survey_records']}",
        f"- 钻孔结构段数: {summary['total_structure_segments']}",
        "- 地质事件: 未请求抽取",
        "",
        "### 数据集",
        f"- 数据集 ID: `{dataset_ref.dataset_id}`",
        f"- 版本: v{dataset_ref.version}",
        "",
        "### 已识别的钻孔与文件",
    ]
    for hole_id, ft in hole_details.items():
        message_parts.append(f"- **{hole_id}**: {', '.join(ft)}")

    if parse_errors:
        message_parts.append("")
        message_parts.append("### 解析警告")
        for err in parse_errors:
            message_parts.append(f"- ⚠ {err}")

    message_parts.append("")
    message_parts.append("> 数据集已就绪，可进入 QC 检查流程。")

    return Command(
        update={
            "active_dataset_id": dataset_ref.dataset_id,
            "active_dataset_version": dataset_ref.version,
            "messages": [
                ToolMessage(
                    content=json.dumps(
                        {
                            "status": "ready",
                            "dataset_id": dataset_ref.dataset_id,
                            "version": dataset_ref.version,
                            "summary": summary,
                            "holes": hole_details,
                            "tables": {k: len(v) for k, v in merged_tables.items()},
                            # 各表物化状态：事件表未请求抽取，Agent 可据此区分"未抽取"与"无事件"
                            "table_states": {
                                "geological_event": "not_requested",
                            },
                            "parse_warnings": parse_errors,
                            "display": "\n".join(message_parts),
                        },
                        ensure_ascii=False,
                    ),
                    tool_call_id=tool_call_id,
                )
            ],
        }
    )
