"""
S0 数据接入工具

- preview_preprocessing_report  展示后端预处理扫描报告（纯展示，不修改数据）
- confirm_cleaning_strategy     确认清洗方案，通知后端管线执行
- fetch_cleaned_dataset         从后端获取清洗后的宽表，注册为数据集

完整交互流程:
  preview → 用户确认 → confirm_cleaning_strategy → fetch_cleaned_dataset → QC

fetch_cleaned_dataset 是后续接数据库时唯一需要修改的接口。
当前模拟模式使用测试 fixture CSV 作为清洗后数据。
"""

import json
import pathlib
from typing import Annotated

import pandas as pd
from langchain.tools import InjectedToolCallId
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import Command

from app.ddprocessing.repositories.dataset_repository import register_dataset
from app.ddprocessing.repositories.result_repository import save_cleaning_profile
from app.ddprocessing.schemas.ingestion import CleaningConfirmation, PreprocessingReport
from app.ddprocessing.utils.validators import (
    resolve_cleaning_methods,
    validate_preprocessing_report,
)
from deerflow.tools.types import Runtime

# A2 阶段：固定 mock JSON 路径
_MOCK_REPORT_PATH = pathlib.Path(__file__).parent.parent / "tests" / "fixtures" / "preprocessing_report.json"


def _load_mock_report() -> dict:
    """加载模拟的后端预处理报告。"""
    with open(_MOCK_REPORT_PATH, encoding="utf-8") as f:
        return json.load(f)


# ── 工具 ──────────────────────────────────────────────────────────────────────


@tool
def preview_preprocessing_report() -> dict:
    """展示后端预处理扫描报告。

    报告包含：
    - 数据规模统计（行数、孔数、总进尺、深度范围）
    - 各字段缺失和异常统计
    - 检测到的问题及推荐清洗方式（含备选方案）
    - 所有动作为 pending 状态，尚未执行任何修改

    用户确认清洗方案后，调用 confirm_cleaning_strategy 注册数据集。

    纯展示工具，不修改任何数据。
    """
    report = _load_mock_report()

    # 格式化为 Agent 友好的展示
    stats = report["data_stats"]
    actions = report["proposed_actions"]

    summary_lines = [
        "## 数据预处理扫描报告\n",
        f"**源文件**: {report['source_file']}",
        f"**报告ID**: {report['report_id']}\n",
        "### 数据规模",
        f"- 总行数: {stats['total_rows']}",
        f"- 总孔数: {stats['total_holes']}",
        f"- 总进尺: {stats['total_footage_m']}m",
        f"- 深度范围: {stats['depth_range']['min']}m ~ {stats['depth_range']['max']}m\n",
        "### 检测到的问题及建议处理方式",
    ]

    for i, action in enumerate(actions, 1):
        summary_lines.append(f"**{i}. {action['field']}**: {action['issue']}")
        summary_lines.append(f"   - 建议: {action['proposed_detail']}")
        for alt in action.get("alternatives", []):
            marker = " ← 推荐" if alt["value"] == action["proposed_method"] else ""
            summary_lines.append(f"     - `{alt['value']}`: {alt['label']}{marker}")
        summary_lines.append(f"   - 影响行数: {action['affected_rows']}")
        summary_lines.append("")

    summary_lines.append("> 以上所有处理方式均为**待确认**状态，尚未执行任何数据修改。")
    summary_lines.append("> 确认后后端管线执行清洗，产出的宽表将注册为数据集，供后续 QC 使用。")

    # Derive dataset_id from source filename so the agent knows what to
    # pass to confirm_cleaning_strategy and fetch_cleaned_dataset.
    source_name = pathlib.Path(report["source_file"]).stem

    return {
        "report_id": report["report_id"],
        "source_file": report["source_file"],
        "dataset_id": source_name,
        "data_stats": stats,
        "field_stats": report.get("field_stats", []),
        "proposed_actions": actions,
        "all_actions_pending": report["all_actions_pending"],
        "display": "\n".join(summary_lines),
    }


