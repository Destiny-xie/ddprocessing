"""
阶段1 Step1.5 — 统计分析相关结构

- StatisticsIntent      分析意图枚举（distribution/comparison/correlation/trend/ranking）
- GroupDimension        分组维度枚举（hole_id/lithology/formation_code/alteration/depth_bin）
- MetricType            统计指标枚举（count/total_thickness/avg_thickness/avg_au/max_au 等）
- ChartType             图表类型枚举（pie/bar/histogram/scatter/heatmap/table）
- StatisticsRequest     统计分析请求，含意图、分组维度、指标和可选筛选条件
- ChartObject           图表输出对象，含 ECharts option 供前端直接渲染
- InsightSummary        数据洞察摘要，含核心发现和下一步建议
- StatisticsResult      统计分析完整结果，含图表列表、洞察摘要和原始表格数据
"""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator

# ── 枚举 ──────────────────────────────────────────────────────────────────────


class StatisticsIntent(StrEnum):
    """分析意图，决定统计的计算方式和结果的解读角度。"""

    distribution = "distribution"
    """分布分析：如矿化段厚度分布、品位频率分布。"""

    comparison = "comparison"
    """对比分析：如不同岩性含矿性对比、不同钻孔矿化段数量对比。"""

    correlation = "correlation"
    """相关性分析：如品位与构造距离的相关性、厚度与品位的散点分析。"""

    trend = "trend"
    """趋势分析：如品位随深度变化趋势、矿化强度沿走向变化。"""

    ranking = "ranking"
    """排名分析：如各钻孔矿化段数量排名、各岩性含矿厚度排名。"""


class GroupDimension(StrEnum):
    """分组维度，决定统计结果按什么维度拆分组。"""

    hole_id = "hole_id"
    """按钻孔编号分组。"""

    lithology = "lithology"
    """按岩性分组。"""

    formation_code = "formation_code"
    """按地层标号分组。"""

    alteration = "alteration"
    """按蚀变类型分组（从岩性描述中提取关键词）。"""

    depth_bin = "depth_bin"
    """按深度区间分组（需要配合 depth_bin_size 筛选条件）。"""


class MetricType(StrEnum):
    """统计指标类型。"""

    count = "count"
    """数量（行数或段数）。"""

    total_thickness = "total_thickness"
    """累计厚度(m)。"""

    avg_thickness = "avg_thickness"
    """平均厚度(m)。"""

    avg_au = "avg_au"
    """平均 Au 品位(g/t)，基于 au_grade_numeric 计算。"""

    max_au = "max_au"
    """最高 Au 品位(g/t)。"""

    hit_ratio = "hit_ratio"
    """命中率（符合条件行数 / 总行数）。"""

    missing_ratio = "missing_ratio"
    """缺失率（指定字段的空值占比）。"""


class ChartType(StrEnum):
    """图表展现形式。"""

    pie = "pie"
    """饼图：适用于占比类统计，如各岩性含矿厚度占比。"""

    bar = "bar"
    """柱状图：适用于分组对比，如各钻孔矿化段数量。"""

    histogram = "histogram"
    """直方图：适用于分布分析，如矿化段厚度分布。"""

    scatter = "scatter"
    """散点图：适用于相关性分析，如品位 vs 厚度。"""

    heatmap = "heatmap"
    """热力图：适用于二维分布展示。"""

    table = "table"
    """表格：适用于明细数据展示和导出。"""


# ── 请求 ──────────────────────────────────────────────────────────────────────


class StatisticsRequest(BaseModel):
    """统计分析请求，指定分析意图、分组维度、统计指标和可选筛选条件。"""

    dataset_id: str
    """数据集标识。"""

    intent: StatisticsIntent
    """分析意图。"""

    group_by: GroupDimension
    """分组维度。"""

    metrics: list[MetricType] = Field(default_factory=list)
    """需要计算的统计指标列表，空列表表示全部默认指标。"""

    filters: dict[str, Any] = Field(default_factory=dict)
    """额外筛选条件。
    支持的值示例：
    - {"min_au": 0.1, "max_au": 10.0}    按品位范围筛选
    - {"depth_range": [0, 100]}           按深度区间筛选
    - {"exclude_review": True}            排除需复核段
    - {"hole_ids": ["ZKTEST001"]}         按钻孔筛选
    - {"depth_bin_size": 10}              深度分箱粒度(m)，group_by=depth_bin 时使用
    """

    @field_validator("metrics")
    @classmethod
    def validate_metrics_not_empty(cls, v: list[MetricType]) -> list[MetricType]:
        if not v:
            raise ValueError("metrics 不能为空，请至少指定一个统计指标")
        return v


# ── 图表 ──────────────────────────────────────────────────────────────────────


class ChartObject(BaseModel):
    """图表输出对象，前端可直接用 ECharts.setOption(echarts_option) 渲染。"""

    chart_id: str
    """图表唯一标识。"""

    chart_type: ChartType
    """图表类型。"""

    title: str
    """图表标题。"""

    echarts_option: dict[str, Any]
    """ECharts 配置对象。
    包含完整的 series、xAxis、yAxis、legend、tooltip 等配置，
    前端直接 setOption(echarts_option) 即可渲染，无需二次转换。
    table 类型时，echarts_option 为空，数据在父级 StatisticsResult.raw_table 中。
    """

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    """图表生成时间。"""


# ── 洞察 ──────────────────────────────────────────────────────────────────────


class InsightSummary(BaseModel):
    """数据洞察摘要，从统计结果中自动提取。"""

    key_findings: list[str] = Field(default_factory=list)
    """核心发现列表，每条为一句完整的中文陈述。
    示例：
    - "ZKTEST001 平均品位 0.58g/t，位列全部钻孔最高"
    - "金矿化碎裂岩含矿厚度占全区总厚度的 62%"
    - "碎裂蚀变泥岩与金矿化碎裂岩高度共生，共同出现于 85% 的矿化段"
    """

    recommendations: list[str] = Field(default_factory=list)
    """后续建议列表，每条为一句可执行的中文建议。
    示例：
    - "建议对 ZKTEST005 的孔位坐标进行复核后再做空间分析"
    - "ZKTEST009 的矿化-围岩组合段建议进行更细粒度的采样"
    """


# ── 结果 ──────────────────────────────────────────────────────────────────────


class StatisticsResult(BaseModel):
    """统计分析完整结果。"""

    dataset_id: str
    """数据集标识。"""

    charts: list[ChartObject] = Field(default_factory=list)
    """生成的图表列表。"""

    insight: InsightSummary = Field(default_factory=InsightSummary)
    """数据洞察摘要。"""

    raw_table: dict[str, Any] | None = None
    """原始统计表格数据，用于前端表格组件渲染。
    结构示例：{"columns": ["岩性", "矿化段数量", "累计厚度_m"], "rows": [["金矿化碎裂岩", 8, 42.5], ...]}
    """

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    """结果生成时间。"""
