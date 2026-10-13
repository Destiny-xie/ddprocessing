"""
DDProcessing 底层算子集合。

Operator 层应尽量保持纯函数风格，只负责具体计算，不直接处理 Agent 对话、用户确认或持久化。
"""

from app.ddprocessing.operators.build_geological_event_table import build_geological_event_table
from app.ddprocessing.operators.build_geology_interval_table import build_geology_interval_table
from app.ddprocessing.operators.build_hole_record_table import build_hole_record_table
from app.ddprocessing.operators.build_hole_structure_table import build_hole_structure_table
from app.ddprocessing.operators.build_sample_assay_table import build_sample_assay_table
from app.ddprocessing.operators.build_survey_record_table import build_survey_record_table
from app.ddprocessing.operators.split_dataframe import split_dataframe
from app.ddprocessing.operators.summarize_qc_results import summarize_qc_results
from app.ddprocessing.operators.summarize_structured_tables import summarize_structured_tables

__all__ = [
    "build_hole_record_table",
    "build_survey_record_table",
    "build_geology_interval_table",
    "build_sample_assay_table",
    "build_hole_structure_table",
    "build_geological_event_table",
    "summarize_qc_results",
    "summarize_structured_tables",
    "split_dataframe",
]
