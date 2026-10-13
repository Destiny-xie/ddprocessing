"""
阶段1 Step1.6 — 成果交付相关结构

- ExportFormat            导出格式枚举（csv/json/zip）
- DeliveryItem            单个成果项，含就绪状态和未就绪原因
- DeliveryReadinessCheck  成果完整性检查结果，列出所有成果项和阻挡打包的项
- DeliveryPackagePreview  成果包预览，生成 confirmation_id 供用户确认
- DeliveryPackageResult   成果包生成结果，含下载地址和过期时间
"""

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator


class ExportFormat(StrEnum):
    """导出格式枚举。"""

    csv = "csv"
    """单表 CSV 导出。"""

    json = "json"
    """结构化 JSON 导出。"""

    zip = "zip"
    """多文件 ZIP 压缩包，包含 CSV + JSON + 图表文件。"""


class DeliveryItem(BaseModel):
    """单个成果项，描述打包时的一项产出。"""

    item_type: str
    """成果项类型标识，如 "standardized_sample_table" / "quality_report" / "repair_log" /
    "mineralized_interval_list" / "statistics_charts" / "rule_snapshot"。
    """

    label: str
    """成果项显示名称，如 "标准化采样表" / "质控问题清单" / "矿化段统计表"。"""

    artifact_id: str | None = None
    """关联的成果文件 ID。成果未生成时可为 None。"""

    is_required: bool = True
    """是否为必须项。True 且 is_ready=False 时会阻挡打包。"""

    is_ready: bool = False
    """该成果是否已就绪。"""

    missing_reason: str | None = None
    """未就绪的原因描述，如"质控尚未执行，请先运行数据质控"。
    is_required=True 且 is_ready=False 时必填。"""

    @model_validator(mode="after")
    def validate_missing_reason_required(self) -> "DeliveryItem":
        if self.is_required and not self.is_ready:
            if self.missing_reason is None or self.missing_reason.strip() == "":
                raise ValueError(f"必须项 {self.item_type} 未就绪，missing_reason 不能为空")
        return self


class DeliveryReadinessCheck(BaseModel):
    """成果完整性检查结果。"""

    dataset_id: str
    """数据集标识。"""

    items: list[DeliveryItem] = Field(default_factory=list)
    """全部成果项的就绪状态列表。"""

    all_ready: bool = False
    """全部必须项是否均已就绪。True 表示可以进入预览和打包。"""

    blocking_items: list[DeliveryItem] = Field(default_factory=list)
    """阻挡打包的成果项列表（仅包含 is_required=True 且 is_ready=False 的项）。"""

    @model_validator(mode="after")
    def validate_all_ready_consistency(self) -> "DeliveryReadinessCheck":
        """all_ready 应与 blocking_items 保持一致。"""
        expected_blocking = [item for item in self.items if item.is_required and not item.is_ready]
        expected_all_ready = len(expected_blocking) == 0
        if self.all_ready != expected_all_ready:
            raise ValueError(f"all_ready={self.all_ready} 与 must-have 项的就绪状态不一致")
        # blocking_items 应与推导结果一致
        blocking_ids = {item.item_type for item in self.blocking_items}
        expected_ids = {item.item_type for item in expected_blocking}
        if blocking_ids != expected_ids:
            raise ValueError("blocking_items 与 must-have 未就绪项不一致")
        return self


class DeliveryPackagePreview(BaseModel):
    """成果包预览，生成 confirmation_id 供用户确认，不实际生成文件。"""

    confirmation_id: str
    """确认 ID（UUID），由 preview 工具生成，build_delivery_package 必须携带。"""

    item_count: int
    """成果项总数。"""

    file_list: list[str] = Field(default_factory=list)
    """将包含的文件名列表，如 ["标准化采样表.csv", "质控问题清单.csv", "矿化段清单.csv"]。"""

    estimated_size_kb: int = 0
    """预估文件大小(KB)。"""

    description: str
    """成果包内容的人类可读描述，供用户确认前阅读。
    如 "包含 5 个 CSV 文件和 2 个图表 PNG，共约 120KB"。
    """

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class DeliveryPackageResult(BaseModel):
    """成果包生成结果。"""

    confirmation_id: str
    """关联的确认 ID。"""

    package_id: str
    """成果包唯一标识。"""

    download_url: str
    """下载地址或本地文件路径。第一版使用本地路径，后续可替换为对象存储预签名 URL。"""

    files: list[str] = Field(default_factory=list)
    """实际包含的文件列表。"""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    expires_at: datetime | None = None
    """下载链接过期时间。None 表示永不过期（本地文件模式）。"""
