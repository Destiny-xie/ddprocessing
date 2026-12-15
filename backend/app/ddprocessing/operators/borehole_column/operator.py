"""Project one hole onto independent measured-depth tracks."""

import math
from collections import Counter
from collections.abc import Mapping
from heapq import heappop, heappush

import pandas as pd

from app.ddprocessing.schemas.borehole_column import (
    BoreholeColumn,
    ColumnCollar,
    ColumnDiagnostic,
    ColumnGeology,
    ColumnInterval,
    ColumnSample,
    ColumnStructure,
    ColumnSurvey,
)
from app.ddprocessing.schemas.structured_tables import SAMPLE_ASSAY_BASE_FIELDS

TRACK_TABLES = ("geology_interval", "sample_assay", "survey_record", "hole_structure")
_TRACK_FIELDS = {
    "geology_interval": ("layer_no", "rock_name", "description", "thickness", "recovery"),
    "sample_assay": ("sample_no", "sample_length", "core_length", "recovery"),
    "survey_record": ("inclination", "azimuth"),
    "hole_structure": ("diameter", "type", "remark"),
}
_IDENTITY_FIELDS = {
    "geology_interval": ("layer_no", "rock_name"),
    "sample_assay": ("sample_no",),
    "survey_record": ("inclination", "azimuth"),
    "hole_structure": ("diameter", "type"),
}
_NUMERIC_FIELDS = {
    "x", "y", "z", "dip", "azimuth", "thickness", "recovery",
    "sample_length", "core_length", "inclination", "diameter",
}


class ContractError(ValueError):
    """A required column input failed validation."""

    def __init__(self, code: str, table: str, message: str):
        super().__init__(message)
        self.code = code
        self.table = table


def _text(value: object) -> str | None:
    if pd.isna(value):
        return None
    return str(value) if str(value).strip() else None


def _number(value: object) -> float | None:
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _fields(record: dict, names: tuple[str, ...]) -> dict:
    return {
        name: (_number(record.get(name)) if name in _NUMERIC_FIELDS else _text(record.get(name)))
        for name in names
    }


def _hole_rows(table: pd.DataFrame, name: str, hole_id: str, columns: tuple[str, ...]) -> list[dict]:
    required = {"hole_id", "row_id", *columns}
    if table.columns.has_duplicates or (missing := required.difference(table.columns)):
        detail = "存在重复列" if table.columns.has_duplicates else f"缺少列 {', '.join(sorted(missing))}"
        raise ContractError("COLUMN_INPUT_INVALID", name, f"{name} {detail}。")
    return table.loc[table["hole_id"].eq(hole_id)].to_dict(orient="records")


def _collar(table: pd.DataFrame, hole_id: str) -> ColumnCollar:
    rows = _hole_rows(table, "hole_record", hole_id, ("total_depth",))
    if not rows:
        raise ContractError("COLUMN_HOLE_NOT_FOUND", "hole_record", "孔口表中没有此孔号。")
    if len(rows) != 1:
        raise ContractError("COLUMN_INPUT_INVALID", "hole_record", "孔口表中此孔号有多条记录。")
    row = rows[0]
    row_id = _text(row["row_id"])
    total_depth = _number(row["total_depth"])
    if not row_id or total_depth is None or total_depth <= 0:
        raise ContractError("COLUMN_INPUT_INVALID", "hole_record", "孔口记录需要来源行 ID 和正的有限终孔深。")
    attributes = ("x", "y", "z", "exploration_line", "open_date", "close_date", "dip", "azimuth")
    return ColumnCollar(row_id=row_id, hole_id=hole_id, total_depth=total_depth, **_fields(row, attributes))


