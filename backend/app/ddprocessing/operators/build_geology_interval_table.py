"""
build_geology_interval_table — 地质分层表构建 Operator

从分层描述表的解析行数据构建地质分层表。
"""

import pandas as pd

from app.ddprocessing.schemas.structured_tables import GEOLOGY_INTERVAL_FIELDS, make_row_id

_INTERVAL_FIELDS = [f for f in GEOLOGY_INTERVAL_FIELDS if f != "row_id"]


def build_geology_interval_table(raw_rows: list[dict], dataset_id: str = "") -> pd.DataFrame:
    """从分层描述表解析行数据构建地质分层表。

    Args:
        raw_rows: 解析后的行数据，每条分层记录含:
            - hole_id: 钻孔编号
            - layer_no: 层号
            - from_depth, to_depth: 起止深度
            - thickness: 厚度
            - recovery: 采取率(%)
            - rock_name: 岩矿石名称
            - description: 岩性描述
        dataset_id: 数据集 ID，用于生成稳定 row_id

    Returns:
        地质分层表 DataFrame
    """
    records = []
    for row in raw_rows:
        # 类型校验：带 _record_type 时必须匹配 interval
        record_type = row.get("_record_type")
        if record_type is not None and record_type != "interval":
            continue
        if not row.get("hole_id"):
            continue
        if row.get("layer_no") is None and row.get("from_depth") is None:
            continue

        record = {}
        for field in _INTERVAL_FIELDS:
            val = row.get(field)
            if val is not None:
                try:
                    if field in ("from_depth", "to_depth", "thickness", "recovery", "layer_no"):
                        record[field] = float(val)
                    else:
                        record[field] = str(val).strip()
                except (ValueError, TypeError):
                    record[field] = val
            else:
                record[field] = None
        record["row_id"] = make_row_id("geology_interval", record)
        records.append(record)

    df = pd.DataFrame(records, columns=GEOLOGY_INTERVAL_FIELDS)
    return df
