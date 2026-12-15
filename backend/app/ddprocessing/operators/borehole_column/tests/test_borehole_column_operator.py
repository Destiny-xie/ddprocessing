"""Verify measured-depth geometry and preservation of original sample data."""

import pandas as pd
import pytest

from app.ddprocessing.operators.borehole_column import ContractError, build_borehole_column
from app.ddprocessing.schemas.borehole_column import BoreholeColumn
from app.ddprocessing.schemas.structured_tables import FIXED_SCHEMAS, SAMPLE_ASSAY_BASE_FIELDS


def _table(name, *rows):
    columns = [*SAMPLE_ASSAY_BASE_FIELDS, "Au", "Cu"] if name == "sample_assay" else FIXED_SCHEMAS[name]
    return pd.DataFrame(rows).reindex(columns=columns)


@pytest.fixture
def tables():
    return {
        "hole_record": _table("hole_record", {"hole_id": "ZK01", "row_id": "hole_record:ZK01", "total_depth": "10"}),
        "geology_interval": _table(
            "geology_interval",
            {"hole_id": "ZK01", "row_id": "g2", "layer_no": "2", "rock_name": "泥岩", "from_depth": 6, "to_depth": 9},
            {"hole_id": "ZK01", "row_id": "g1", "layer_no": "1", "rock_name": "泥岩", "from_depth": 1, "to_depth": 5},
        ),
        "sample_assay": _table(
            "sample_assay",
            {"hole_id": "other", "row_id": "foreign", "sample_no": "a", "from_depth": 0, "to_depth": 1, "Au": "6"},
            {"hole_id": "ZK01", "row_id": "s1", "sample_no": "0001", "from_depth": 4, "to_depth": 7, "Au": "<0.1", "Cu": "0"},
            {"hole_id": "ZK01", "row_id": "s2", "sample_no": "0002", "from_depth": 6.5, "to_depth": 10, "Au": "0.20"},
        ),
        "hole_structure": _table(
            "hole_structure", {"hole_id": "ZK01", "row_id": "h1", "from_depth": 0, "to_depth": 8, "diameter": 95, "type": "套管"},
        ),
    }


def test_golden_or_reference_validation(tables):
    column = build_borehole_column(tables, "ZK01", ["Cu", "Au", "Pb"])
    assert [(r.row_id, r.from_depth, r.to_depth) for r in column.geology_interval] == [("g1", 1, 5), ("g2", 6, 9)]
    assert [(r.row_id, r.sample_no, r.from_depth, r.to_depth, r.lane) for r in column.sample_assay] == [
        ("s1", "0001", 4, 7, 0), ("s2", "0002", 6.5, 10, 1),
    ]
    assert column.sample_assay[0].assays == {"Cu": "0", "Au": "<0.1", "Pb": None}
    assert column.plot_depth == 10 and column.collar.total_depth == 10
    assert column.hole_structure[0].diameter == 95
    assert {item.code for item in column.diagnostics} == {"missing_elements", "missing_table", "overlapping_intervals"}



def test_boundary():
    geology = [
        {"hole_id": "ZK01", "row_id": f"g{i}", "layer_no": str(i), "rock_name": "灰岩", "from_depth": start, "to_depth": end}
        for i, (start, end) in enumerate([(0, 0), (4, 2), (float("nan"), 3), (2, float("inf")), (-1, 1), ("8.2", "11.1")])
    ]
    column = build_borehole_column({
        "hole_record": _table("hole_record", {"hole_id": "ZK01", "row_id": "h", "total_depth": "10"}),
        "geology_interval": _table("geology_interval", *geology, geology[0]),
        "sample_assay": _table("sample_assay"),
    }, "ZK01")
    assert [row.row_id for row in column.geology_interval] == ["g5"]
    assert column.plot_depth == 11.1
    assert column.elements == ["Au", "Cu"]
    assert {
        item.code: item.count for item in column.diagnostics if item.table == "geology_interval"
    } == {"invalid_row_id": 2, "invalid_interval": 4, "beyond_total_depth": 1}
    assert next(item for item in column.diagnostics if item.code == "invalid_interval").row_ids == ["g1", "g2", "g3", "g4"]