def _track(
    table: pd.DataFrame | None,
    name: str,
    row_model: type[ColumnInterval],
    collar: ColumnCollar,
    elements: list[str],
    diagnostics: list[ColumnDiagnostic],
) -> list[ColumnInterval]:
    if table is None:
        diagnostics.append(ColumnDiagnostic(code="missing_table", table=name))
        return []
    rows = _hole_rows(table, name, collar.hole_id, ("from_depth", "to_depth", *_IDENTITY_FIELDS[name]))
    if not rows:
        diagnostics.append(ColumnDiagnostic(code="empty_track", table=name))
        return []

    items = []
    invalid_ids = 0
    invalid_depths = []
    missing_values = []
    row_ids = Counter(_text(row["row_id"]) for row in rows)
    for row in rows:
        row_id = _text(row["row_id"])
        if not row_id or row_ids[row_id] > 1:
            invalid_ids += 1
            continue
        start = _number(row["from_depth"])
        end = _number(row["to_depth"])
        if start is None or end is None or not 0 <= start < end:
            invalid_depths.append(row_id)
            continue
        values = _fields(row, _TRACK_FIELDS[name])
        if any(values[field] is None for field in _IDENTITY_FIELDS[name]):
            missing_values.append(row_id)
        if name == "sample_assay":
            values["assays"] = {element: _text(row.get(element)) for element in elements}
        items.append(row_model(row_id=row_id, from_depth=start, to_depth=end, **values))

    if invalid_ids:
        diagnostics.append(ColumnDiagnostic(code="invalid_row_id", table=name, count=invalid_ids))
    for code, ids in (
        ("invalid_interval", sorted(invalid_depths)),
        ("missing_values", sorted(missing_values)),
        ("beyond_total_depth", sorted(row.row_id for row in items if row.to_depth > collar.total_depth)),
    ):
        if ids:
            diagnostics.append(ColumnDiagnostic(code=code, table=name, row_ids=ids, count=len(ids)))

    # Allocate parallel lanes only when measured-depth intervals overlap.
    items.sort(key=lambda row: (row.from_depth, row.to_depth, row.row_id))
    occupied: list[tuple[float, int]] = []
    available: list[int] = []
    next_lane = 0
    overlaps = []
    for row in items:
        while occupied and occupied[0][0] <= row.from_depth:
            _, lane = heappop(occupied)
            heappush(available, lane)
        if occupied:
            overlaps.append(row.row_id)
        if available:
            row.lane = heappop(available)
        else:
            row.lane = next_lane
            next_lane += 1
        heappush(occupied, (row.to_depth, row.lane))
    if overlaps:
        diagnostics.append(ColumnDiagnostic(code="overlapping_intervals", table=name, row_ids=overlaps, count=len(overlaps)))
    return items


def build_borehole_column(
    tables: Mapping[str, pd.DataFrame],
    hole_id: str,
    elements: list[str] | None = None,
) -> BoreholeColumn:
    """Return independent interval tracks and source identifiers for one hole."""
    if not hole_id.strip():
        raise ContractError("COLUMN_INPUT_INVALID", "hole_record", "请指定孔号。")
    if "hole_record" not in tables:
        raise ContractError("COLUMN_INPUT_INVALID", "hole_record", "缺少孔口标准表。")
    collar = _collar(tables["hole_record"], hole_id)
    diagnostics: list[ColumnDiagnostic] = []
    assay = tables.get("sample_assay")
    available = [] if assay is None else [name for name in assay.columns if name not in SAMPLE_ASSAY_BASE_FIELDS]
    selected = available if elements is None else list(elements)
    if unavailable := [name for name in selected if name not in available]:
        diagnostics.append(ColumnDiagnostic(code="missing_elements", table="sample_assay", fields=unavailable))
    tracks = {
        name: _track(tables.get(name), name, model, collar, selected, diagnostics)
        for name, model in zip(TRACK_TABLES, (ColumnGeology, ColumnSample, ColumnSurvey, ColumnStructure), strict=True)
    }
    plot_depth = max(collar.total_depth, max((row.to_depth for track in tracks.values() for row in track), default=0))
    return BoreholeColumn(collar=collar, plot_depth=plot_depth, elements=selected, diagnostics=diagnostics, **tracks)
