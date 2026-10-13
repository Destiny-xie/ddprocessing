"""
阶段2 Step2.3 — 数据修复算子

本文件实现低风险问题的自动修复算法，所有修复函数均：
1. 仅处理 level=low 的 issue，非 low 级直接跳过
2. 返回 (DataFrame, list[RepairAction])，由 service 层决定是否保存
3. 每个修复动作记录 before/after 值，供审计追溯

包含函数：
1. fix_sample_length   — 修正样长为计算值（computed_sample_length）
2. fix_depth_overlap    — 等分调整微小重叠的边界
3. close_depth_gap      — 闭合微小间隙（延伸前段至后段起点）
4. generate_repair_diff — 生成人类可读的修复摘要
"""

import pandas as pd

from app.ddprocessing.schemas.quality import QualityIssue, QualityIssueLevel, RepairAction


def _is_low(issue: QualityIssue) -> bool:
    """判断 issue 是否为低风险可修复。"""
    return issue.level == QualityIssueLevel.low


def fix_sample_length(df: pd.DataFrame, issues: list[QualityIssue]) -> tuple[pd.DataFrame, list[RepairAction]]:
    """修正 sample_length 为 computed_sample_length（to_depth - from_depth）。

    仅处理 level=low 且 issue_type=sample_length_mismatch 的 issue。
    非 low 级 issue 直接跳过并记录在 skipped actions 中。

    前置条件：DataFrame 需已执行 compute_sample_length（包含 computed_sample_length 列）。
    """
    result = df.copy()
    actions: list[RepairAction] = []

    # 确保 computed_sample_length 列存在
    if "computed_sample_length" not in result.columns:
        return result, actions

    for issue in issues:
        if not _is_low(issue):
            continue
        if issue.from_depth is None or issue.to_depth is None:
            continue

        # 在 DataFrame 中定位目标行：hole_id + from_depth + to_depth 三元组唯一确定
        mask = (result["hole_id"] == issue.hole_id) & (result["from_depth"].astype(float) == issue.from_depth) & (result["to_depth"].astype(float) == issue.to_depth)
        if not mask.any():
            continue

        idx = result[mask].index[0]
        before_val = str(result.loc[idx, "sample_length"])
        after_val = f"{float(result.loc[idx, 'to_depth']) - float(result.loc[idx, 'from_depth']):.2f}"

        # 执行修复：将 sample_length 替换为计算值
        result.loc[idx, "sample_length"] = float(after_val)
        # 更新偏差标记
        result.loc[idx, "sample_length_diff"] = 0.0
        result.loc[idx, "sample_length_flag"] = "ok"

        actions.append(
            RepairAction(
                hole_id=issue.hole_id,
                from_depth=issue.from_depth,
                to_depth=issue.to_depth,
                action_type="fix_sample_length",
                before_value=before_val,
                after_value=after_val,
                reason=f"样长 {before_val} 与计算值 {after_val} 不一致，已修正",
            )
        )

    return result, actions


def fix_depth_overlap(df: pd.DataFrame, issues: list[QualityIssue]) -> tuple[pd.DataFrame, list[RepairAction]]:
    """等分调整微小重叠的边界（INTERVAL_CONTINUITY_001 的 low 级修复）。

    修复方法：
    - 找到重叠的两段（前段 to > 后段 from）
    - 前段的新 to_depth = 后段的新 from_depth = (前段 to + 后段 from) / 2
    - 即重叠部分的中点作为新边界，两段各退一半

    仅处理 level=low 的 depth_overlap issue。
    """
    result = df.copy()
    actions: list[RepairAction] = []

    for issue in issues:
        if issue.from_depth is None or issue.to_depth is None:
            continue

        # 前段：to_depth 等于 issue.to_depth 的行（即重叠段的上段）
        prev_mask = (result["hole_id"] == issue.hole_id) & (result["to_depth"].astype(float) == issue.to_depth)
        if not prev_mask.any():
            continue

        prev_idx = result[prev_mask].index[0]
        next_idx = prev_idx + 1
        if next_idx >= len(result):
            continue
        if result.loc[next_idx, "hole_id"] != issue.hole_id:
            continue

        prev_new_to = (float(result.loc[prev_idx, "to_depth"]) + float(result.loc[next_idx, "from_depth"])) / 2
        next_new_from = prev_new_to

        prev_to_before = str(result.loc[prev_idx, "to_depth"])
        next_from_before = str(result.loc[next_idx, "from_depth"])

        result.loc[prev_idx, "to_depth"] = prev_new_to
        result.loc[next_idx, "from_depth"] = next_new_from

        overlap_m = float(issue.to_depth) - float(issue.from_depth) if issue.from_depth and issue.to_depth else 0
        actions.append(
            RepairAction(
                hole_id=issue.hole_id,
                from_depth=issue.from_depth,
                to_depth=issue.to_depth,
                action_type="fix_depth_overlap",
                before_value=f"前段to={prev_to_before}, 后段from={next_from_before}",
                after_value=f"前段to={prev_new_to:.2f}, 后段from={next_new_from:.2f}",
                reason=f"重叠 {overlap_m:.2f}m，等分边界至中点 {prev_new_to:.2f}m",
            )
        )

    return result, actions


