"""Plan single-table repairs with existing QC and repair operators."""

import math
from typing import Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field

from app.ddprocessing.operators.preprocessing import compute_sample_length, standardize_depth_types
from app.ddprocessing.operators.quality_rules import (
    calc_adjacent_interval_delta,
    detect_depth_gap_from_delta,
    detect_depth_overlap_from_delta,
    detect_sample_length_mismatch,
)
from app.ddprocessing.operators.repair import close_depth_gap, fix_depth_overlap, fix_sample_length
from app.ddprocessing.operators.split_dataframe import split_dataframe
from app.ddprocessing.schemas.quality import QualityIssueLevel, RepairAction
from app.ddprocessing.schemas.structured_tables import BUSINESS_KEYS

PATCH_TABLES = {"sample_assay", "geology_interval"}


class CellEdit(BaseModel):
    row_id: str
    field: Literal["sample_length", "from_depth", "to_depth"]
    before_value: str | None
    after_value: str


class TableRepairAction(RepairAction):
    repair_id: str
    row_ids: list[str]
    edits: list[CellEdit] = Field(min_length=1)


class RepairOverride(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repair_id: str | None = None
    hole_id: str | None = None
    action_type: str | None = None
    from_depth: float | None = None
    to_depth: float | None = None
    after_value: float = Field(gt=0, allow_inf_nan=False)
    reason: str | None = None


def quarantine_table(row_ids: list[str]) -> str:
    parsed = {row.partition(":")[0] for row in row_ids if ":" in row}
    if len(parsed) != 1 or any(":" not in row for row in row_ids):
        raise ValueError("每次隔离请选择同一张标准表的行 ID。")
    table_name = parsed.pop()
    if table_name not in BUSINESS_KEYS:
        raise ValueError(f"不支持的标准表: {table_name}")
    return table_name


def validate_rows(table: pd.DataFrame, row_ids: list[str]) -> None:
    if "row_id" not in table or table["row_id"].isna().any() or table["row_id"].duplicated().any():
        raise ValueError("标准表缺少有效或唯一的 row_id。")
    if unknown := set(row_ids) - set(table["row_id"]):
        raise ValueError(f"找不到指定行: {', '.join(sorted(unknown))}")


def quarantine_rows(table: pd.DataFrame, row_ids: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not row_ids:
        raise ValueError("请选择要隔离的行。")
    validate_rows(table, row_ids)
    return split_dataframe(table, row_ids)


def _cell_value(value: object) -> str | None:
    return None if pd.isna(value) else str(value)


def _action(
    base: RepairAction,
    original: pd.DataFrame,
    repaired: pd.DataFrame,
    fields: tuple[str, ...],
) -> TableRepairAction:
    row_ids = repaired["row_id"].tolist()
    raw = original.loc[row_ids]
    before = standardize_depth_types(raw)
    after = repaired.set_index("row_id")
    edits = [
        CellEdit(
            row_id=row_id,
            field=field,
            before_value=_cell_value(raw.at[row_id, field]),
            after_value=str(after.at[row_id, field]),
        )
        for row_id in row_ids
        for field in fields
        if before.at[row_id, field] != after.at[row_id, field]
    ]
    return TableRepairAction(
        **base.model_dump(),
        repair_id=f"{base.action_type}:{row_ids[0]}",
        row_ids=row_ids,
        edits=edits,
    )


def plan_patch(table: pd.DataFrame, table_name: str, row_ids: list[str]) -> list[TableRepairAction]:
    if table_name not in PATCH_TABLES:
        raise ValueError("修复支持 sample_assay 或 geology_interval。")
    validate_rows(table, row_ids)
    columns = ["from_depth", "to_depth", "sample_length"] if table_name == "sample_assay" else ["from_depth", "to_depth"]
    required = {*columns, "hole_id"}
    if table_name == "geology_interval":
        required.add("thickness")
    if missing := required - set(table.columns):
        raise ValueError(f"标准表缺少字段: {', '.join(sorted(missing))}")

    original = table.set_index("row_id", drop=False)
    numeric = standardize_depth_types(table)
    numeric[columns] = numeric[columns].replace([math.inf, -math.inf], float("nan"))
    numeric = numeric.dropna(subset=["hole_id", *columns])
    numeric = numeric[numeric["to_depth"] > numeric["from_depth"]]
    selected = set(row_ids)
    actions = []
    if table_name == "sample_assay":
        prepared = compute_sample_length(numeric)
        for _, row in prepared.loc[prepared["sample_length_flag"] == "deviation"].iterrows():
            if selected and row["row_id"] not in selected:
                continue
            single = prepared.loc[[row.name]].reset_index(drop=True)
            repaired, proposals = fix_sample_length(single, detect_sample_length_mismatch(single))
            if proposals and float(proposals[0].after_value) > 0:
                actions.append(_action(proposals[0], original, repaired, ("sample_length",)))
        return actions

    ordered = numeric.sort_values(["hole_id", "from_depth"]).reset_index(drop=True)
    delta = calc_adjacent_interval_delta(ordered)
    if delta.empty:
        return actions
    changes = pd.to_numeric(delta["delta"]).fillna(0).ne(0)
    for index in delta.index[changes]:
        pair = ordered.iloc[index : index + 2].reset_index(drop=True)
        if selected and not selected.intersection(pair["row_id"]):
            continue
        if delta.at[index, "delta"] > 0:
            detector, repair = detect_depth_overlap_from_delta, fix_depth_overlap
        else:
            detector, repair = detect_depth_gap_from_delta, close_depth_gap
        issues = [issue for issue in detector(delta.loc[[index]]) if issue.level == QualityIssueLevel.low]
        if not issues:
            continue
        repaired, proposals = repair(pair, issues)
        if proposals and (repaired["to_depth"] > repaired["from_depth"]).all():
            actions.append(_action(proposals[0], original, repaired, ("from_depth", "to_depth")))
    return actions


def _legacy_key(action: TableRepairAction) -> str:
    return f"{action.hole_id}:{action.action_type}"


def select_patch(
    actions: list[TableRepairAction],
    skip_ids: list[str],
    overrides: list[RepairOverride],
) -> list[TableRepairAction]:
    skip = set(skip_ids)
    known = {key for action in actions for key in (action.repair_id, _legacy_key(action))}
    if skip - known:
        raise ValueError("跳过项必须来自本次修复预览。")
    selected = [action for action in actions if action.repair_id not in skip and _legacy_key(action) not in skip]

    used = set()
    for raw in overrides:
        override = RepairOverride.model_validate(raw)
        repair_id = override.repair_id
        if repair_id:
            matches = [i for i, action in enumerate(selected) if action.repair_id == repair_id]
        else:
            matches = [
                i
                for i, action in enumerate(selected)
                if action.hole_id == override.hole_id
                and action.action_type == override.action_type
                and (override.from_depth is None or override.from_depth == action.from_depth)
                and (override.to_depth is None or override.to_depth == action.to_depth)
            ]
        if len(matches) != 1 or matches[0] in used:
            raise ValueError("自定义修改必须唯一匹配一条未跳过的预览修复项。")
        index = matches[0]
        action = selected[index]
        if action.action_type != "fix_sample_length":
            raise ValueError("自定义 after_value 仅适用于样长修复。")
        text = str(override.after_value)
        selected[index] = action.model_copy(
            update={
                "after_value": text,
                "reason": override.reason or "用户确认的自定义样长",
                "edits": [action.edits[0].model_copy(update={"after_value": text})],
            }
        )
        used.add(index)
    return selected


def apply_patch(table: pd.DataFrame, table_name: str, actions: list[TableRepairAction]) -> pd.DataFrame:
    validate_rows(table, [edit.row_id for action in actions for edit in action.edits])
    result = table.set_index("row_id", drop=False).copy()
    edits = {}
    for action in actions:
        for edit in action.edits:
            key = (edit.row_id, edit.field)
            if key in edits or _cell_value(result.at[key]) != edit.before_value:
                raise ValueError("修复项有重复单元格或来源值已变化，请重新预览。")
            edits[key] = edit.after_value
    for key, value in edits.items():
        result.at[key] = value
    if table_name == "geology_interval":
        row_ids = sorted({row_id for row_id, _ in edits})
        intervals = result.loc[row_ids, ["from_depth", "to_depth"]].astype(float)
        thickness = intervals["to_depth"] - intervals["from_depth"]
        if not (thickness > 0).all():
            raise ValueError("本次修复会产生无效地质分层区间。")
        result.loc[row_ids, "thickness"] = thickness.map(lambda value: format(value, ".12g"))
    return result.reset_index(drop=True)
