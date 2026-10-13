"""
S0 数据接入相关 Schema

- CleansingAlternative       清洗方式备选项
- ProposedCleaningAction     待确认的清洗动作（尚未执行）
- FieldStats                 单字段统计
- DataStats                  数据集规模统计
- PreprocessingReport        后端预处理扫描报告（纯检测，未执行修改）
- CleaningConfirmation       用户确认的清洗方案
"""

from datetime import UTC, datetime

from pydantic import BaseModel, Field


class CleansingAlternative(BaseModel):
    """清洗方式的备选项。"""

    value: str
    label: str
    detail: str = ""


class ProposedCleaningAction(BaseModel):
    """待确认的清洗动作。

    后端管线扫描数据后发现的问题和推荐处理方式。
    status=pending 表示尚未执行，等待用户确认。
    """

    action_id: str
    field: str
    issue: str  # 检测到的问题
    proposed_method: str  # 推荐的处理方式
    proposed_detail: str = ""  # 推荐方式的详细说明
    alternatives: list[CleansingAlternative] = Field(default_factory=list)
    affected_rows: int = 0
    status: str = "pending"  # pending → confirmed → executed


class FieldStats(BaseModel):
    """单个字段的统计信息。"""

    field: str
    missing: int = 0
    missing_pct: float = 0.0
    below_detection_count: int | None = None  # 仅 au_grade 字段有意义
    status: str = "ok"  # ok / needs_action


class DataStats(BaseModel):
    """数据集规模统计。"""

    total_rows: int
    total_holes: int
    total_footage_m: float
    depth_range: dict[str, float]  # {"min": 0.0, "max": 100.0}
    column_count: int


class PreprocessingReport(BaseModel):
    """后端预处理扫描报告。

    这是后端管线对原始数据扫描后的输出，仅包含检测结果和建议，
    所有 proposed_actions 的 status 均为 pending，未执行任何修改。
    """

    report_id: str
    source_file: str
    data_stats: DataStats
    field_stats: list[FieldStats] = Field(default_factory=list)
    proposed_actions: list[ProposedCleaningAction] = Field(default_factory=list)
    all_actions_pending: bool = True
    note: str = ""


class CleaningConfirmation(BaseModel):
    """用户确认的清洗方案。

    overrides 中的键为 action_id，值为用户选择的 method。
    未出现在 overrides 中的 action 使用 proposed_method（默认值）。
    """

    report_id: str
    dataset_id: str
    overrides: dict[str, str] = Field(default_factory=dict)
    confirmed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
