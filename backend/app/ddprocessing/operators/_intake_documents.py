"""Private classifiers and parsers for already-loaded drillhole documents."""

from __future__ import annotations

import re
from pathlib import PurePath
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from docx.document import Document


_FILE_TYPE_KEYWORDS = {
    "分层综合描述": "geology_interval",
    "分层描述": "geology_interval",
    "采样登记": "sample_assay",
    "化验结果": "sample_assay",
    "施工技术汇总": "construction_summary",
    "施工汇总": "construction_summary",
}


def classify_source(name: str) -> tuple[str, str]:
    stem = PurePath(name).stem
    hole_match = re.match(r"([A-Z]+\d+)", stem)
    hole_id = hole_match.group(1) if hole_match else "UNKNOWN"
    source_type = next((kind for keyword, kind in _FILE_TYPE_KEYWORDS.items() if keyword in stem), "unknown")
    return hole_id, source_type


def parse_document(source_type: str, doc: Document, source_name: str) -> list[dict]:
    if source_type == "construction_summary":
        return _parse_construction(doc)
    if source_type == "geology_interval":
        return _parse_geology_interval(doc, source_name)
    if source_type == "sample_assay":
        return _parse_sample_assay(doc, source_name)
    raise ValueError(f"无法识别钻孔资料类型: {source_name}")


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


def _parse_construction(doc: Document) -> list[dict]:
    """解析施工技术汇总表 DOCX。

    该 DOCX 包含 3 个表格：
    - Table 0: 钻孔基本信息(孔号/坐标/深度/日期/倾角方位角)
    - Table 1: 测斜记录(起止深度/倾角/方位角)
    - Table 2: 钻孔结构(起止深度/孔径/类型)
    """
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


def _parse_geology_interval(doc: Document, source_name: str) -> list[dict]:
    """解析分层综合描述表 DOCX。

    包含 1 个表格：
    - 层号/起止深度/厚度/采取率/岩性/描述
    """
    # 提取钻孔编号：从文件名或表格标题行
    hole_id_match = re.search(r"([A-Z]+\d+)", PurePath(source_name).stem)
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


def _parse_sample_assay(doc: Document, source_name: str) -> list[dict]:
    """解析采样登记及化验结果表 DOCX。

    包含 1 个表格，表头含元素列，动态识别。
    """
    hole_id_match = re.search(r"([A-Z]+\d+)", PurePath(source_name).stem)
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
            row_data["_source_file"] = PurePath(source_name).name
            row_data["_source_row"] = i
            rows.append(row_data)

    return rows
