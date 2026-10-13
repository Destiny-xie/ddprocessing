"""
阶段1 Step1.4 — 矿化识别相关结构

- RuleMode              识别规则模式枚举（conservative/liberal/custom）
- ConfidenceLevel       置信等级枚举（high/medium/low/review_required）
- IntervalType          矿化段类型枚举，严禁包含确定性矿体词汇
- HitEvidence           单条命中依据，记录触发字段、实际值和阈值
- MineralizationRule    矿化识别规则定义，含品位阈值、夹石厚度、岩性/蚀变关键词
- MineralizedInterval   一条识别出的矿化段，含深度、品位、证据和置信等级
- RuleComparisonResult  两种规则的识别结果对比，含共有段、独有段和差异摘要
- MineralizationSummary 矿化识别报告中的统计摘要
- MineralizationReport  矿化识别完整报告
"""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

# ── 枚举 ──────────────────────────────────────────────────────────────────────


class RuleMode(StrEnum):
    """识别规则模式。"""

    conservative = "conservative"
    """保守规则：高品位优先，严控连续性，夹石容忍度低，适用于工业品位评估。"""

    liberal = "liberal"
    """宽松规则：强调厚度连续性，允许更多夹石穿越，适用于异常筛查。"""

    custom = "custom"
    """用户自定义规则，从外部 YAML/JSON 配置加载。"""


class ConfidenceLevel(StrEnum):
    """矿化段置信等级。"""

    high = "high"
    """多证据一致：品位 + 岩性 + 蚀变 + 描述关键词均命中。"""

    medium = "medium"
    """部分证据命中：品位异常但岩性/蚀变不典型，或仅品位显著超标。"""

    low = "low"
    """单一证据：仅品位略超阈值，无其他支撑证据。"""

    review_required = "review_required"
    """需人工复核：数据质量存疑（如该段存在未确认的 overlap/gap）或证据矛盾。"""


class IntervalType(StrEnum):
    """矿化段类型。严禁包含 confirmed_orebody、ore_reserve 等确定性词汇。"""

    suspected_mineralization = "suspected_mineralization"
    """疑似矿化段：品位显著超阈值，多证据支撑。"""

    suspected_anomaly = "suspected_anomaly"
    """疑似异常段：品位略超阈值，证据不足，需进一步查证。"""

    key_review = "key_review"
    """重点复核段：数据质量未确认或证据矛盾，暂不能定性，需人工复核。"""


# ── 证据 ──────────────────────────────────────────────────────────────────────


class HitEvidence(BaseModel):
    """单条命中依据，描述某个字段如何触发了矿化识别规则。"""

    field: str
    """触发字段名，如 au_grade_numeric / lithology / lithology_description。"""

    value: Any
    """该字段的实际值，如 0.85 或 "金矿化碎裂岩"。"""

    threshold: Any | None = None
    """触发阈值，如 0.5（品位阈值）。关键词匹配类证据时可为 None。"""

    description: str = ""
    """人类可读的证据说明，如 "Au 品位 0.85 >= 阈值 0.5"。"""


# ── 规则 ──────────────────────────────────────────────────────────────────────


class MineralizationRule(BaseModel):
    """矿化识别规则定义。"""

    rule_id: str
    """规则唯一标识，如 conservative / liberal / gold_high_grade。"""

    mode: RuleMode
    """规则模式。"""

    au_threshold: float
    """Au 品位阈值(g/t)，au_grade_numeric >= 此值视为候选矿化段。"""

    waste_thickness_m: float = 2.0
    """夹石剔除厚度(m)，两候选段之间非矿化段厚度 <= 此值时合并为一段。"""

    required_lithology_keywords: list[str] = Field(default_factory=list)
    """有利岩性关键词列表，如 ["金矿化碎裂岩", "碎裂蚀变泥岩"]。"""

    required_alteration_keywords: list[str] = Field(default_factory=list)
    """有利蚀变关键词列表，如 ["黄铁矿化", "硅化", "石英脉"]。"""

    description: str = ""
    """规则说明文本，供 Agent 向用户解释规则含义。"""

    @field_validator("au_threshold")
    @classmethod
    def validate_au_threshold_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError(f"au_threshold 必须大于 0，收到：{v}")
        return v

    @field_validator("waste_thickness_m")
    @classmethod
    def validate_waste_thickness_non_negative(cls, v: float) -> float:
        if v < 0:
            raise ValueError(f"waste_thickness_m 不能为负数，收到：{v}")
        return v


