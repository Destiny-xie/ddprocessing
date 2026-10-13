"""数据验证与清洗方案解析工具。"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def validate_preprocessing_report(report_data: dict) -> list[str]:
    """验证预处理报告的结构完整性。

    检查必填字段是否存在，返回错误消息列表。
    空列表表示验证通过。
    """
    errors: list[str] = []

    if not isinstance(report_data, dict):
        return ["报告数据必须为字典类型"]

    # 必填顶层字段
    required_keys = ["report_id", "source_file", "data_stats", "proposed_actions"]
    for key in required_keys:
        if key not in report_data:
            errors.append(f"缺少必填字段: {key}")

    # data_stats 子字段
    data_stats = report_data.get("data_stats", {})
    if isinstance(data_stats, dict):
        for key in ("total_rows", "total_holes", "total_footage_m"):
            if key not in data_stats:
                errors.append(f"data_stats 缺少字段: {key}")

    # proposed_actions 基础校验
    actions = report_data.get("proposed_actions", [])
    if not isinstance(actions, list):
        errors.append("proposed_actions 必须为列表")
    elif len(actions) == 0:
        errors.append("proposed_actions 不能为空")
    else:
        for i, action in enumerate(actions):
            if not isinstance(action, dict):
                errors.append(f"proposed_actions[{i}] 必须为字典")
                continue
            for key in ("action_id", "field", "proposed_method"):
                if key not in action:
                    errors.append(f"proposed_actions[{i}] 缺少字段: {key}")

    return errors


def resolve_cleaning_methods(report, cleaning_overrides: dict | None = None) -> dict[str, str]:
    """根据预处理报告和用户覆盖项，解析最终清洗方法。

    对报告中的每个 proposed_actions：
    - 优先使用 cleaning_overrides 中用户指定的 method
    - 未覆盖的 action 使用 proposed_method（默认值）

    Args:
        report: PreprocessingReport 实例
        cleaning_overrides: {action_id: method} 的用户自定义覆盖，None 表示全用默认

    Returns:
        {action_id: final_method} 的映射
    """
    overrides = cleaning_overrides or {}
    resolved: dict[str, str] = {}

    for action in report.proposed_actions:
        action_id = action.action_id
        if action_id in overrides:
            resolved[action_id] = overrides[action_id]
        else:
            resolved[action_id] = action.proposed_method

    return resolved
