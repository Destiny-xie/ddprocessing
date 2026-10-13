"""
summarize_structured_tables — 多表汇总统计 Operator

跨 6 类标准表计算汇总统计指标。
"""

import pandas as pd


def summarize_structured_tables(tables: dict[str, pd.DataFrame]) -> dict:
    """跨 6 类标准表计算汇总统计指标。

    Args:
        tables: {table_name: DataFrame} 的映射，包含:
            - hole_record: 钻孔信息表
            - survey_record: 测斜记录表
            - geology_interval: 地质分层表
            - sample_assay: 采样化验表
            - hole_structure: 钻孔结构表
            - geological_event: 地质事件表

    Returns:
        汇总统计 dict，含总钻孔数、总进尺、总分层数等
    """
    hole_df = tables.get("hole_record", pd.DataFrame())
    survey_df = tables.get("survey_record", pd.DataFrame())
    interval_df = tables.get("geology_interval", pd.DataFrame())
    sample_df = tables.get("sample_assay", pd.DataFrame())
    structure_df = tables.get("hole_structure", pd.DataFrame())
    event_df = tables.get("geological_event", pd.DataFrame())

    # 总钻孔数
    if "hole_id" in hole_df.columns and not hole_df.empty:
        total_holes = hole_df["hole_id"].nunique()
    elif "hole_id" in survey_df.columns and not survey_df.empty:
        total_holes = survey_df["hole_id"].nunique()
    else:
        total_holes = 0

    # 总进尺
    total_footage = 0
    if "total_depth" in hole_df.columns and not hole_df.empty:
        total_footage = float(hole_df["total_depth"].sum())

    # 地质分层数
    total_layers = len(interval_df) if not interval_df.empty else 0

    # 化验样品数
    total_samples = len(sample_df) if not sample_df.empty else 0

    # 测斜记录数
    total_surveys = len(survey_df) if not survey_df.empty else 0

    # 钻孔结构段数
    total_structures = len(structure_df) if not structure_df.empty else 0

    # 地质事件数
    total_events = len(event_df) if not event_df.empty else 0

    return {
        "total_holes": total_holes,
        "total_footage_m": total_footage,
        "total_layers": total_layers,
        "total_samples": total_samples,
        "total_survey_records": total_surveys,
        "total_structure_segments": total_structures,
        "total_geological_events": total_events,
    }
