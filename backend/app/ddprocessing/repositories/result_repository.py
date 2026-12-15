"""
阶段3 Step3.3 — 处理结果访问仓储

负责数据画像报告、质控报告、矿化识别结果、统计结果和修复日志的保存与读取。
第一版以本地 JSON 文件为存储后端。
"""

import hashlib
import json
import pathlib
import tempfile
import uuid
from datetime import datetime

from app.ddprocessing.repositories._scope import repository_path
from app.ddprocessing.repositories.dataset_repository import _DATASETS_DIR
from app.ddprocessing.schemas.mineralization import MineralizationReport
from app.ddprocessing.schemas.profile import DatasetProfileReport
from app.ddprocessing.schemas.quality import QualityReport, QualityReportArtifact, RepairResult
from app.ddprocessing.schemas.statistics import StatisticsResult

_RESULTS_DIR = pathlib.Path(".deer-flow/ddprocessing/results")


def _ensure_dir() -> pathlib.Path:
    directory = repository_path(_RESULTS_DIR)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _save_json(prefix: str, data: dict) -> str:
    """保存 JSON 文件，返回 report_id。"""
    report_id = f"{prefix}_{uuid.uuid4().hex[:8]}"
    path = _ensure_dir() / f"{report_id}.json"
    # 将 datetime 转为 ISO 字符串
    payload = _serialize(data)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return report_id


def _load_json(report_id: str) -> dict:
    path = repository_path(_RESULTS_DIR, f"{report_id}.json")
    if not path.exists():
        raise FileNotFoundError(f"报告不存在: {report_id}")
    return json.loads(path.read_text(encoding="utf-8"))


def _serialize(obj):
    """递归将 Pydantic 模型和 datetime 转为可 JSON 序列化的 dict。"""
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_serialize(v) for v in obj]
    return obj


# ── 保存 ──────────────────────────────────────────────────────────────────────


def save_profile_report(report: DatasetProfileReport) -> str:
    """保存数据画像报告，返回 report_id。"""
    return _save_json("profile", report)


def save_quality_report(report: QualityReport) -> str:
    """保存质控报告，返回 report_id。"""
    return save_quality_report_artifact(report).report_id


def save_quality_report_artifact(report: QualityReport) -> QualityReportArtifact:
    """Persist an immutable report and the hash of its canonical JSON payload."""
    report_id = f"quality_{uuid.uuid4().hex}"
    directory = _ensure_dir()
    payload = report.model_dump(mode="json")
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    artifact = QualityReportArtifact(report_id=report_id, sha256=hashlib.sha256(canonical).hexdigest())
    payload["artifact"] = artifact.model_dump(mode="json")

    with tempfile.NamedTemporaryFile(dir=directory, mode="w", encoding="utf-8", delete=False) as temporary:
        tmp_path = pathlib.Path(temporary.name)
        try:
            json.dump(payload, temporary, ensure_ascii=False, indent=2)
            temporary.close()
            tmp_path.replace(directory / f"{report_id}.json")
        finally:
            tmp_path.unlink(missing_ok=True)
    return artifact


def save_mineralization_result(report: MineralizationReport) -> str:
    """保存矿化识别结果，返回 result_id。"""
    return _save_json("mineralization", report)


def save_statistics_result(result: StatisticsResult) -> str:
    """保存统计结果，返回 result_id。"""
    return _save_json("statistics", result)


def save_repair_log(result: RepairResult, dataset_id: str | None = None, version: int | None = None) -> str:
    """保存修复日志，返回 log_id。

    v2.0 扩展：可选传入 dataset_id 和 version，将修复日志关联到特定数据集版本。
    日志写入 .deer-flow/ddprocessing/datasets/{dataset_id}/repair_logs/ 目录。
    dataset_id=None 时保持 v1.0 行为（写入 results/ 目录）。
    """
    if dataset_id is not None:
        ds_log_dir = repository_path(_DATASETS_DIR, dataset_id, "repair_logs")
        ds_log_dir.mkdir(parents=True, exist_ok=True)
        log_id = f"repair_{uuid.uuid4().hex[:8]}"
        if version is not None:
            log_id = f"repair_v{version}_{uuid.uuid4().hex[:8]}"
        path = ds_log_dir / f"{log_id}.json"
        payload = _serialize(result)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return log_id
    return _save_json("repair", result)


def save_cleaning_profile(profile) -> str:
    """保存清洗确认记录，返回 profile_id。

    为后端接入预留：未来后端执行清洗管线后，可读取此记录获取用户选择的清洗方式。
    路径: .deer-flow/ddprocessing/results/cleaning_{profile_id}.json
    """
    return _save_json("cleaning", profile)


# ── 读取 ──────────────────────────────────────────────────────────────────────


def load_report(report_id: str) -> dict:
    """按 ID 读取任意报告，返回原始 dict。"""
    return _load_json(report_id)
