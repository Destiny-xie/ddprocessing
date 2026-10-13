"""
阶段5 — 成果打包工具

config.yaml 注册示例:
  use: app.ddprocessing.tools.delivery:preview_delivery_package
"""

import json
import pathlib
import uuid
from datetime import UTC, datetime

from langchain_core.tools import tool

from app.ddprocessing.repositories.artifact_repository import (
    _get_artifacts_dir,
    get_download_ref,
    save_csv_artifact,
    save_md_artifact,
    save_zip_artifact,
)
from app.ddprocessing.repositories.dataset_repository import load_dataset
from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime

_RESULTS_DIR = pathlib.Path(".deer-flow/ddprocessing/results")


def _has_saved_report(prefix: str) -> bool:
    """检查是否存在指定前缀的报告文件。"""
    return any(_RESULTS_DIR.glob(f"{prefix}_*.json"))


def _has_chart_html(runtime: Runtime = None) -> list[pathlib.Path]:
    """检查 outputs 目录下是否有图表 HTML 文件。

    使用与 statistics.py 相同的 _get_outputs_dir 解析逻辑，
    确保与 Gateway 的 resolve_thread_virtual_path 解析到同一物理目录。
    """
    from app.ddprocessing.tools.statistics import _get_outputs_dir

    outputs_dir = _get_outputs_dir(runtime)
    return sorted(outputs_dir.glob("*.html")) if outputs_dir.exists() else []


def _check_readiness(dataset_id: str | None = None, runtime: Runtime = None) -> dict:
    """内部函数：检查各成果项的就绪状态（非 @tool，可被 preview 调用）。"""
    qc_ready = _has_saved_report("quality")
    min_ready = _has_saved_report("mineralization")
    repair_ready = _has_saved_report("repair")

    items = [
        {"type": "sample_table", "label": "标准化采样表", "is_required": True, "is_ready": True},
        {"type": "quality_report", "label": "质控问题清单", "is_required": True, "is_ready": qc_ready, "missing_reason": "" if qc_ready else "质控尚未执行，请先调用 check_* 系列工具"},
        {
            "type": "mineralized_intervals",
            "label": "矿化段清单",
            "is_required": True,
            "is_ready": min_ready,
            "missing_reason": "" if min_ready else "矿化识别尚未执行，请先调用 merge_adjacent_intervals_tool → score_mineralization_confidence_tool → apply_quality_penalty_tool",
        },
        {"type": "repair_log", "label": "修复日志", "is_required": False, "is_ready": repair_ready, "missing_reason": "" if repair_ready else "尚未执行修复操作"},
    ]
    blocking = [i for i in items if i["is_required"] and not i["is_ready"]]
    return {
        "dataset_id": dataset_id or "default",
        "items": items,
        "all_ready": len(blocking) == 0,
        "blocking_items": blocking,
    }


def _build_quality_report_md(issues: list[dict], summary: dict) -> str:
    """将质控报告转为 Markdown。"""
    level_order = {"fatal": 0, "high": 1, "medium": 2, "low": 3}
    issues_sorted = sorted(issues, key=lambda i: level_order.get(i.get("level", "low"), 9))

    lines = [
        "# 数据质控报告",
        "",
        f"**异常总数**: {summary.get('total_issues', 0)}",
        f"- 致命: {summary.get('fatal_count', 0)} | 严重: {summary.get('high_count', 0)}",
        f"  中等: {summary.get('medium_count', 0)} | 轻微: {summary.get('low_count', 0)}",
        "",
        "## 异常明细",
        "",
        "| 等级 | 钻孔 | 深度 | 类型 | 详情 | 处理建议 |",
        "|------|------|------|------|------|---------|",
    ]
    for issue in issues_sorted:
        level = issue.get("level", "?")
        hole = issue.get("hole_id", "?")
        depth = f"{issue.get('from_depth', '?')}-{issue.get('to_depth', '?')}m" if issue.get("from_depth") else "孔级"
        detail = str(issue.get("detail", ""))[:80]
        action = str(issue.get("suggested_action", ""))[:60]
        lines.append(f"| {level} | {hole} | {depth} | {issue.get('issue_type', '')} | {detail} | {action} |")
    return "\n".join(lines)


