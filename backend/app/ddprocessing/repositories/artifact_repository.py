"""
阶段3 Step3.3 — 成果文件访问仓储

负责图表（ECharts option JSON）、CSV 文件和 ZIP 成果包的保存、读取与清理。
第一版以本地文件系统为存储后端。
"""

import json
import pathlib
import uuid
import zipfile
from datetime import UTC, datetime

import pandas as pd

from deerflow.config.paths import get_paths


def _get_artifacts_dir() -> pathlib.Path:
    """获取 artifacts 暂存目录，位于 deer-flow base_dir 下。

    与 statistics._get_outputs_dir / delivery._has_chart_html 使用同一套
    Paths 解析体系，确保 delivery 打包时能找到图表生成的 HTML 文件。
    """
    return get_paths().base_dir / "ddprocessing" / "artifacts"


def _ensure_dir() -> pathlib.Path:
    d = _get_artifacts_dir()
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_chart_artifact(chart_option: dict, chart_id: str | None = None) -> str:
    """保存 ECharts option 为 JSON 文件，返回 artifact_id。

    Args:
        chart_option: ECharts option 字典。
        chart_id: 自定义 ID，不传时自动生成。
    """
    artifact_id = chart_id or f"chart_{uuid.uuid4().hex[:8]}"
    path = _ensure_dir() / f"{artifact_id}.json"
    path.write_text(json.dumps(chart_option, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact_id


def save_csv_artifact(df: pd.DataFrame, name: str) -> str:
    """保存 DataFrame 为 CSV 文件，返回 artifact_id。

    Args:
        name: 文件名（不含扩展名），如 "sample_table"。
    """
    artifact_id = f"{name}_{uuid.uuid4().hex[:6]}"
    path = _ensure_dir() / f"{artifact_id}.csv"
    df.to_csv(path, index=False, encoding="utf-8-sig")
    return artifact_id


def save_md_artifact(content: str, name: str) -> str:
    """保存 Markdown 内容为 .md 文件，返回 artifact_id。

    Args:
        content: Markdown 文本内容。
        name: 文件名（不含扩展名），如 "quality_report"。
    """
    artifact_id = f"{name}_{uuid.uuid4().hex[:6]}"
    path = _ensure_dir() / f"{artifact_id}.md"
    path.write_text(content, encoding="utf-8")
    return artifact_id


def save_zip_artifact(file_paths: list[str], name: str) -> str:
    """将多个文件打包为 ZIP，返回 artifact_id。

    Args:
        file_paths: 要打包的文件路径列表（可以是 artifact_id 或绝对路径）。
        name: ZIP 包名称（不含扩展名）。
    """
    artifact_id = f"{name}_{uuid.uuid4().hex[:6]}"
    zip_path = _ensure_dir() / f"{artifact_id}.zip"

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fp in file_paths:
            p = pathlib.Path(fp)
            if not p.exists():
                # 尝试在 artifacts 目录中查找
                p = _get_artifacts_dir() / fp
            if p.exists():
                zf.write(p, p.name)
            else:
                # 文件不存在时记录警告但不中断打包
                zf.writestr(f"_missing_{p.name}.txt", f"文件未找到: {fp}")

    return artifact_id


def get_download_ref(artifact_id: str) -> str:
    """返回成果文件的本地路径或下载引用。后续可替换为对象存储 URL。"""
    # 先检查 .zip
    for ext in [".zip", ".csv", ".json"]:
        p = _get_artifacts_dir() / f"{artifact_id}{ext}"
        if p.exists():
            return str(p.resolve())
    raise FileNotFoundError(f"成果文件不存在: {artifact_id}")


def cleanup_artifacts(older_than_hours: int = 24) -> int:
    """清理超过指定时间的临时成果文件，返回清理数量。"""
    cutoff = datetime.now(UTC).timestamp() - older_than_hours * 3600
    count = 0
    for p in _get_artifacts_dir().iterdir():
        if p.is_file() and p.stat().st_mtime < cutoff:
            p.unlink()
            count += 1
    return count
