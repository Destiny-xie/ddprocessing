"""
阶段1 Step1.1 — 跨模块复用的基础结构

- DatasetRef           数据集标识与版本引用，version 在修复后递增
- DepthRange           统一深度区间，校验 from_depth < to_depth
- OperationStatus      通用操作状态枚举（pending/running/success/failed/cancelled）
- OperationResult      通用操作返回结果，message 供 Agent 直接展示
- ConfirmationStatus   确认状态枚举（pending/approved/rejected）
- ConfirmationRequest  确认请求对象，confirmation_id 是写操作的门禁 key
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


class DatasetRef(BaseModel):
    """数据集标识与版本引用。

    v2.0 扩展：新增 source / parent_dataset_id / row_count / column_count / created_at，
    使数据集注册后可追溯来源和血缘。
    """

    dataset_id: str
    name: str
    version: int = 1
    source: str = "unknown"  # fixture / upload / cleaned / patched / quarantined / lexicon_mapped
    parent_dataset_id: str | None = None
    row_count: int = 0
    column_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class DatasetVersionRef(BaseModel):
    """数据集版本引用 — 每次 save_dataset_snapshot 返回一个此对象。"""

    dataset_id: str
    version: int
    path: str  # CSV 文件路径
    reason: str  # 变更原因
    parent_version: int | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RowSelection(BaseModel):
    """行选择 — 用户勾选隔离行时使用。"""

    dataset_id: str
    row_ids: list[str]
    reason: str | None = None


class PendingConfirmation(BaseModel):
    """待确认操作 — 写入 confirmation_repository 文件，跨 run 持久化。

    与 ConfirmationRequest（内存对象）不同，此对象包含 expires_at 和 consumed 标记，
    用于文件持久化和防重放。
    """

    confirmation_id: str
    action_type: str  # apply_quality_fix / quarantine_rows / build_delivery 等
    preview_payload: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime | None = None  # None 表示用默认 1 小时 TTL
    consumed: bool = False

    @field_validator("confirmation_id")
    @classmethod
    def validate_uuid(cls, v: str) -> str:
        try:
            uuid.UUID(v)
        except ValueError:
            raise ValueError(f"confirmation_id 必须是合法的 UUID 格式，收到：{v}")
        return v


class DepthRange(BaseModel):
    """统一深度区间表示，validator 确保 from_depth < to_depth。"""

    from_depth: float
    to_depth: float

    @model_validator(mode="after")
    def validate_depth_order(self) -> "DepthRange":
        if self.from_depth >= self.to_depth:
            raise ValueError(f"from_depth ({self.from_depth}) 必须小于 to_depth ({self.to_depth})")
        return self


class OperationStatus(StrEnum):
    """通用操作状态枚举。"""

    pending = "pending"
    running = "running"
    success = "success"
    failed = "failed"
    cancelled = "cancelled"


class OperationResult(BaseModel):
    """通用操作返回结果，message 用于 Agent 展示。"""

    status: OperationStatus
    message: str
    detail: dict[str, Any] | None = None


class ConfirmationStatus(StrEnum):
    """确认状态枚举，默认 pending。"""

    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class ConfirmationRequest(BaseModel):
    """
    确认请求对象。
    confirmation_id 是 apply_* 操作的门禁 key，由 preview_* 工具生成（UUID），
    存入 session state，没有此 ID 不允许执行任何写操作。
    """

    confirmation_id: str
    preview_summary: str
    params: dict[str, Any]
    status: ConfirmationStatus = ConfirmationStatus.pending
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("confirmation_id")
    @classmethod
    def validate_uuid(cls, v: str) -> str:
        try:
            uuid.UUID(v)
        except ValueError:
            raise ValueError(f"confirmation_id 必须是合法的 UUID 格式，收到：{v}")
        return v

    @classmethod
    def new(cls, preview_summary: str, params: dict[str, Any]) -> "ConfirmationRequest":
        """工厂方法：生成新的确认请求，自动填充 UUID。"""
        return cls(
            confirmation_id=str(uuid.uuid4()),
            preview_summary=preview_summary,
            params=params,
        )