def _build_mineralization_report_md(intervals: list[dict]) -> str:
    """将矿化段清单转为 Markdown。"""
    lines = [
        "# 矿化段识别清单",
        "",
        f"**识别段数**: {len(intervals)}",
        "",
        "| 钻孔 | 深度 | 厚度(m) | 平均Au(g/t) | 最高Au(g/t) | 置信等级 | 类型 | 需复核 |",
        "|------|------|---------|------------|------------|---------|------|-------|",
    ]
    for iv in intervals:
        hole = iv.get("hole_id", "?")
        depth = f"{iv.get('from_depth', '?')}-{iv.get('to_depth', '?')}"
        thick = iv.get("thickness_m", 0)
        avg_au = f"{iv.get('avg_au', 0):.3f}"
        max_au = f"{iv.get('max_au', 0):.3f}"
        conf = iv.get("confidence", "?")
        itype = iv.get("interval_type", "?")
        review = "是" if iv.get("needs_review") else ""
        if review and iv.get("review_reason"):
            review += f": {iv.get('review_reason', '')[:40]}"
        lines.append(f"| {hole} | {depth} | {thick} | {avg_au} | {max_au} | {conf} | {itype} | {review} |")

    # 证据详情
    lines.append("\n## 命中依据\n")
    for iv in intervals:
        evidence = iv.get("hit_evidence", [])
        if evidence:
            depth = f"{iv.get('from_depth', '?')}-{iv.get('to_depth', '?')}"
            lines.append(f"**{iv.get('hole_id', '')} {depth}**:")
            for ev in evidence:
                lines.append(f"- {ev.get('field', '')}: {ev.get('description', ev.get('value', ''))}")
            lines.append("")
    return "\n".join(lines)


def _build_repair_log_md(log: list[dict]) -> str:
    """将修复日志转为 Markdown。"""
    lines = [
        "# 修复日志",
        "",
        f"**修复数量**: {len(log)}",
        "",
        "| 钻孔 | 深度 | 动作 | 修复前 | 修复后 | 原因 |",
        "|------|------|------|--------|--------|------|",
    ]
    for action in log:
        hole = action.get("hole_id", "?")
        depth = f"{action.get('from_depth', '?')}-{action.get('to_depth', '?')}m"
        atype = action.get("action_type", "")
        before = action.get("before_value", "")
        after = action.get("after_value", "")
        reason = str(action.get("reason", ""))[:60]
        lines.append(f"| {hole} | {depth} | {atype} | {before} | {after} | {reason} |")
    return "\n".join(lines)


@tool
def validate_delivery_readiness(dataset_id: str | None = None, runtime: Runtime = None) -> dict:
    """检查质控报告、矿化清单、修复日志等成果项是否就绪。"""
    return _check_readiness(dataset_id)


@tool
def preview_delivery_package(dataset_id: str | None = None, runtime: Runtime = None) -> dict:
    """预览成果包文件列表和预估大小，生成 confirmation_id。"""
    file_list = ["标准化采样表.csv"]
    if _has_saved_report("quality"):
        file_list.append("质控问题清单.md")
    if _has_saved_report("mineralization"):
        file_list.append("矿化段清单.md")
    if _has_saved_report("repair"):
        file_list.append("修复日志.md")
    chart_files = _has_chart_html(runtime)
    for cf in chart_files:
        file_list.append(f"图表_{cf.name}")

    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)
    estimated_kb = len(df) * 28 * 8 // 1024 + len(file_list) * 5 + sum(cf.stat().st_size // 1024 for cf in chart_files)
    return {
        "confirmation_id": str(uuid.uuid4()),
        "item_count": len(file_list),
        "file_list": file_list,
        "estimated_size_kb": estimated_kb,
        "description": f"包含 {len(file_list)} 个文件，预估 {estimated_kb}KB",
    }


