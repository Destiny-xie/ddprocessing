"""
阶段1 Step1.3 — 数据质控与修复相关结构

- QualityIssueLevel      异常严重程度枚举（fatal/high/medium/low），决定修复策略
- QualityIssueType       异常类型枚举，每种类型对应一条质控规则
- QualityIssue           单条质控异常，含定位、分级、处理建议和是否可自动修复
- QualityIssueSummary    质控报告中的分类统计摘要
- QualityCheckRequest    质控检测请求，可指定数据集、钻孔和规则范围
- QualityReport          质控检测报告，汇总全部异常和分类统计
- RepairAction           单条修复动作，记录修复前后的值和修复原因
- RepairPreview          修复预览，生成 confirmation_id，不实际执行修改
- RepairResult           修复执行结果，含成功/跳过计数、修复日志和新数据版本号
"""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class QualityIssueLevel(StrEnum):
    """异常严重程度分级，决定修复策略。"""

    fatal = "fatal"
    """致命问题，该孔/该流程终止，禁止自动修复。"""

    high = "high"
    """严重问题，暂停并等待人工核对，禁止自动修复。"""

    medium = "medium"
    """中等问题，生成建议并等待人工确认，确认前不得修改数据。"""

    low = "low"
    """轻微问题，用户确认参数后可以自动修复。"""


class QualityIssueType(StrEnum):
    """异常类型枚举，每种类型对应一条质控规则。"""

    sample_length_mismatch = "sample_length_mismatch"
    """样长与计算值不一致（SAMPLE_LENGTH_001）。"""

    depth_overlap = "depth_overlap"
    """相邻采样段深度重叠（INTERVAL_CONTINUITY_001）。"""

    depth_gap = "depth_gap"
    """相邻采样段之间存在深度间隙（INTERVAL_CONTINUITY_001）。"""

    invalid_depth_order = "invalid_depth_order"
    """起始深度 >= 终止深度，数据逻辑硬错误。"""

    core_gt_sample = "core_gt_sample"
    """岩矿心长大于样长（CORE_LENGTH_001）。"""

    coord_anomaly = "coord_anomaly"
    """孔位坐标量级/范围异常（COLLAR_COORD_001）。"""

    angle_out_of_range = "angle_out_of_range"
    """X轴夹角超出 [0, 180] 范围（SURVEY_XANGLE_001）。"""

    length_inconsistent = "length_inconsistent"
    """采样表、位置表、形态表三表孔长不一致（LENGTH_CONSISTENCY_001）。"""


class QualityIssue(BaseModel):
    """单条质控异常，包含定位信息、分级和是否可自动修复。"""

    rule_id: str
    """关联的规则 ID，如 SAMPLE_LENGTH_001。"""

    hole_id: str
    """出问题的钻孔编号。"""

    from_depth: float | None = None
    """异常发生的起始深度(m)，孔级异常（如坐标异常）时为 None。"""

    to_depth: float | None = None
    """异常发生的终止深度(m)，孔级异常时为 None。"""

    issue_type: QualityIssueType
    """异常类型。"""

    level: QualityIssueLevel
    """严重程度。"""

    detail: str
    """人类可读的异常描述，如"10-12.5m 样长填 2.60，应为 2.50"。"""

    suggested_action: str
    """建议处理方式，如"自动修复样长并记录修复前后"。"""

    machine_fixable: bool = False
    """该问题是否可由工具自动修复。

    v2.0 变更：machine_fixable 基于异常类型是否适合代码自动修复，不再与 level 绑定。
    例如 depth_overlap（等分边界）和 depth_gap（闭合间隙）算法不依赖幅度，
    因此任意 level 均可标记为可修复。level 仅供用户参考优先级。

    注意：即使 machine_fixable=True，也必须先经过 preview_auto_fix_tool → 用户确认 →
    再调用 apply_auto_fix_tool 的流程，不会不经确认就直接修改数据。"""

    source_rows: dict[str, list[str]] = Field(default_factory=dict)
    """标准表名及该异常关联的行 ID。"""

    @model_validator(mode="after")
    def validate_depth_for_segment_issue(self) -> "QualityIssue":
        """段级异常（非孔级）时 from_depth 和 to_depth 必须同时存在。"""
        segment_level_types = {
            QualityIssueType.sample_length_mismatch,
            QualityIssueType.depth_overlap,
            QualityIssueType.depth_gap,
            QualityIssueType.invalid_depth_order,
            QualityIssueType.core_gt_sample,
        }
        if self.issue_type in segment_level_types:
            if self.from_depth is None or self.to_depth is None:
                raise ValueError(f"issue_type={self.issue_type.value} 为段级异常，from_depth 和 to_depth 不能为 None")
        return self


