"""A8 — 统计分析与图表工具

图表工具生成自包含 HTML 文件，写入 /mnt/user-data/outputs/，
通过 Command(update={"artifacts": [...]}) 使前端 artifact 面板可直接展示。

config.yaml 注册示例:
  use: app.ddprocessing.tools.statistics:aggregate_geological_data_tool
"""

import json
import pathlib
from typing import Annotated

from langchain.tools import InjectedToolCallId
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import Command

from app.ddprocessing.operators.aggregation import (
    build_thickness_bins,
    execute_groupby_aggregation,
)
from app.ddprocessing.operators.charting import (
    build_depth_lithology_matrix,
    build_echarts_html,
    build_echarts_waterfall_option,
)
from app.ddprocessing.operators.preprocessing import normalize_au_grade, standardize_depth_types
from app.ddprocessing.repositories.dataset_repository import load_dataset
from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime


def _prep(df):
    df = standardize_depth_types(df)
    if "au_grade_numeric" not in df.columns:
        df = normalize_au_grade(df)
    return df


def _get_outputs_dir(runtime: Runtime = None) -> pathlib.Path:
    """获取 outputs 物理路径，与 Gateway 路径解析保持一致。

    解析优先级：
    1. runtime.state["thread_data"]["outputs_path"]（ThreadDataMiddleware 写入）
    2. runtime.context["thread_id"] → get_paths().sandbox_outputs_dir()
    3. langgraph get_config()["configurable"]["thread_id"] → sandbox_outputs_dir()
    4. get_paths().base_dir / "ddprocessing" / "outputs"（最后兜底）
    """
    if runtime is not None:
        # 优先从 thread_data 取（与 Gateway 的 resolve_thread_virtual_path 同源）
        thread_data = runtime.state.get("thread_data") or {}
        outputs_path = thread_data.get("outputs_path")
        if outputs_path:
            return pathlib.Path(outputs_path)

        # 次选：从 runtime context 拿 thread_id 再通过 Paths 解析
        context = runtime.context or {}
        thread_id = context.get("thread_id")
        if thread_id:
            from deerflow.config.paths import get_paths
            from deerflow.runtime.user_context import get_effective_user_id

            return get_paths().sandbox_outputs_dir(thread_id, user_id=get_effective_user_id())

    # 再次选：从 langgraph config 拿 thread_id
    try:
        from langgraph.config import get_config

        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        if thread_id:
            from deerflow.config.paths import get_paths
            from deerflow.runtime.user_context import get_effective_user_id

            return get_paths().sandbox_outputs_dir(thread_id, user_id=get_effective_user_id())
    except RuntimeError:
        pass

    # 最后兜底：deer-flow base_dir 下的 ddprocessing/outputs
    from deerflow.config.paths import get_paths

    fallback = get_paths().base_dir / "ddprocessing" / "outputs"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


# ── v2.0 A8 通用聚合 ──────────────────────────────────────────────────────────


@tool
def aggregate_geological_data_tool(
    groupby: str = "hole_id",
    metrics: list[str] | None = None,
    dataset_id: str | None = None,
    runtime: Runtime = None,
) -> dict:
    """按指定维度分组统计，支持多指标聚合。

    groupby: 分组维度 (hole_id/lithology/formation_code/formation_name/exploration_id/lith_lithology)
    metrics: 指标列表 (count/total_thickness/avg_thickness/avg_au/max_au)
    详细示例见 statistics SKILL.md。
    """
    if metrics is None:
        metrics = ["count"]
    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)
    df = _prep(df)

    result_df = execute_groupby_aggregation(df, [groupby], metrics)

    return {
        "groupby": groupby,
        "metrics": metrics,
        "row_count": len(result_df),
        "columns": list(result_df.columns),
        "rows": result_df.to_dict(orient="records"),
    }


# ── 厚度直方图（自包含 HTML → artifact 面板展示） ────────────────────────────


@tool
def render_thickness_histogram_tool(
    dataset_id: str | None = None,
    bins: list[float] | None = None,
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """厚度分布直方图。默认分箱: 0-2-5-10-20-50m。前端 artifact 面板直接渲染。"""
    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)
    df = _prep(df)

    binned = build_thickness_bins(df, bins=bins)
    bin_counts = binned["thickness_bin_label"].value_counts().sort_index()

    chart_option = {
        "title": {"text": "样品厚度分布", "textStyle": {"color": "#eee"}},
        "backgroundColor": "#1a1a2e",
        "tooltip": {"trigger": "axis"},
        "xAxis": {
            "type": "category",
            "data": [str(k) for k in bin_counts.index],
            "name": "厚度区间",
            "axisLabel": {"color": "#ccc"},
        },
        "yAxis": {"type": "value", "name": "样品数", "axisLabel": {"color": "#ccc"}},
        "series": [
            {
                "type": "bar",
                "data": [int(v) for v in bin_counts.values],
                "itemStyle": {"color": "#5470c6"},
            }
        ],
    }

    # 生成自包含 HTML 并写入 outputs
    html = build_echarts_html(chart_option, title="样品厚度分布", use_gl=False)
    outputs_dir = _get_outputs_dir(runtime)
    html_path = outputs_dir / "thickness_histogram.html"
    html_path.write_text(html, encoding="utf-8")

    virtual_path = "/mnt/user-data/outputs/thickness_histogram.html"
    return Command(
        update={
            "artifacts": [virtual_path],
            "messages": [
                ToolMessage(
                    content=json.dumps(
                        {
                            "chart_type": "bar",
                            "bin_counts": {str(k): int(v) for k, v in bin_counts.items()},
                            "artifact_path": virtual_path,
                        },
                        ensure_ascii=False,
                    ),
                    tool_call_id=tool_call_id,
                )
            ],
        }
    )


# ── 3D 瀑布图（自包含 HTML → artifact 面板展示） ──────────────────────────────


@tool
def render_3d_waterfall_plot(
    dataset_id: str | None = None,
    depth_bin_size: float = 10.0,
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """钻孔岩性-深度 3D 柱状分布图（ECharts bar3D）。

    X=深度分箱, Y=岩性, Z=频数。前端 artifact 面板直接渲染。
    """
    ds_id = resolve_dataset_id(dataset_id, runtime)
    df = load_dataset(ds_id)
    df = _prep(df)

    matrix = build_depth_lithology_matrix(df, depth_bin_size=depth_bin_size)
    chart_option = build_echarts_waterfall_option(matrix)

    # 生成自包含 HTML（3D 需要 echarts-gl）并写入 outputs
    html = build_echarts_html(chart_option, title="钻孔岩性-深度 3D 分布", use_gl=True)
    outputs_dir = _get_outputs_dir(runtime)
    html_path = outputs_dir / "waterfall_3d.html"
    html_path.write_text(html, encoding="utf-8")

    virtual_path = "/mnt/user-data/outputs/waterfall_3d.html"
    return Command(
        update={
            "artifacts": [virtual_path],
            "messages": [
                ToolMessage(
                    content=json.dumps(
                        {
                            "chart_type": "bar3D",
                            "depth_bin_size": depth_bin_size,
                            "depth_bins": len(matrix["depth_bins"]),
                            "lithologies": len(matrix["lithologies"]),
                            "artifact_path": virtual_path,
                        },
                        ensure_ascii=False,
                    ),
                    tool_call_id=tool_call_id,
                )
            ],
        }
    )
