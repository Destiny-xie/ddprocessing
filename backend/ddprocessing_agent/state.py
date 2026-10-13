"""DDProcessing Agent 会话状态定义。

继承 deer-flow ThreadState，保留框架内置字段（sandbox、thread_data、title、
artifacts、todos、uploaded_files、viewed_images），确保与 deer-flow 内置
middleware 兼容。在此基础上扩展矿产数据处理专有字段。

所有业务字段使用 `ddp_` 前缀，避免与 ThreadState 通用字段和未来新增框架字段冲突。
"""

from typing import NotRequired

from deerflow.agents.thread_state import ThreadState


class DDProcessingState(ThreadState):
    """DDProcessing Agent 会话状态。

    继承 ThreadState 的全部字段：
    - messages (AgentState)             对话历史
    - sandbox                           沙箱状态
    - thread_data                       线程数据目录
    - title                             会话标题
    - artifacts                         产出物列表
    - todos                             任务清单
    - uploaded_files                    上传文件
    - viewed_images                     已查看图片

    扩展字段（只保存 ID 和摘要，不保存大型 DataFrame）：
    """

    # ── 数据集 ──
    dataset_id: NotRequired[str | None]
    """当前加载的数据集标识。None 表示使用默认 fixture 数据集。"""

    active_dataset_id: NotRequired[str | None]
    """当前会话的操作数据集 ID。"""

    cleaning_profile_id: NotRequired[str | None]
    """最近一次清洗确认的 profile_id。"""

    quarantine_dataset_id: NotRequired[str | None]
    """隔离数据集 ID。"""

    active_hole_ids: NotRequired[list[str] | None]
    """用户当前关注的钻孔编号列表。None 表示全选。"""

    # ── 阶段追踪 ──
    current_stage: NotRequired[str]
    """当前处理阶段: profile / quality / mineralization / feature / statistics / delivery"""

    # ── 报告引用（只存 ID） ──
    profile_report_id: NotRequired[str | None]
    quality_report_id: NotRequired[str | None]
    mineralization_result_id: NotRequired[str | None]
    feature_result_id: NotRequired[str | None]

    selected_rule_ids: NotRequired[list[str]]
    """当前启用的矿化识别规则。"""

    chart_ids: NotRequired[list[str]]

    # ── 版本 ──
    active_dataset_version: NotRequired[int | None]
    repair_version: NotRequired[int]

    # ── 词典 ──
    lexicon_change_ids: NotRequired[list[str]]

    terminology_review_id: NotRequired[str | None]
    """最近一次术语规范化审查记录 ID。"""

    terminology_review_status: NotRequired[str | None]
    """术语规范化状态: ready / no_changes / applied / applied_with_audit_warning / blocked / failed。"""

    terminology_review_summary: NotRequired[dict | None]
    """术语规范化审查摘要，不保存逐行大对象。"""

    # ── 品位对比 ──
    grade_contrast_result_id: NotRequired[str | None]

    # ── 矿化 v2 ──
    mineralization_v2_result_id: NotRequired[str | None]

    # ── 确认流 ──
    pending_confirmation: NotRequired[dict | None]
    """等待用户确认的操作。"""

    # ── 交付 ──
    delivery_package_id: NotRequired[str | None]
