"""DDProcessing Agent 注册函数。

可重复执行的幂等注册：只在目标文件不存在时写入默认模板，
不会覆盖用户后续修改。
"""

from __future__ import annotations

import shutil
from pathlib import Path

from deerflow.config.paths import get_paths

from .constants import AGENT_NAME

_PROFILE_DIR = Path(__file__).resolve().parent / "profile_assets"


def ensure_ddprocessing_agent_registered() -> Path:
    """将 profile_assets 中的模板落地到 DeerFlow runtime agent 目录。

    幂等操作：
    - 目录不存在则创建
    - config.yaml 不存在则写入模板
    - SOUL.md 不存在则写入模板
    - 已存在的文件不会被覆盖

    Returns:
        agent 目录路径
    """
    target_dir = get_paths().agent_dir(AGENT_NAME)
    target_dir.mkdir(parents=True, exist_ok=True)

    _copy_if_missing(_PROFILE_DIR / "config.yaml", target_dir / "config.yaml")
    _copy_if_missing(_PROFILE_DIR / "SOUL.md", target_dir / "SOUL.md")

    return target_dir


def _copy_if_missing(src: Path, dst: Path) -> None:
    """仅在目标文件不存在时拷贝。"""
    if not dst.exists():
        shutil.copy2(src, dst)
