"""
阶段1 Step1.2 — 数据画像相关结构

- DatasetProfileRequest    数据画像请求，指定数据集和可选钻孔筛选
- MissingFieldSummary      单字段缺失统计，含缺失数量和占比
- DatasetScaleSummary      数据集规模摘要，孔数/样品数/总进尺/深度跨度
- PreprocessingAction      预处理动作枚举（填充默认值/向上对齐/删行）
- PreprocessingSuggestion  针对缺失字段的预处理建议，含动作和填充值
- DatasetProfileReport     数据体检报告，汇总规模、缺失统计和处理建议
"""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


class DatasetProfileRequest(BaseModel):
    """数据画像请求，指定数据集和可选的钻孔筛选。"""

    dataset_id: str
    hole_ids: list[str] | None = None
    """筛选的钻孔编号列表，None 表示全选，空列表表示不处理任何钻孔。"""


class MissingFieldSummary(BaseModel):
    """单个字段的缺失统计。"""

    field_name: str
    """字段名称。"""

    missing_count: int
    """缺失数量。"""

    missing_ratio: float
    """缺失占比 = missing_count / total_rows。"""

    @field_validator("missing_count")
    @classmethod
    def validate_missing_count(cls, v: int) -> int:
        if v < 0:
            raise ValueError(f"missing_count 不能为负数，收到：{v}")
        return v

    @field_validator("missing_ratio")
    @classmethod
    def validate_missing_ratio(cls, v: float) -> float:
        if not (0.0 <= v <= 1.0):
            raise ValueError(f"missing_ratio 必须在 [0, 1] 范围内，收到：{v}")
        return v


class DatasetScaleSummary(BaseModel):
    """数据集规模摘要。"""

    hole_count: int
    """总钻孔数（hole_id 去重计数）。"""

    sample_count: int
    """总采样点数（行数）。"""

    total_footage_m: float
    """总进尺(m) = 所有采样段 to_depth - from_depth 之和。
    注意：不等于 sample_length 之和，因为样长可能有误。"""

    depth_span_m: float
    """深度跨度(m) = 最大 to_depth - 最小 from_depth（全数据集或筛选后）。"""

    @field_validator("hole_count", "sample_count")
    @classmethod
    def validate_non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError(f"计数不能为负数，收到：{v}")
        return v

    @field_validator("total_footage_m", "depth_span_m")
    @classmethod
    def validate_non_negative_float(cls, v: float) -> float:
        if v < 0:
            raise ValueError(f"数值不能为负数，收到：{v}")
        return v


class PreprocessingAction(StrEnum):
    """预处理建议动作枚举。"""

    fill_default = "fill_default"
    """用默认值填充缺失值（如缺失品位按 0.001g/t 填充）。"""

    align_upward = "align_upward"
    """向上对齐（如缺失岩性继承上方相邻段岩性）。"""

    drop_null = "drop_null"
    """删除该行（仅当缺失字段非关键时建议）。"""


class PreprocessingSuggestion(BaseModel):
    """针对单个字段缺失问题的预处理建议。"""

    field: str
    """目标字段名。"""

    issue: str
    """问题描述，如 "au_grade 存在 <0.10 检出限值，需规范化"。"""

    suggested_action: PreprocessingAction
    """建议执行的预处理动作。"""

    default_fill_value: float | str | None = None
    """建议的默认填充值。fill_default 时必填，其他动作时可为 None。"""

    @model_validator(mode="after")
    def validate_fill_value_for_fill_default(self) -> "PreprocessingSuggestion":
        if self.suggested_action == PreprocessingAction.fill_default and self.default_fill_value is None:
            raise ValueError("suggested_action=fill_default 时 default_fill_value 不能为 None")
        return self


class DatasetProfileReport(BaseModel):
    """数据体检报告，汇总数据规模、缺失统计和预处理建议。"""

    dataset_id: str
    """数据集标识。"""

    scale: DatasetScaleSummary
    """数据规模摘要。"""

    missing_fields: list[MissingFieldSummary] = Field(default_factory=list)
    """各字段缺失统计列表，无缺失时为空列表。"""

    suggestions: list[PreprocessingSuggestion] = Field(default_factory=list)
    """预处理建议列表，无需处理时为空列表。"""

    extra: dict[str, Any] = Field(default_factory=dict)
    """扩展信息，如品位分布极值、空间范围等，供后续阶段使用。"""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    """报告生成时间。"""
