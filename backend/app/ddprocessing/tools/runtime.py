"""Host-supplied context for portable drillhole tool invocations."""

from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from pathlib import Path

from app.ddprocessing.repositories._scope import storage_scope


@dataclass(frozen=True, kw_only=True)
class ToolContext:
    """Trusted invocation metadata supplied outside the model-facing request."""

    storage_dir: Path
    conversation_id: str
    uploads_dir: Path | None = None
    active_dataset_id: str | None = None
    approved_confirmation_id: str | None = None

    def __post_init__(self) -> None:
        if not self.conversation_id.strip():
            raise ValueError("需要有效的会话 ID。")

    def storage(self) -> AbstractContextManager[None]:
        return storage_scope(self.storage_dir)

    def resolve_dataset_id(self, dataset_id: str | None) -> str | None:
        return self.active_dataset_id if dataset_id is None else dataset_id

    def require_confirmation(self, confirmation_id: str) -> None:
        if not confirmation_id or self.approved_confirmation_id != confirmation_id:
            raise ValueError("请在用户界面确认此预览后再提交。")


@dataclass(frozen=True)
class ToolResult:
    payload: dict
    state_updates: dict = field(default_factory=dict)
