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


class TerminologyNormalizedRow(BaseModel):
    row_id: str
    original_rock_name: str | None = None
    original_description: str | None = None
    normalized_rock_name: str | None = None
    normalized_description: str | None = None
    changes: list[TerminologyChangeRecord] = Field(default_factory=list)
    # ── 预留接口（后续定名要素解析 / 建议定名）──
    # 本期不实现，始终为 None；仅供后续接入 ML/LLM 或规则解析时填充，
    # 避免契约漂移。正式实现需经 feature-decomposition 另立功能。
    suggested_name: str | None = None
    parsed_elements: dict | None = None


class TerminologyReview(BaseModel):
    review_id: str
    dataset_id: str
    source_version: int | None = None
    source_fingerprint: str
    lexicon_fingerprint: str
    normalized_fingerprint: str
    domains: list[str]
    fields: list[Literal["rock_name", "description"]]
    status: Literal["ready", "applied"] = "ready"
    summary: dict = Field(default_factory=dict)
    rows: list[TerminologyNormalizedRow]
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    applied_version: int | None = None