# ── 矿化段 ────────────────────────────────────────────────────────────────────


class MineralizedInterval(BaseModel):
    """一条识别出的矿化段或异常段。"""

    hole_id: str
    """钻孔编号。"""

    from_depth: float
    """矿化段起始深度(m)。"""

    to_depth: float
    """矿化段终止深度(m)。"""

    thickness_m: float
    """矿化段厚度(m) = to_depth - from_depth。"""

    max_au: float
    """该段内最高 Au 品位(g/t)。"""

    avg_au: float
    """该段内平均 Au 品位(g/t)，基于 au_grade_numeric 计算。"""

    confidence: ConfidenceLevel
    """置信等级。"""

    hit_evidence: list[HitEvidence] = Field(default_factory=list)
    """命中依据列表，每条记录一个触发字段及其值。"""

    interval_type: IntervalType
    """矿化段类型，只能是 suspected_mineralization / suspected_anomaly / key_review。"""

    needs_review: bool = False
    """是否需要人工复核。"""

    review_reason: str | None = None
    """复核原因，needs_review=True 时必填。"""

    @model_validator(mode="after")
    def validate_depth_order(self) -> "MineralizedInterval":
        if self.from_depth >= self.to_depth:
            raise ValueError(f"from_depth ({self.from_depth}) 必须小于 to_depth ({self.to_depth})")
        return self

    @model_validator(mode="after")
    def validate_thickness_consistency(self) -> "MineralizedInterval":
        """thickness_m 应与 to_depth - from_depth 一致。"""
        expected = self.to_depth - self.from_depth
        if abs(self.thickness_m - expected) > 0.001:
            raise ValueError(f"thickness_m ({self.thickness_m}) 与 to_depth - from_depth ({expected}) 不一致")
        return self

    @model_validator(mode="after")
    def validate_review_reason_required(self) -> "MineralizedInterval":
        """needs_review=True 时 review_reason 必填。"""
        if self.needs_review and (self.review_reason is None or self.review_reason.strip() == ""):
            raise ValueError("needs_review=True 时 review_reason 不能为空")
        return self


# ── 规则对比 ──────────────────────────────────────────────────────────────────


class RuleComparisonResult(BaseModel):
    """两种规则的识别结果对比。"""

    rule_a_id: str
    """规则 A 的标识。"""

    rule_b_id: str
    """规则 B 的标识。"""

    only_in_a: list[MineralizedInterval] = Field(default_factory=list)
    """仅规则 A 识别到的矿化段。"""

    only_in_b: list[MineralizedInterval] = Field(default_factory=list)
    """仅规则 B 识别到的矿化段。"""

    common_intervals: list[MineralizedInterval] = Field(default_factory=list)
    """两种规则共同识别到的矿化段。"""

    diff_summary: str
    """差异人类可读摘要，如"保守规则识别 14 段，宽松规则识别 22 段，宽松规则多识别了 8 段包含低品位夹石的矿段"。"""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


# ── 报告 ──────────────────────────────────────────────────────────────────────


class MineralizationSummary(BaseModel):
    """矿化识别报告中的统计摘要。"""

    total_intervals: int = 0
    """识别出的矿化段总数。"""

    high_confidence_count: int = 0
    medium_confidence_count: int = 0
    low_confidence_count: int = 0
    review_required_count: int = 0

    total_thickness_m: float = 0.0
    """全部矿化段累计厚度(m)。"""

    avg_thickness_m: float = 0.0
    """平均矿化段厚度(m)。"""

    avg_au: float = 0.0
    """全部矿化段平均品位(g/t)。"""

    @model_validator(mode="after")
    def validate_confidence_counts_match_total(self) -> "MineralizationSummary":
        conf_total = self.high_confidence_count + self.medium_confidence_count + self.low_confidence_count + self.review_required_count
        if conf_total != self.total_intervals:
            raise ValueError(f"置信分级计数之和 ({conf_total}) 与 total_intervals ({self.total_intervals}) 不一致")
        return self


class MineralizationReport(BaseModel):
    """矿化识别完整报告。"""

    dataset_id: str
    """数据集标识。"""

    rule_id: str
    """使用的规则标识。"""

    intervals: list[MineralizedInterval] = Field(default_factory=list)
    """识别出的矿化段列表。"""

    summary: MineralizationSummary
    """统计摘要。"""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    """报告生成时间。"""
