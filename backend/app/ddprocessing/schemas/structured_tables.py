"""
六类标准数据表统一 Schema 契约。

本模块是所有建表 Operator 和 Tool 共同引用的唯一事实源（单一权威），
六个建表 Operator 不得各自维护私有 _FIELDS 常量。

设计原则：
- hole_record / survey_record / geology_interval / hole_structure / geological_event
  使用固定列（表结构稳定）。
- sample_assay 使用「固定基础字段 + 动态元素字段」：元素列由数据决定，
  基础字段固定。
"""

# 固定基础字段
HOLE_RECORD_FIELDS = [
    "row_id",
    "hole_id",
    "x",
    "y",
    "z",
    "total_depth",
    "exploration_line",
    "open_date",
    "close_date",
    "dip",
    "azimuth",
]

SURVEY_RECORD_FIELDS = [
    "row_id",
    "hole_id",
    "from_depth",
    "to_depth",
    "inclination",
    "azimuth",
]

GEOLOGY_INTERVAL_FIELDS = [
    "row_id",
    "hole_id",
    "layer_no",
    "from_depth",
    "to_depth",
    "thickness",
    "recovery",
    "rock_name",
    "description",
]

SAMPLE_ASSAY_BASE_FIELDS = [
    "row_id",
    "hole_id",
    "sample_no",
    "from_depth",
    "to_depth",
    "sample_length",
    "core_length",
    "recovery",
    "rock_name",
]

HOLE_STRUCTURE_FIELDS = [
    "row_id",
    "hole_id",
    "from_depth",
    "to_depth",
    "diameter",
    "type",
    "remark",
]

GEOLOGICAL_EVENT_FIELDS = [
    "row_id",
    "hole_id",
    "depth",
    "event_type",
    "name",
    "description",
]

# 固定列表：用于空表时仍写出标准列头
FIXED_SCHEMAS = {
    "hole_record": HOLE_RECORD_FIELDS,
    "survey_record": SURVEY_RECORD_FIELDS,
    "geology_interval": GEOLOGY_INTERVAL_FIELDS,
    "hole_structure": HOLE_STRUCTURE_FIELDS,
    "geological_event": GEOLOGICAL_EVENT_FIELDS,
}

# 采样表的固定基础列（不含 row_id，由 Tool 构建时统一添加）
SAMPLE_ASSAY_BASE_SCHEMA = {
    "sample_assay": SAMPLE_ASSAY_BASE_FIELDS,
}

# 各表业务键定义（row_id 生成依据）
BUSINESS_KEYS = {
    "hole_record": ["hole_id"],
    "survey_record": ["hole_id", "from_depth", "to_depth"],
    "geology_interval": ["hole_id", "layer_no"],
    "sample_assay": ["hole_id", "sample_no"],
    "hole_structure": ["hole_id", "from_depth", "to_depth"],
    "geological_event": ["hole_id", "depth", "event_type", "name"],
}


# 数值型业务键字段：深度、厚度等，需要数值规范化
_NUMERIC_KEY_FIELDS = {
    "from_depth",
    "to_depth",
    "depth",
    "layer_no",
    "total_depth",
    "diameter",
    "sample_length",
    "core_length",
}


def normalize_business_key(value: object, field: str | None = None) -> str:
    """规范化业务键值。

    按字段类型决定规范方式：
    - 数值型字段（深度/厚度/层号等）：统一浮点格式，1、1.0、1.000 → "1"
    - 字符串型字段（钻孔号/样号等）：保留原样和前导零，"001" != "1"
    """
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:g}"
    s = str(value).strip()
    if field is None:
        # 无字段上下文时按字符串处理
        return s
    if field in _NUMERIC_KEY_FIELDS:
        try:
            return f"{float(s):g}"
        except ValueError:
            return s
    return s


def make_row_id(table_name: str, record: dict) -> str:
    """为一条记录生成稳定 row_id。

    稳定性：基于规范化业务键生成，不含随机 dataset_id。
    重复导入同一原始资料时，只要业务键值一致，row_id 就一致。
    格式: {table_name}:{规范业务键}，例如:
        hole_record:ZK3002
        geology_interval:ZK3002:3
        sample_assay:ZK3002:H01
    """
    key_fields = BUSINESS_KEYS.get(table_name, [])
    parts = []
    for f in key_fields:
        parts.append(normalize_business_key(record.get(f), f))
    key_str = ":".join(parts) if parts else str(record.get("_source_row", ""))
    return f"{table_name}:{key_str}"


def check_business_key_uniqueness(table_name: str, df) -> list[str]:
    """检查业务键唯一性，返回冲突诊断列表。

    冲突不能静默用行序号消歧（更换文件顺序后 ID 会变化）。
    """
    key_fields = BUSINESS_KEYS.get(table_name, [])
    if not key_fields or df is None or len(df) == 0:
        return []
    seen: dict[str, list[int]] = {}
    for idx, row in df.iterrows():
        key = ":".join(normalize_business_key(row.get(f), f) for f in key_fields)
        seen.setdefault(key, []).append(idx)
    conflicts = []
    for key, idxs in seen.items():
        if len(idxs) > 1:
            conflicts.append(f"{table_name}: 业务键 {key!r} 冲突，涉及行 {idxs}")
    return conflicts
