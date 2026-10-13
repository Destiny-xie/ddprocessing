"""
build_geological_event_table — 地质事件表构建 Operator

从事件候选记录构建地质事件表。
"""

import pandas as pd

from app.ddprocessing.schemas.structured_tables import GEOLOGICAL_EVENT_FIELDS, make_row_id

_EVENT_FIELDS = [f for f in GEOLOGICAL_EVENT_FIELDS if f != "row_id"]


def build_geological_event_table(raw_rows: list[dict], dataset_id: str = "") -> pd.DataFrame:
    """从事件候选记录构建地质事件表。

    地质事件通常嵌入在地质分层的描述文本中，如构造破碎带、
    蚀变带、脉体穿插等特征。本 Operator 只负责把已识别出的
    事件记录（_record_type=event）转换为标准事件表，不负责
    从描述文本中提取事件。

    Args:
        raw_rows: 解析后的行数据，每条事件记录含:
            - hole_id: 钻孔编号
            - depth: 深度位置
            - event_type: 事件类型(构造/蚀变/脉体/接触带等)
            - name: 事件名称
            - description: 事件描述
        dataset_id: 数据集 ID，用于生成稳定 row_id

    Returns:
        地质事件表 DataFrame
    """
    records = []
    for row in raw_rows:
        # 类型校验：带 _record_type 时必须匹配 event
        record_type = row.get("_record_type")
        if record_type is not None and record_type != "event":
            continue
        if not row.get("hole_id"):
            continue
        if row.get("event_type") is None and row.get("name") is None:
            # 检查是否没有事件类型信息
            if row.get("depth") is None and row.get("description") is None:
                continue

        record = {}
        for field in _EVENT_FIELDS:
            val = row.get(field)
            if val is not None:
                try:
                    if field == "depth":
                        record[field] = float(val)
                    else:
                        record[field] = str(val).strip()
                except (ValueError, TypeError):
                    record[field] = val
            else:
                record[field] = None
        record["row_id"] = make_row_id("geological_event", record)
        records.append(record)

    df = pd.DataFrame(records, columns=GEOLOGICAL_EVENT_FIELDS)
    return df
