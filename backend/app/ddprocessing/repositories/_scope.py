"""Resolve repository paths for one tool invocation."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

_storage_dir: ContextVar[Path | None] = ContextVar("ddprocessing_storage_dir", default=None)


@contextmanager
def storage_scope(directory: Path) -> Iterator[None]:
    token = _storage_dir.set(directory.resolve())
    try:
        yield
    finally:
        _storage_dir.reset(token)


def repository_path(default: Path, *parts: str, category: str | None = None) -> Path:
    root = _storage_dir.get()
    if root is None:
        return default.joinpath(*parts)
    path = root.joinpath(category or default.name, *parts).resolve()
    if not path.is_relative_to(root):
        raise ValueError("仓储路径超出当前工作区。")
    return path
