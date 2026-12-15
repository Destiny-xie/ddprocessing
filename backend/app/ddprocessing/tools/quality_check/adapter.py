"""Resolve and load the structured inputs needed by the selected QC rules."""

import logging
from dataclasses import dataclass
from typing import Literal

import pandas as pd

from app.ddprocessing.repositories.dataset_repository import read_structured_table
from app.ddprocessing.repositories.result_repository import save_quality_report_artifact
from app.ddprocessing.schemas.quality import QualityIssue, QualityReport, QualityReportArtifact, QualityRuleRun, QualityTableSource
from app.ddprocessing.tools.quality_check.core import RULES, build_report, check_rule
from app.ddprocessing.tools.runtime import ToolContext

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class QualityChecks:
    dataset_id: str | None
    results: dict[str, list[QualityIssue]]
    rule_status: dict[str, QualityRuleRun]

    @property
    def status(self) -> Literal["completed", "partial", "blocked", "failed"]:
        if not self.results:
            return "failed" if any(run.status == "failed" for run in self.rule_status.values()) else "blocked"
        if len(self.results) < len(self.rule_status) or any(run.uncovered_holes for run in self.rule_status.values()):
            return "partial"
        return "completed"

    def result_metadata(self) -> dict:
        return {
            "status": self.status,
            "dataset_id": self.dataset_id,
            "rule_status": {key: run.model_dump(mode="json") for key, run in self.rule_status.items()},
        }


def run_checks(
    rule_ids: list[str],
    dataset_id: str | None,
    tolerance_m: float | None = None,
) -> QualityChecks:
    ds_id = dataset_id
    tables: dict[str, pd.DataFrame] = {}
    sources: dict[str, QualityTableSource] = {}
    read_errors: dict[str, tuple[str, str]] = {}

    table_names = dict.fromkeys(name for rule_id in rule_ids for name in RULES[rule_id].fields)
    for table_name in table_names:
        if not ds_id:
            read_errors[table_name] = ("blocked_missing_table", "缺少数据集 ID，请先完成结构化数据接入。")
            continue
        try:
            table, info = read_structured_table(ds_id, table_name)
            sources[table_name] = QualityTableSource(revision=info["revision"], sha256=info["sha256"])
            tables[table_name] = table
        except FileNotFoundError:
            read_errors[table_name] = ("blocked_missing_table", f"未找到已登记数据集 {ds_id} 的 {table_name} 表。")
        except (ValueError, OSError):
            logger.warning("Could not read QC table %s", table_name, exc_info=True)
            read_errors[table_name] = ("failed", f"{table_name} 表读取或完整性校验失败。")

    results = {}
    rule_status = {}
    for rule_id in rule_ids:
        required = RULES[rule_id].fields
        issues, run = check_rule(
            rule_id,
            {name: tables[name] for name in required if name in tables},
            {name: sources[name] for name in required if name in sources},
            {name: read_errors[name] for name in required if name in read_errors},
            tolerance_m,
        )
        rule_status[rule_id] = run
        if run.status == "executed":
            results[rule_id] = issues
    return QualityChecks(dataset_id=ds_id, results=results, rule_status=rule_status)


def persist_quality_report(report: QualityReport) -> QualityReportArtifact | None:
    try:
        return save_quality_report_artifact(report)
    except OSError:
        logger.warning("Could not persist QC report", exc_info=True)
        return None


def check_all(dataset_id: str | None) -> dict:
    run = run_checks(list(RULES), dataset_id)
    response = run.result_metadata()
    status = run.status
    notes = [
        f"- {key}: {item.message or '部分钻孔缺少可比较深度'}"
        + (f"（{', '.join(item.uncovered_holes)}）" if item.uncovered_holes else "")
        for key, item in run.rule_status.items()
        if item.status != "executed" or item.uncovered_holes
    ]
    if status in {"blocked", "failed"} or run.dataset_id is None:
        return {
            **response,
            "summary": None,
            "report_id": None,
            "artifact": None,
            "by_check": {},
            "issues": [],
            "display": "\n".join(["## 质控检测未产出有效结果", *notes]),
        }

    results = {RULES[key].report_key: issues for key, issues in run.results.items()}
    report = build_report(run.dataset_id, results, status, run.rule_status)
    summary = report.summary
    artifact = persist_quality_report(report)
    lines = [
        "## 质控检测报告",
        f"**已执行规则发现 {summary.total_issues} 项异常**",
        f"- Fatal {summary.fatal_count} · High {summary.high_count} · Medium {summary.medium_count} · Low {summary.low_count}",
        *notes,
        *(f"- [{issue.level.value.upper()}] {issue.hole_id}：{issue.detail}" for issue in report.issues),
    ]
    if artifact is None:
        response.update(status="failed", error="质控已计算，报告保存失败。", error_code="QC_REPORT_WRITE_FAILED")
        lines.insert(1, "报告保存失败。")
    return {
        **response,
        "summary": summary.model_dump(mode="json"),
        "report_id": artifact.report_id if artifact else None,
        "artifact": artifact.model_dump(mode="json") if artifact else None,
        "by_check": {key: len(group) for key, group in results.items()},
        "issues": [issue.model_dump(mode="json") for issue in report.issues],
        "display": "\n".join(lines),
    }


def run(context: ToolContext, dataset_id: str | None = None) -> dict:
    with context.storage():
        return check_all(context.resolve_dataset_id(dataset_id))
