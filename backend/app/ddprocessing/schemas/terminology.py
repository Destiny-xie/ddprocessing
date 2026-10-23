"""Contracts for terminology-normalization preview and apply flows."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field


class TerminologyChangeRecord(BaseModel):
    domain: str
    field: Literal["rock_name", "description"]
    source_term: str
    target_term: str
    start: int = Field(ge=0)
    end: int = Field(gt=0)


class TerminologyFieldChange(BaseModel):
    """一次审查对单个字段的修改明细（apply 就地写入标准字段）。

    用于独立审计，不依赖 normalized_* 列。
    """

    field: Literal["rock_name", "description"]
    before: str | None = None
    after: str | None = None
    changes: list[TerminologyChangeRecord] = Field(default_factory=list)


class TerminologyNormalizedRow(BaseModel):
    row_id: str
    # ── preview 阶段候选结果（不落库，仅供展示与确认）──
    original_rock_name: str | None = None
    original_description: str | None = None
    suggested_rock_name: str | None = None
    suggested_description: str | None = None
    # ── 修改明细（审计用）──
    changes: list[TerminologyChangeRecord] = Field(default_factory=list)
    field_changes: list[TerminologyFieldChange] = Field(default_factory=list)
    # ── 预留接口（后续定名要素解析 / 建议定名）──
    # 本期不实现，始终为 None；仅供后续接入 ML/LLM 或规则解析时填充，
    # 避免契约漂移。正式实现需经 feature-decomposition 另立功能。
    suggested_name: str | None = None
    parsed_elements: dict | None = None


class TerminologyReview(BaseModel):
    """术语规范化审查记录，绑定表级 revision。

    从"根数据集版本"迁移到"表级 revision"：
    - source_*：preview 读取的表 revision 与内容 hash；
    - applied_*：apply 生成的新表 revision 与内容 hash。
    """

    review_id: str
    dataset_id: str
    # ── 源表与源 revision ──
    source_table: Literal["geology_interval"]
    source_revision: int
    source_artifact_hash: str
    # ── 审查指纹 ──
    source_fingerprint: str
    lexicon_fingerprint: str
    normalized_fingerprint: str
    write_fingerprint: str = ""  # 归一化结果指纹（基于 field_changes before/after，绑定 confirmation）
    # ── 审查范围 ──
    domains: list[str]
    fields: list[Literal["rock_name", "description"]]
    status: Literal["ready", "applied"] = "ready"
    summary: dict = Field(default_factory=dict)
    rows: list[TerminologyNormalizedRow]
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    # ── 应用结果（绑定新 revision）──
    applied_table: Literal["geology_interval"] | None = None
    applied_revision: int | None = None
    applied_artifact_hash: str | None = None
