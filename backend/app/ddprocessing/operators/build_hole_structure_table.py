"""
build_hole_structure_table — 钻孔结构表构建 Operator

从施工汇总表的解析行数据构建钻孔结构表。
"""

import pandas as pd

from app.ddprocessing.schemas.structured_tables import HOLE_STRUCTURE_FIELDS, make_row_id

_STRUCTURE_FIELDS = [f for f in HOLE_STRUCTURE_FIELDS if f != "row_id"]


def build_hole_structure_table(raw_rows: list[dict], dataset_id: str = "") -> pd.DataFrame:
    """从施工汇总表的解析行数据构建钻孔结构表。

    Args:
        raw_rows: 解析后的行数据，每条结构记录含:
            - hole_id: 钻孔编号
            - from_depth, to_depth: 起止深度
            - diameter: 孔径(mm)
            - type: 结构类型(openHole 等)
            - remark: 备注
        dataset_id: 数据集 ID，用于生成稳定 row_id

    Returns:
        钻孔结构表 DataFrame
    """
    records = []
    for row in raw_rows:
        # 类型校验：带 _record_type 时必须匹配 structure
        record_type = row.get("_record_type")
        if record_type is not None and record_type != "structure":
            continue
        if not row.get("hole_id"):
            continue
        if row.get("from_depth") is None and row.get("to_depth") is None:
            continue
        if row.get("from_depth") == "" and row.get("to_depth") == "":
            continue
        # 排除测斜数据行（测斜也有 from_depth/to_depth，但不含 diameter）
        if row.get("diameter") is None and row.get("type") is None:
            continue

        record = {}
        for field in _STRUCTURE_FIELDS:
            val = row.get(field)
            if val is not None:
                try:
                    if field in ("from_depth", "to_depth", "diameter"):
                        record[field] = float(val)
                    else:
                        record[field] = str(val).strip()
                except (ValueError, TypeError):
                    record[field] = val
            else:
                record[field] = None
        record["row_id"] = make_row_id("hole_structure", record)
        records.append(record)

    df = pd.DataFrame(records, columns=HOLE_STRUCTURE_FIELDS)
    return df
