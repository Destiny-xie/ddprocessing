"""
build_hole_record_table — 钻孔信息表构建 Operator

从施工汇总表的解析行数据构建钻孔信息表。
Input: 解析后的行数据（包含钻孔基本信息字段）
Output: 钻孔信息表 DataFrame
"""

import pandas as pd

from app.ddprocessing.schemas.structured_tables import HOLE_RECORD_FIELDS, make_row_id

_HOLE_FIELDS = [f for f in HOLE_RECORD_FIELDS if f != "row_id"]


def build_hole_record_table(raw_rows: list[dict], dataset_id: str = "") -> pd.DataFrame:
    """从施工汇总表的解析行数据构建钻孔信息表。

    Args:
        raw_rows: DOCX 解析后的行数据，每个 dict 含如下键:
            - hole_id: 钻孔编号
            - x, y, z: 坐标
            - total_depth: 终孔深度
            - exploration_line: 勘探线号
            - open_date, close_date: 开孔/终孔日期
            - dip, azimuth: 倾角、方位角
        dataset_id: 数据集 ID，用于生成稳定 row_id

    Returns:
        钻孔信息表 DataFrame，字段与 HOLE_RECORD_FIELDS 一致
    """
    records = []
    for row in raw_rows:
        # 类型校验：带 _record_type 时必须匹配 hole_info
        record_type = row.get("_record_type")
        if record_type is not None and record_type != "hole_info":
            continue
        if not row.get("hole_id"):
            continue
        record = {}
        for field in _HOLE_FIELDS:
            val = row.get(field)
            if val is not None:
                try:
                    if field in ("x", "y", "z", "total_depth", "dip", "azimuth"):
                        record[field] = float(val)
                    else:
                        record[field] = str(val).strip()
                except (ValueError, TypeError):
                    record[field] = val
            else:
                record[field] = None
        record["row_id"] = make_row_id("hole_record", record)
        records.append(record)

    df = pd.DataFrame(records, columns=HOLE_RECORD_FIELDS)
    return df