@tool
def build_delivery_package(dataset_id: str | None = None, confirmation_id: str = "", runtime: Runtime = None) -> dict:
    """确认后生成 ZIP 成果包。必须传入 preview_delivery_package 返回的 confirmation_id。"""
    if not confirmation_id:
        return {"status": "failed", "message": "缺少 confirmation_id，请先调用 preview_delivery_package"}

    file_paths = []

    # 标准化采样表（始终导出）
    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)
    cid = save_csv_artifact(df, "sample_table")
    file_paths.append(f"{cid}.csv")

    # 质控问题清单（如果已运行）
    # 质控问题清单（Markdown 格式）
    if _has_saved_report("quality"):
        qc_files = list(_RESULTS_DIR.glob("quality_*.json"))
        if qc_files:
            latest = max(qc_files, key=lambda p: p.stat().st_mtime)
            data = json.loads(latest.read_text(encoding="utf-8"))
            issues = data.get("issues", [])
            summary = data.get("summary", {})
            md = _build_quality_report_md(issues, summary)
            qc_cid = save_md_artifact(md, "quality_report")
            file_paths.append(f"{qc_cid}.md")

    # 矿化段清单（Markdown 格式）
    if _has_saved_report("mineralization"):
        min_files = list(_RESULTS_DIR.glob("mineralization_*.json"))
        if min_files:
            latest = max(min_files, key=lambda p: p.stat().st_mtime)
            data = json.loads(latest.read_text(encoding="utf-8"))
            intervals = data.get("intervals", [])
            md = _build_mineralization_report_md(intervals)
            min_cid = save_md_artifact(md, "mineralization_report")
            file_paths.append(f"{min_cid}.md")

    # 修复日志（Markdown 格式）
    if _has_saved_report("repair"):
        repair_files = list(_RESULTS_DIR.glob("repair_*.json"))
        if repair_files:
            latest = max(repair_files, key=lambda p: p.stat().st_mtime)
            data = json.loads(latest.read_text(encoding="utf-8"))
            log = data.get("log", [])
            if log:
                md = _build_repair_log_md(log)
                log_cid = save_md_artifact(md, "repair_log")
                file_paths.append(f"{log_cid}.md")

    # 图表 HTML 文件（直接复制到 artifacts 目录）
    chart_files = _has_chart_html(runtime)
    for cf in chart_files:
        import shutil as _shutil

        dest = _get_artifacts_dir() / cf.name
        _shutil.copy2(cf, dest)
        file_paths.append(cf.name)

    # 规则配置快照
    rules_config = pathlib.Path(__file__).parent.parent / "config" / "rules" / "mineralization_v2.yaml"
    if rules_config.exists():
        dest = _get_artifacts_dir() / "mineralization_v2.yaml"
        import shutil as _shutil2

        _shutil2.copy2(rules_config, dest)
        file_paths.append("mineralization_v2.yaml")

    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    zip_id = save_zip_artifact(file_paths, name=f"delivery_{timestamp}")
    zip_local = get_download_ref(zip_id)

    # 复制到线程 outputs 目录供 present_files 使用
    # 使用与 statistics.py 相同的路径解析，确保与 Gateway 的
    # resolve_thread_virtual_path 解析到同一物理目录
    import shutil

    from app.ddprocessing.tools.statistics import _get_outputs_dir

    outputs_dir = _get_outputs_dir(runtime)
    output_name = f"DDProcessing_{timestamp}.zip"
    output_path = outputs_dir / output_name
    shutil.copy2(zip_local, output_path)

    return {
        "confirmation_id": confirmation_id,
        "package_id": zip_id,
        "files": [pathlib.Path(f).name for f in file_paths],
        "output_path": str(output_path),
        "description": (f"ZIP 已生成: {output_path}\n包含 {len(file_paths)} 个文件。请调用 present_files 工具使文件在前端可下载。"),
    }