@tool
def confirm_cleaning_strategy(
    dataset_id: str,
    cleaning_overrides: dict | None = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """确认预处理清洗方案，保存清洗配置并通知后端管线。

    用户接受默认方案或指定自定义清洗方式后调用此工具。
    此工具只做确认和配置保存，不注册数据集。
    确认后需调用 fetch_cleaned_dataset 从后端获取处理后的宽表。

    Args:
        dataset_id: 当前数据集标识
        cleaning_overrides: 用户自定义的清洗方式覆盖。
            None 或空 dict 表示接受全部默认方案。
    """
    report_data = _load_mock_report()

    errors = validate_preprocessing_report(report_data)
    if errors:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"预处理报告校验失败: {', '.join(errors)}",
                        tool_call_id=tool_call_id,
                    )
                ],
            }
        )

    report = PreprocessingReport(**report_data)
    resolved = resolve_cleaning_methods(report, cleaning_overrides)

    # 保存清洗确认记录（供审计和 delivery 使用）
    confirmation = CleaningConfirmation(
        report_id=report.report_id,
        dataset_id=dataset_id,
        overrides=cleaning_overrides or {},
    )
    profile_id = save_cleaning_profile(confirmation)

    return Command(
        update={
            "cleaning_profile_id": profile_id,
            "messages": [
                ToolMessage(
                    content=json.dumps(
                        {
                            "status": "submitted",
                            "profile_id": profile_id,
                            "resolved_methods": resolved,
                            "next_step": "清洗方案已提交后端管线。请调用 fetch_cleaned_dataset 获取处理后的宽表。",
                        },
                        ensure_ascii=False,
                        default=str,
                    ),
                    tool_call_id=tool_call_id,
                )
            ],
        }
    )


@tool
def fetch_cleaned_dataset(
    source_path: str | None = None,
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """从后端获取清洗后的宽表，注册为 cleaned 数据集。

    此接口是后续接数据库时唯一需要修改的位置。
    当前模拟模式：直接使用测试 fixture CSV。
    正式环境：查询数据库或调用后端 API 获取处理后的数据。

    Args:
        source_path: 用户上传的文件路径（如 /mnt/user-data/uploads/xxx.csv）。
                    None 表示使用默认 fixture CSV。
        runtime: 运行时上下文（自动注入），用于解析路径和会话隔离。

    应在 confirm_cleaning_strategy 之后调用。
    注册成功后将 dataset_id 写入 state.active_dataset_id，后续所有工具从 state 读取。
    """
    # ── 模拟：从后端取数据 ──
    # Resolve path through the standard pipeline so Windows sandbox virtual
    # paths are handled correctly.
    from app.ddprocessing.repositories.dataset_repository import _resolve_path, save_dataset_snapshot
    from app.ddprocessing.utils.dataset_utils import resolve_dataset_id

    ds_id = resolve_dataset_id(source_path, runtime)
    csv_path = _resolve_path(ds_id)

    dataset_ref = register_dataset(
        path=str(csv_path),
        source="cleaned",
    )

    # Create an initial snapshot so that subsequent tools resolving
    # the UUID dataset_id can find a v*.csv via Mode 0.
    thread_id = runtime.config.get("configurable", {}).get("thread_id") if runtime else None
    df = pd.read_csv(csv_path, dtype=str)
    save_dataset_snapshot(
        df,
        dataset_ref.dataset_id,
        reason="initial cleaned dataset",
        thread_id=thread_id,
    )

    return Command(
        update={
            "active_dataset_id": dataset_ref.dataset_id,
            "messages": [
                ToolMessage(
                    content=json.dumps(
                        {
                            "status": "ready",
                            "dataset_id": dataset_ref.dataset_id,
                            "dataset_name": dataset_ref.name,
                            "version": dataset_ref.version,
                            "row_count": dataset_ref.row_count,
                            "column_count": dataset_ref.column_count,
                            "note": "模拟模式：当前使用测试 fixture CSV。正式环境此处返回后端处理后的数据。",
                        },
                        ensure_ascii=False,
                        default=str,
                    ),
                    tool_call_id=tool_call_id,
                )
            ],
        }
    )