class QualityIssueSummary(BaseModel):
    """质控报告中的分类统计，各级计数之和必须等于 total_issues。"""

    total_issues: int = 0
    fatal_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0

    @model_validator(mode="after")
    def validate_counts_match_total(self) -> "QualityIssueSummary":
        total = self.fatal_count + self.high_count + self.medium_count + self.low_count
        if total != self.total_issues:
            raise ValueError(f"分级计数之和 ({total}) 与 total_issues ({self.total_issues}) 不一致")
        return self


class QualityCheckRequest(BaseModel):
    """质控检测请求，可指定数据集、钻孔范围和规则范围。"""

    dataset_id: str
    """数据集标识。"""

    hole_ids: list[str] | None = None
    """筛选的钻孔列表，None 表示全选。"""

    rule_ids: list[str] | None = None
    """筛选的规则列表，None 表示运行全部规则。"""


class QualityTableSource(BaseModel):
    revision: int | None
    sha256: str


class QualityRuleRun(BaseModel):
    status: Literal["executed", "skipped_not_applicable", "blocked_missing_table", "failed"]
    required_tables: tuple[str, ...]
    sources: dict[str, QualityTableSource] = Field(default_factory=dict)
    parameters: dict[str, float] = Field(default_factory=dict)
    uncovered_holes: list[str] = Field(default_factory=list)
    message: str | None = None
    error_code: str | None = None


class QualityReportArtifact(BaseModel):
    report_id: str
    revision: Literal[1] = 1
    sha256: str


class QualityReport(BaseModel):
    """质控检测报告，汇总全部异常和分类统计。"""

    dataset_id: str
    """数据集标识。"""

    issues: list[QualityIssue] = Field(default_factory=list)
    """检测到的全部异常列表，无异常时为空。"""

    summary: QualityIssueSummary
    """分类统计摘要。"""

    status: Literal["completed", "partial"] = "completed"
    rule_status: dict[str, QualityRuleRun] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    """报告生成时间。"""


class RepairAction(BaseModel):
    """单条修复动作，记录修复前后的值。"""

    hole_id: str
    """所在钻孔编号。"""

    from_depth: float
    """修复发生的起始深度(m)。"""

    to_depth: float
    """修复发生的终止深度(m)。"""

    action_type: str
    """修复类型标识，如 fix_sample_length / fix_overlap / close_gap。"""

    before_value: str
    """修复前的值（转为字符串以统一表示不同类型）。"""

    after_value: str
    """修复后的值。"""

    reason: str
    """修复原因，如"样长 2.60 与计算值 2.50 不一致"。"""


class RepairPreview(BaseModel):
    """修复预览，生成 confirmation_id 供用户确认，不实际修改数据。"""

    confirmation_id: str
    """确认 ID（UUID），由 preview_* 工具生成，apply_* 操作必须携带。"""

    issue_count: int
    """本次待修复的异常数量（仅含 low 级可自动修复的）。"""

    affected_holes: list[str] = Field(default_factory=list)
    """受影响的钻孔列表。"""

    repair_actions: list[RepairAction] = Field(default_factory=list)
    """各修复动作的预览列表。"""

    estimated_changes: str
    """修复前后变更的人类可读摘要。"""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RepairResult(BaseModel):
    """修复执行结果，含成功/跳过计数、修复日志和新数据版本号。"""

    confirmation_id: str
    """关联的确认 ID。"""

    applied_count: int
    """成功修复的数量。"""

    skipped_count: int
    """跳过的数量（非 low 级或验证未通过的 issue）。"""

    log: list[RepairAction] = Field(default_factory=list)
    """实际执行的修复动作日志。"""

    new_version: int
    """修复后数据集的版本号，对应 DatasetRef.version 递增。"""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
