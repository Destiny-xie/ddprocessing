"""Run both QC entry points against registered structured inputs."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from app.ddprocessing.repositories import dataset_repository, result_repository
from app.ddprocessing.schemas.structured_tables import FIXED_SCHEMAS, SAMPLE_ASSAY_BASE_FIELDS
from app.ddprocessing.tools.run_data_ingestion import run_data_ingestion
from app.ddprocessing.tools.run_quality_check import run_quality_check
from app.ddprocessing.tools.run_single_quality_check import run_single_quality_check

_DATASET_ID = "ingestion_qc"
_TEST_DATA = Path(__file__).resolve().parents[6] / "test_data"


@pytest.fixture
def qc_workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ds = dataset_repository._DATASETS_DIR / _DATASET_ID
    tables = ds / "tables"
    tables.mkdir(parents=True)
    (ds / "meta.json").write_text('{"source": "ingestion"}', encoding="utf-8")
    (ds / "v1.csv").write_text("hole_id,to_depth\nold_wide,100\n", encoding="utf-8")
    return tables


def _write_table(tables, name, rows):
    columns = SAMPLE_ASSAY_BASE_FIELDS if name == "sample_assay" else FIXED_SCHEMAS[name]
    pd.DataFrame(rows).reindex(columns=columns).to_csv(tables / f"{name}.csv", index=False)


def _runtime(dataset_id):
    return SimpleNamespace(state={"active_dataset_id": dataset_id}, config={"configurable": {"thread_id": "qc"}})


def test_selective_read_uses_state_and_only_required_table(qc_workspace):
    _write_table(qc_workspace, "hole_record", [{"row_id": "hole_record:001", "hole_id": "001", "y": 200, "z": 15}])
    result = run_single_quality_check.func(["coord_nulls"], runtime=_runtime(_DATASET_ID))
    assert result["status"] == "completed"
    assert result["dataset_id"] == _DATASET_ID
    assert result["total_issues"] == 1
    assert result["results"]["coord_nulls"][0]["source_rows"] == {"hole_record": ["hole_record:001"]}
    run = result["rule_status"]["coord_nulls"]
    assert run["required_tables"] == ["hole_record"]
    assert run["sources"]["hole_record"]["revision"] is None
    assert len(run["sources"]["hole_record"]["sha256"]) == 64
    assert not list(qc_workspace.glob("*_revisions.*"))

    blocked = run_single_quality_check.func(["coord_nulls"], "missing", runtime=_runtime(_DATASET_ID))
    assert blocked["status"] == "blocked"
    assert blocked["dataset_id"] == "missing"
    assert blocked["total_issues"] is None
    assert blocked["results"] == {}


def test_missing_empty_and_invalid_tables_have_distinct_rule_states(qc_workspace):
    _write_table(qc_workspace, "survey_record", [])
    (qc_workspace / "hole_record.csv").write_text("row_id,hole_id\nhole_record:ZK,ZK\n", encoding="utf-8")
    result = run_quality_check.func(_DATASET_ID)
    assert result["status"] == "failed"
    assert result["report_id"] is None and result["summary"] is None
    assert result["by_check"] == {}
    assert result["rule_status"]["coord_nulls"]["status"] == "failed"
    assert result["rule_status"]["angle_out_of_range"]["status"] == "skipped_not_applicable"
    assert result["rule_status"]["sample_length"]["status"] == "blocked_missing_table"
    assert run_quality_check.func()["status"] == "blocked"


def test_geology_revision_is_used_and_a_corrupt_pointer_does_not_fall_back(qc_workspace):
    rows = [
        {"row_id": "geology_interval:ZK:1", "hole_id": "ZK", "from_depth": 0.0, "to_depth": 1},
        {"row_id": "geology_interval:ZK:2", "hole_id": "ZK", "from_depth": 2.0, "to_depth": 3},
    ]
    _write_table(qc_workspace, "geology_interval", rows)
    latest = pd.DataFrame(rows)
    latest.loc[1, "from_depth"] = 1.005
    dataset_repository.save_table_revision(_DATASET_ID, "geology_interval", pd.DataFrame(rows), expected_revision=0, reason="test ingestion")
    dataset_repository.save_table_revision(_DATASET_ID, "geology_interval", latest, expected_revision=1, reason="test revision")

    result = run_single_quality_check.func(["depth_gap"], _DATASET_ID, tolerance_m=0.001)
    assert result["status"] == "completed"
    assert result["rule_status"]["depth_gap"]["sources"]["geology_interval"]["revision"] == 2
    gap, = result["results"]["depth_gap"]
    assert gap["level"] == "medium"
    assert gap["source_rows"] == {"geology_interval": [row["row_id"] for row in rows]}

    (qc_workspace / "geology_interval_revisions.json").write_text("{}", encoding="utf-8")
    failed = run_single_quality_check.func(["depth_gap"], _DATASET_ID)
    assert failed["status"] == "failed"
    assert failed["total_issues"] is None


def test_selected_tolerance_applies_at_sample_length_preprocessing(qc_workspace):
    _write_table(qc_workspace, "sample_assay", [
        {"row_id": "sample_assay:ZK:H", "hole_id": "ZK", "from_depth": 0, "to_depth": 2, "sample_length": 2.005},
    ])
    loose = run_single_quality_check.func(["sample_length"], _DATASET_ID)
    strict = run_single_quality_check.func(["sample_length", "sample_length"], _DATASET_ID, 0.001)
    assert loose["total_issues"] == 0
    assert strict["total_issues"] == 1
    assert strict["rule_status"]["sample_length"]["parameters"] == {"tolerance_m": 0.001}
    assert not strict["results"]["sample_length"][0]["machine_fixable"]


def test_real_ingestion_full_and_single_qc_share_results_and_persist_lineage(qc_workspace):
    paths = sorted(str(p) for p in _TEST_DATA.glob("ZK3002*.docx"))
    assert len(paths) == 3
    command = run_data_ingestion.func(file_paths=paths, tool_call_id="ingest")
    assert "active_dataset_id" in command.update, command.update["messages"][0].content
    dataset_id = command.update["active_dataset_id"]
    full = run_quality_check.func(runtime=_runtime(dataset_id))
    assert full["status"] in {"completed", "partial"}
    assert len(full["rule_status"]) == 10
    assert full["by_check"]["check_length_inconsistency"] >= 0
    assert full["rule_status"]["length_inconsistency"]["parameters"] == {"tolerance_m": 0.05}
    assert full["rule_status"]["depth_gap"]["sources"]["geology_interval"]["revision"] == 1
    assert full["rule_status"]["sample_length"]["sources"]["sample_assay"]["revision"] is None

    single = run_single_quality_check.func(["coord_nulls", "sample_length"], dataset_id)
    assert full["by_check"]["check_collar_coordinate_nulls"] == len(single["results"]["coord_nulls"])
    assert full["by_check"]["check_sample_length"] == len(single["results"]["sample_length"])
    stored = json.loads((result_repository._RESULTS_DIR / f"{full['report_id']}.json").read_text(encoding="utf-8"))
    assert stored["dataset_id"] == dataset_id
    assert stored["rule_status"] == full["rule_status"]
    assert stored["summary"] == full["summary"]
    assert stored["issues"] == full["issues"]
    artifact = stored.pop("artifact")
    assert artifact == full["artifact"]
    assert artifact["revision"] == 1
    canonical = json.dumps(stored, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert artifact["sha256"] == hashlib.sha256(canonical).hexdigest()


def test_report_failure_is_visible_and_repeat_runs_are_independent(qc_workspace, monkeypatch):
    _write_table(qc_workspace, "hole_record", [{"row_id": "hole_record:001", "hole_id": "001"}])
    first = run_quality_check.func(_DATASET_ID)
    second = run_quality_check.func(_DATASET_ID)
    assert first["status"] == second["status"] == "partial"
    assert first["report_id"] != second["report_id"]
    assert first["issues"] == second["issues"]
    assert "check_sample_length" not in first["by_check"]

    file = Path("results")
    file.touch()
    monkeypatch.setattr(result_repository, "_RESULTS_DIR", file)
    failed = run_quality_check.func(_DATASET_ID)
    assert failed["status"] == "failed"
    assert failed["error_code"] == "QC_REPORT_WRITE_FAILED"
    assert failed["report_id"] is None


def test_concurrent_reports_do_not_overwrite_each_other(qc_workspace):
    _write_table(qc_workspace, "hole_record", [{"row_id": "hole_record:001", "hole_id": "001"}])
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run_quality_check.func, [_DATASET_ID, _DATASET_ID]))
    assert len({result["report_id"] for result in results}) == 2
    assert results[0]["rule_status"] == results[1]["rule_status"]
    assert len(list(result_repository._RESULTS_DIR.glob("quality_*.json"))) == 2


def test_non_numeric_sample_values_are_not_clean_checks(qc_workspace):
    _write_table(qc_workspace, "sample_assay", [
        {"row_id": "sample_assay:01:H", "hole_id": "01", "from_depth": 0, "to_depth": 2, "sample_length": "unrecorded"},
    ])
    result = run_single_quality_check.func(["sample_length"], _DATASET_ID)
    assert result["status"] == "blocked"
    assert result["rule_status"]["sample_length"]["status"] == "skipped_not_applicable"
    assert result["total_issues"] is None


def test_invalid_request_cannot_select_fixture_or_use_invalid_tolerance(qc_workspace):
    assert run_single_quality_check.func([], _DATASET_ID)["error_code"] == "QC_INVALID_RULE_IDS"
    assert run_single_quality_check.func(["other"], _DATASET_ID)["error_code"] == "QC_INVALID_RULE_IDS"
    assert run_single_quality_check.func(["coord_nulls"], _DATASET_ID, float("nan"))["error_code"] == "QC_INVALID_TOLERANCE"
    assert run_single_quality_check.func(["coord_nulls"], "../legacy.csv")["status"] == "failed"