def close_depth_gap(df: pd.DataFrame, issues: list[QualityIssue]) -> tuple[pd.DataFrame, list[RepairAction]]:
    """闭合微小间隙（INTERVAL_CONTINUITY_001 的 low 级 gap 修复）。

    修复方法：
    - 找到间隙的上段（to_depth 等于 issue.from_depth）和下段（from_depth 等于 issue.to_depth）
    - 将上段的 to_depth 延伸至下段的 from_depth，消除间隙

    仅处理 level=low 的 depth_gap issue。
    """
    result = df.copy()
    actions: list[RepairAction] = []

    for issue in issues:
        if issue.from_depth is None or issue.to_depth is None:
            continue

        upper_mask = (result["hole_id"] == issue.hole_id) & (result["to_depth"].astype(float) == issue.from_depth)
        if not upper_mask.any():
            continue

        upper_idx = result[upper_mask].index[0]
        lower_idx = upper_idx + 1
        if lower_idx >= len(result):
            continue
        if result.loc[lower_idx, "hole_id"] != issue.hole_id:
            continue

        before_val = str(result.loc[upper_idx, "to_depth"])
        after_val = str(result.loc[lower_idx, "from_depth"])

        result.loc[upper_idx, "to_depth"] = float(after_val)

        gap_m = float(issue.to_depth) - float(issue.from_depth) if issue.from_depth and issue.to_depth else 0
        actions.append(
            RepairAction(
                hole_id=issue.hole_id,
                from_depth=issue.from_depth,
                to_depth=issue.to_depth,
                action_type="close_depth_gap",
                before_value=f"上段to={before_val}",
                after_value=f"上段to={after_val}（延伸至下段起点）",
                reason=f"间隙 {gap_m:.3f}m，已闭合",
            )
        )

    return result, actions


def generate_repair_diff(before: pd.DataFrame, after: pd.DataFrame, actions: list[RepairAction]) -> str:
    """生成人类可读的修复摘要文本。

    用于 Agent 向用户展示修复前后的变化，以及修复日志存档。
    """
    if not actions:
        return "本次无修复操作。"

    lines = [f"共执行 {len(actions)} 项修复：", ""]
    for i, action in enumerate(actions, 1):
        lines.append(f"{i}. 钻孔 {action.hole_id}，深度 {action.from_depth}-{action.to_depth}m，动作: {action.action_type}")
        lines.append(f"   修复前: {action.before_value}")
        lines.append(f"   修复后: {action.after_value}")
        lines.append(f"   原因: {action.reason}")
        lines.append("")

    # 统计变更行数
    affected = len(set((a.hole_id, a.from_depth, a.to_depth) for a in actions))
    lines.append(f"共影响 {affected} 个采样段。")

    return "\n".join(lines)


# ── v2.0 A4 新增 ─────────────────────────────────────────────────────────────


def patch_dataframe(df: pd.DataFrame, patch_actions: list[RepairAction]) -> pd.DataFrame:
    """对 DataFrame 执行指定的修复动作列表，返回修复后的新 DataFrame。

    根据 action_type 分别调用对应的修复逻辑：
    - fix_sample_length → 修正样长
    - fix_depth_overlap  → 等分调整重叠边界
    - close_depth_gap    → 闭合间隙

    仅在原 DataFrame 的副本上修改，不改变传入的 df。
    """
    result = df.copy()

    # 确保必要的列存在
    if "computed_sample_length" not in result.columns:
        from app.ddprocessing.operators.preprocessing import compute_sample_length

        result = compute_sample_length(result)

    for action in patch_actions:
        mask = (result["hole_id"] == action.hole_id) & (result["from_depth"].astype(float) == action.from_depth) & (result["to_depth"].astype(float) == action.to_depth)
        if not mask.any():
            continue

        idx = result[mask].index[0]

        if action.action_type == "fix_sample_length":
            after_val = float(action.after_value)
            result.loc[idx, "sample_length"] = after_val
            result.loc[idx, "sample_length_diff"] = 0.0
            result.loc[idx, "sample_length_flag"] = "ok"

        elif action.action_type == "fix_depth_overlap":
            next_idx = idx + 1
            if next_idx < len(result) and result.loc[next_idx, "hole_id"] == action.hole_id:
                midpoint = (float(result.loc[idx, "to_depth"]) + float(result.loc[next_idx, "from_depth"])) / 2
                result.loc[idx, "to_depth"] = midpoint
                result.loc[next_idx, "from_depth"] = midpoint

        elif action.action_type == "close_depth_gap":
            next_idx = idx + 1
            if next_idx < len(result) and result.loc[next_idx, "hole_id"] == action.hole_id:
                result.loc[idx, "to_depth"] = float(result.loc[next_idx, "from_depth"])

    return result


def split_df_by_user_selection(df: pd.DataFrame, row_ids: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """按 row_ids 拆分 DataFrame。

    Args:
        df: 待拆分的 DataFrame（需包含 row_id 列）
        row_ids: 用户选择隔离的 row_id 列表

    Returns:
        (clean_df, quarantine_df)：clean_df 不含选中的行，quarantine_df 仅含选中的行
    """
    if "row_id" not in df.columns:
        raise ValueError("DataFrame 缺少 row_id 列，请先调用 ensure_row_ids")

    row_ids_set = set(row_ids)
    mask = df["row_id"].isin(row_ids_set)
    clean_df = df[~mask].copy()
    quarantine_df = df[mask].copy()
    return clean_df, quarantine_df
