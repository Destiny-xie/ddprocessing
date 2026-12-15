"""
确认操作持久化仓储

确认数据存储在 .deer-flow/ddprocessing/confirmations/{confirmation_id}.json
跨 run 持久化，支持过期校验和一次性消费。
"""

import json
import pathlib
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.ddprocessing.repositories._scope import repository_path
from app.ddprocessing.repositories._file_lock import FileLock
from app.ddprocessing.schemas.common import PendingConfirmation

_CONFIRMATIONS_DIR = pathlib.Path(".deer-flow/ddprocessing/confirmations")
_DEFAULT_TTL_HOURS = 1


def _ensure_dir() -> None:
    repository_path(_CONFIRMATIONS_DIR).mkdir(parents=True, exist_ok=True)


def confirmation_lock(confirmation_id: str) -> FileLock:
    """Serialize confirmation handling across workers with bounded lock files."""
    bucket = UUID(confirmation_id).hex[:2]
    return FileLock(repository_path(_CONFIRMATIONS_DIR, "locks", f"{bucket}.lock"))


def save_confirmation(confirmation: PendingConfirmation) -> str:
    """保存确认记录到文件。返回 confirmation_id。"""
    _ensure_dir()
    if confirmation.expires_at is None:
        confirmation.expires_at = confirmation.created_at + timedelta(hours=_DEFAULT_TTL_HOURS)
    UUID(confirmation.confirmation_id)
    path = repository_path(_CONFIRMATIONS_DIR, f"{confirmation.confirmation_id}.json")
    temporary = path.with_suffix(f".{uuid4().hex}.tmp")
    try:
        temporary.write_text(json.dumps(confirmation.model_dump(mode="json"), ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    _cleanup_consumed_files()
    return confirmation.confirmation_id


_CONSUMED_RETENTION_DAYS = 7


def _cleanup_consumed_files() -> None:
    """清理已消费超过 7 天的 confirmation 文件。

    只清理已消费的——操作已完成，repair_log 有完整审计记录。
    过期但未消费的绝不删除——用户可能隔几天回来继续处理。
    """
    cutoff = datetime.now(UTC) - timedelta(days=_CONSUMED_RETENTION_DAYS)
    for f in repository_path(_CONFIRMATIONS_DIR).glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            f.unlink()
            continue
        if data.get("consumed", False):
            created_at = data.get("created_at")
            if created_at:
                try:
                    ct = datetime.fromisoformat(created_at)
                    if ct < cutoff:
                        f.unlink()
                except (ValueError, TypeError):
                    pass


def load_confirmation(confirmation_id: str) -> PendingConfirmation:
    """从文件读取确认记录。校验存在性和过期性。

    Raises:
        FileNotFoundError: confirmation_id 不存在
        ValueError: confirmation_id 已过期
    """
    UUID(confirmation_id)
    path = repository_path(_CONFIRMATIONS_DIR, f"{confirmation_id}.json")
    if not path.exists():
        raise FileNotFoundError(f"confirmation_id 不存在: {confirmation_id}")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    confirmation = PendingConfirmation(**data)
    now = datetime.now(UTC)
    if confirmation.expires_at is not None and now > confirmation.expires_at:
        raise ValueError(f"confirmation_id 已过期: {confirmation_id}")
    return confirmation


def find_pending_confirmation(action_type: str) -> PendingConfirmation | None:
    """查找指定 action_type 最近一条未消费、未过期的 confirmation。

    用于 middleware 在 Agent 未传 confirmation_id 时自动发现。
    按 created_at 降序排序，返回最新的匹配记录。

    Returns:
        PendingConfirmation 或 None（无匹配记录）
    """
    _ensure_dir()
    candidates = []
    now = datetime.now(UTC)
    for f in repository_path(_CONFIRMATIONS_DIR).glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if data.get("action_type") != action_type:
            continue
        if data.get("consumed", False):
            continue
        expires_at = data.get("expires_at")
        if expires_at is not None:
            try:
                exp = datetime.fromisoformat(expires_at)
            except (ValueError, TypeError):
                continue
            if now > exp:
                continue
        candidates.append(PendingConfirmation(**data))
    if not candidates:
        return None
    candidates.sort(key=lambda c: c.created_at, reverse=True)
    return candidates[0]


def consume_confirmation(confirmation_id: str, action_type: str) -> PendingConfirmation:
    """消费确认记录（标记 consumed=True）。

    校验存在、未过期、action_type 匹配、未被消费。
    已消费的 confirmation 不可重复使用。

    Raises:
        FileNotFoundError: confirmation_id 不存在
        ValueError: 过期 / action_type 不匹配 / 已被消费
    """
    confirmation = load_confirmation(confirmation_id)
    if confirmation.action_type != action_type:
        raise ValueError(f"action_type 不匹配，期望 {confirmation.action_type}，实际 {action_type}")
    if confirmation.consumed:
        raise ValueError(f"confirmation_id 已被消费，不可重复使用: {confirmation_id}")
    confirmation.consumed = True
    save_confirmation(confirmation)
    return confirmation
