"""
build_survey_record_table — 测斜记录表构建 Operator

从施工汇总表的解析行数据构建测斜记录表。
"""

import pandas as pd

from app.ddprocessing.schemas.structured_tables import SURVEY_RECORD_FIELDS, make_row_id

_SURVEY_FIELDS = [f for f in SURVEY_RECORD_FIELDS if f != "row_id"]


def build_survey_record_table(raw_rows: list[dict], dataset_id: str = "") -> pd.DataFrame:
    """从施工汇总表的解析行数据构建测斜记录表。

    Args:
        raw_rows: 解析后的行数据，每条测斜记录含:
            - hole_id: 钻孔编号
            - from_depth, to_depth: 测段起止深度
            - inclination: 孔斜/倾角
            - azimuth: 方位角
        dataset_id: 数据集 ID，用于生成稳定 row_id

    Returns:
        测斜记录表 DataFrame
    """
    records = []
    for row in raw_rows:
        # 类型校验：带 _record_type 时必须匹配 survey
        record_type = row.get("_record_type")
        if record_type is not None and record_type != "survey":
            continue
        if not row.get("hole_id"):
            continue
        # 只处理包含测斜数据的行
        if row.get("from_depth") is None and row.get("to_depth") is None:
            continue
        if row.get("from_depth") == "" and row.get("to_depth") == "":
            continue

        record = {}
        for field in _SURVEY_FIELDS:
            val = row.get(field)
            if val is not None:
                try:
                    if field in ("from_depth", "to_depth", "inclination", "azimuth"):
                        record[field] = float(val)
                    else:
                        record[field] = str(val).strip()
                except (ValueError, TypeError):
                    record[field] = val
            else:
                record[field] = None
        record["row_id"] = make_row_id("survey_record", record)
        records.append(record)

    df = pd.DataFrame(records, columns=SURVEY_RECORD_FIELDS)
    return df