@pytest.mark.parametrize("rows,code", [
    ([], "COLUMN_HOLE_NOT_FOUND"),
    ([{"hole_id": "ZK01", "row_id": "h1", "total_depth": float("inf")}], "COLUMN_INPUT_INVALID"),
    ([{"hole_id": "ZK01", "row_id": "h1", "total_depth": "bad"}], "COLUMN_INPUT_INVALID"),
    ([{"hole_id": "ZK01", "row_id": "h1", "total_depth": 0}], "COLUMN_INPUT_INVALID"),
    ([{"hole_id": "ZK01", "row_id": "h1", "total_depth": 5}] * 2, "COLUMN_INPUT_INVALID"),
])
def test_invalid_input_and_error(rows, code):
    with pytest.raises(ContractError) as exc:
        build_borehole_column({"hole_record": _table("hole_record", *rows)}, "ZK01")
    assert exc.value.code == code
    assert exc.value.table == "hole_record"


def test_contract():
    collar = _table("hole_record", {"hole_id": "ZK01", "row_id": "h", "total_depth": 10})
    with pytest.raises(ContractError, match="from_depth"):
        build_borehole_column({"hole_record": collar, "geology_interval": _table("geology_interval").drop(columns="from_depth")}, "ZK01")


def test_boundary_stability():
    tables = {
        "hole_record": _table("hole_record", {"hole_id": "ZK01", "row_id": "h", "total_depth": "1.0001"}),
        "geology_interval": _table(
            "geology_interval",
            {"hole_id": "ZK01", "row_id": "a", "layer_no": "1", "rock_name": "灰岩", "from_depth": "0", "to_depth": "0.10001"},
            {"hole_id": "ZK01", "row_id": "b", "layer_no": "2", "rock_name": "泥岩", "from_depth": "0.10001", "to_depth": "1.0001"},
        ),
    }
    result = build_borehole_column(tables, "ZK01")
    first, second = result.geology_interval
    assert (first.lane, second.lane) == (0, 0)
    assert first.to_depth == second.from_depth == 0.10001
    assert second.to_depth == result.plot_depth == 1.0001
    assert not [item for item in result.diagnostics if item.table == "geology_interval"]


def test_typical(tables):
    data = build_borehole_column(tables, "ZK01")
    assert data.collar.hole_id == "ZK01"
    assert len(data.geology_interval) == len(data.sample_assay) == 2
    assert data.elements == ["Au", "Cu"]


def test_output_schema_and_semantics(tables):
    data = build_borehole_column(tables, "ZK01", ["Au"])
    encoded = data.model_dump_json()
    assert BoreholeColumn.model_validate_json(encoded) == data
    assert data.sample_assay[0].assays["Au"] == "<0.1"


def test_input_mutation(tables):
    before = {name: table.copy(deep=True) for name, table in tables.items()}
    result = build_borehole_column(tables, "ZK01", ["Cu", "Au"])
    result.sample_assay[0].assays["Cu"] = "7"
    for name, original in before.items():
        pd.testing.assert_frame_equal(tables[name], original)


def test_reproducibility(tables):
    reordered = {name: table.iloc[::-1] for name, table in tables.items()}
    assert build_borehole_column(tables, "ZK01") == build_borehole_column(reordered, "ZK01")


def test_nan_inf(tables):
    tables["hole_structure"] = tables["hole_structure"].assign(diameter=float("nan"), to_depth=float("inf"))
    result = build_borehole_column(tables, "ZK01")
    assert result.hole_structure == []
    assert any(d.code == "invalid_interval" and d.row_ids == ["h1"] for d in result.diagnostics)


def test_dtype(tables):
    typed = {name: table.astype("string") for name, table in tables.items()}
    assert build_borehole_column(tables, "ZK01") == build_borehole_column(typed, "ZK01")


def test_numeric_tolerance(tables):
    samples = tables["sample_assay"].astype({"to_depth": "float64"})
    samples.loc[samples["row_id"].eq("s2"), "to_depth"] = 10 + 1e-8
    tables["sample_assay"] = samples
    result = build_borehole_column(tables, "ZK01")
    assert result.plot_depth == 10 + 1e-8
    assert any(d.code == "beyond_total_depth" and d.row_ids == ["s2"] for d in result.diagnostics)


def test_profile_version(tables):
    # The standard-table profile consumes from_depth/to_depth and sample_no.
    tables["sample_assay"]["start_depth"] = "999"
    tables["sample_assay"]["legacy_sample_no"] = "invented"
    data = build_borehole_column(tables, "ZK01", ["Au"])
    assert (data.sample_assay[0].from_depth, data.sample_assay[0].sample_no) == (4, "0001")


def test_known_failure_cases(tables):
    del tables["geology_interval"]
    data = build_borehole_column(tables, "ZK01")
    assert data.geology_interval == []
    assert len(data.sample_assay) == 2
    assert any(d.code == "missing_table" and d.table == "geology_interval" for d in data.diagnostics)
