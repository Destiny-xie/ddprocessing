"""
build_sample_assay_table — 采样化验表构建 Operator

从采样登记表的解析行数据构建采样化验表，支持动态元素列识别。
"""

import pandas as pd

from app.ddprocessing.schemas.structured_tables import SAMPLE_ASSAY_BASE_FIELDS, make_row_id

_SAMPLE_FIELDS = [f for f in SAMPLE_ASSAY_BASE_FIELDS if f != "row_id"]

# 常见元素列名，用于动态识别
_ELEMENT_ALIASES = {
    "au": "Au",
    "ag": "Ag",
    "cu": "Cu",
    "pb": "Pb",
    "zn": "Zn",
    "w": "W",
    "sn": "Sn",
    "mo": "Mo",
    "as": "As",
    "sb": "Sb",
    "hg": "Hg",
    "bi": "Bi",
    "caf2": "CaF2",
}


def _normalize_element_name(name: str) -> str | None:
    """标准化元素列名。

    规则：
    1. NFKC 归一化（₂→2、³→3 等 Unicode 兼容字符）
    2. 去除 elem_ 前缀、单位、空格、括号
    3. 对别名表做完全相等匹配（不使用子串包含）
    """
    import unicodedata

    cleaned = unicodedata.normalize("NFKC", name).strip()
    # 去除 elem_ 前缀
    if cleaned.startswith("elem_"):
        cleaned = cleaned[len("elem_") :]
    # 去除单位 (g/t) / (%) / g/t / % 等
    cleaned = cleaned.replace("(g/t)", "").replace("(%)", "").replace("g/t", "").replace("%", "")
    cleaned = cleaned.replace(" ", "").replace("（", "").replace("）", "")
    # 精确别名匹配
    return _ELEMENT_ALIASES.get(cleaned.lower())


def build_sample_assay_table(raw_rows: list[dict], dataset_id: str = "") -> pd.DataFrame:
    """从采样登记表解析行数据构建采样化验表。

    自动识别行数据中的元素列，支持动态扩展。
    """
    records = []
    element_cols = set()

    for row in raw_rows:
        # 类型校验：带 _record_type 时必须匹配 sample
        record_type = row.get("_record_type")
        if record_type is not None and record_type != "sample":
            continue
        if not row.get("hole_id"):
            continue
        if row.get("sample_no") is None and row.get("from_depth") is None:
            continue

        record = {}
        for field in _SAMPLE_FIELDS:
            val = row.get(field)
            if val is not None:
                try:
                    if field in ("from_depth", "to_depth", "sample_length", "core_length", "recovery"):
                        record[field] = float(val)
                    else:
                        record[field] = str(val).strip()
                except (ValueError, TypeError):
                    record[field] = val
            else:
                record[field] = None

        # 识别元素列
        for key, val in row.items():
            # 跳过内部字段（_source、_record_type、_source_file、_source_row 等）
            if key.startswith("_"):
                continue
            if key in _SAMPLE_FIELDS:
                continue
            norm = _normalize_element_name(key)
            if norm:
                element_cols.add(norm)
                try:
                    record[norm] = float(val) if val not in (None, "", "0") else 0.0
                except (ValueError, TypeError):
                    record[norm] = val

        record["row_id"] = make_row_id("sample_assay", record)
        records.append(record)

    columns = _SAMPLE_FIELDS + ["row_id"] + sorted(element_cols)
    df = pd.DataFrame(records, columns=columns)
    return df
