"""Verify structured repair through DeerFlow's real ToolNode invocation protocol."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pandas as pd
import pytest
from jsonschema import Draft202012Validator
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from app.ddprocessing.repositories import confirmation_repository, dataset_repository
from app.ddprocessing.schemas.structured_tables import FIXED_SCHEMAS, SAMPLE_ASSAY_BASE_FIELDS
from app.ddprocessing.tools import run_data_ingestion, run_quality_check, run_quality_repair, run_single_quality_check
from app.ddprocessing.tools.quality_repair import adapter
from ddprocessing_agent.state import DDProcessingState

_DATASET = "ingestion_repair"
_SAMPLES = (
    {"row_id": "sample_assay:ZK:S01", "hole_id": "ZK", "sample_no": "S01", "from_depth": "0", "to_depth": "1", "sample_length": "0.6", "Au": "0.12"},
    {"row_id": "sample_assay:ZK:S02", "hole_id": "ZK", "sample_no": "S02", "from_depth": "0", "to_depth": "1", "sample_length": "0.4", "Au": "0.17"},
)


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    dataset = dataset_repository._DATASETS_DIR / _DATASET
    tables = dataset / "tables"
    tables.mkdir(parents=True)
    (dataset / "meta.json").write_text('{"source": "ingestion"}', encoding="utf-8")
    (dataset / "v1.csv").write_text("legacy\nsentinel\n", encoding="utf-8")
    return tables


@pytest.fixture
def call_tool(workspace):
    graph = StateGraph(DDProcessingState)
    graph.add_node("tools", ToolNode([run_data_ingestion, run_quality_check, run_single_quality_check, run_quality_repair], handle_tool_errors=False))
    graph.add_edge(START, "tools")
    graph.add_edge("tools", END)
    compiled = graph.compile(checkpointer=InMemorySaver())

    def call(name, args, thread="repair"):
        call_id = uuid4().hex
        message = AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id, "type": "tool_call"}])
        state = compiled.invoke({"messages": [message]}, config={"configurable": {"thread_id": thread}})
        reply = state["messages"][-1]
        assert isinstance(reply, ToolMessage) and reply.tool_call_id == call_id
        assert reply.status == "success"
        return state, json.loads(reply.content)

    return call


def _write(tables, name, rows):
    columns = [*SAMPLE_ASSAY_BASE_FIELDS, "Au"] if name == "sample_assay" else FIXED_SCHEMAS[name]
    pd.DataFrame(rows).reindex(columns=columns).to_csv(tables / f"{name}.csv", index=False)


def _direct(**args):
    command = run_quality_repair.func(dataset_id=_DATASET, tool_call_id="test", **args)
    return json.loads(command.update["messages"][0].content)


def test_real_docx_qc_then_repair_and_recheck(call_tool):
    source = Path(__file__).resolve().parents[6] / "test_data"
    paths = sorted(str(path) for path in source.glob("ZK3002*.docx"))
    assert len(paths) == 3
    state, ready = call_tool("run_data_ingestion", {"file_paths": paths})
    dataset_id = state["active_dataset_id"]
    assert ready["status"] == "ready" and ready["tables"]["sample_assay"] == 389

    _, report = call_tool("run_quality_check", {})
    assert report["summary"]["total_issues"] == 14
    source_rows = [row_id for issue in report["issues"] for row_id in issue["source_rows"]["sample_assay"]]
    dataset = dataset_repository._DATASETS_DIR / dataset_id
    root_snapshots = {path: path.read_bytes() for path in dataset.rglob("v*.csv")}
    assert root_snapshots
    state, preview = call_tool("run_quality_repair", {"action": "patch", "row_ids": source_rows})
    cid = preview["confirmation_id"]
    assert state["pending_confirmation"]["confirmation_id"] == cid
    assert preview["source_revision"] is None and preview["table_name"] == "sample_assay"
    assert preview["action_count"] == 14
    assert not (dataset / "tables/sample_assay_revisions.json").exists()

    state, result = call_tool("run_quality_repair", {"action": "patch", "confirmation_id": cid})
    assert result["status"] == "applied" and result["applied_count"] == 14
    assert result["new_revision"] == 2 and state["active_dataset_version"] == ready["version"]
    assert state["pending_confirmation"] is None
    parent, prev = dataset_repository.load_table_revision(dataset_id, "sample_assay", revision=1)
    current, latest = dataset_repository.read_structured_table(dataset_id, "sample_assay")
    assert prev["sha256"] == result["parent_sha256"]
    assert latest["sha256"] == result["new_artifact_hash"]
    pd.testing.assert_frame_equal(parent.drop(columns="sample_length"), current.drop(columns="sample_length"))
    assert all(path.read_bytes() == content for path, content in root_snapshots.items())
    assert dataset_repository.read_structured_table(dataset_id, "geology_interval")[1]["revision"] == 1
    _, recheck = call_tool("run_single_quality_check", {"rule_ids": ["sample_length"]})
    assert recheck["status"] == "completed" and recheck["total_issues"] == 0
    assert recheck["rule_status"]["sample_length"]["sources"]["sample_assay"]["revision"] == 2


def test_duplicate_intervals_patch_by_row_id_and_reconfirm_overrides(workspace, call_tool):
    _write(workspace, "sample_assay", _SAMPLES)
    args = {"action": "patch", "dataset_id": _DATASET}
    _, preview = call_tool("run_quality_repair", args)
    first, second = preview["repair_actions"]
    assert first["repair_id"] != second["repair_id"]
    assert [first["row_ids"], second["row_ids"]] == [[_SAMPLES[0]["row_id"]], [_SAMPLES[1]["row_id"]]]
    _, repreview = call_tool(
        "run_quality_repair",
        {
            **args,
            "confirmation_id": preview["confirmation_id"],
            "skip_issue_ids": [first["repair_id"]],
            "override_fixes": [{"repair_id": second["repair_id"], "after_value": 0.99}],
        },
    )
    assert repreview["status"] == "preview"
    assert repreview["confirmation_id"] != preview["confirmation_id"]
    assert not (workspace / "sample_assay_revisions.json").exists()
    assert call_tool("run_quality_repair", {**args, "confirmation_id": preview["confirmation_id"]})[1]["status"] == "blocked"
    _, result = call_tool("run_quality_repair", {**args, "confirmation_id": repreview["confirmation_id"]})
    assert result["status"] == "applied"
    restored, _ = dataset_repository.read_structured_table(_DATASET, "sample_assay")
    assert restored["sample_length"].tolist() == ["0.6", "0.99"]
    assert restored["Au"].tolist() == ["0.12", "0.17"]


def test_geology_repair_uses_sorted_neighbors_and_updates_thickness(workspace, call_tool):
    rows = [
        {"row_id": "geology_interval:ZK:3", "hole_id": "ZK", "layer_no": "3", "from_depth": "2.005", "to_depth": "3", "thickness": "0.995"},
        {"row_id": "geology_interval:ZK:1", "hole_id": "ZK", "layer_no": "1", "from_depth": "0", "to_depth": "1.005", "thickness": "1.005"},
        {"row_id": "geology_interval:ZK:2", "hole_id": "ZK", "layer_no": "2", "from_depth": "1", "to_depth": "2", "thickness": "1"},
    ]
    _write(workspace, "geology_interval", rows)
    _, preview = call_tool("run_quality_repair", {"action": "patch", "dataset_id": _DATASET, "table_name": "geology_interval"})
    assert preview["status"] == "preview"
    assert {item["action_type"] for item in preview["repair_actions"]} == {"fix_depth_overlap", "close_depth_gap"}
    _, applied = call_tool("run_quality_repair", {"action": "patch", "dataset_id": _DATASET, "confirmation_id": preview["confirmation_id"]})
    assert applied["status"] == "applied"
    result, _ = dataset_repository.read_structured_table(_DATASET, "geology_interval")
    assert result["row_id"].tolist() == [row["row_id"] for row in rows]
    assert result["thickness"].astype(float).tolist() == pytest.approx([0.995, 1.0025, 1.0025])
    _, check = call_tool("run_single_quality_check", {"dataset_id": _DATASET, "rule_ids": ["depth_overlap", "depth_gap"]})
    assert check["status"] == "completed" and check["total_issues"] == 0


def test_quarantine_pins_rows_and_preserves_registered_isolated_data(workspace, call_tool):
    _write(workspace, "sample_assay", _SAMPLES)
    chosen, kept = [row["row_id"] for row in _SAMPLES]
    args = {"action": "quarantine", "dataset_id": _DATASET}
    _, preview = call_tool("run_quality_repair", {**args, "row_ids": [chosen]})
    assert preview["table_name"] == "sample_assay"
    assert preview["preview_rows"][0]["row_id"] == chosen
    token = {"confirmation_id": preview["confirmation_id"]}
    _, wrong_thread = call_tool("run_quality_repair", {**args, **token}, thread="other")
    assert wrong_thread["status"] == "blocked"
    _, wrong_rows = call_tool("run_quality_repair", {**args, **token, "row_ids": [kept]})
    assert wrong_rows["status"] == "blocked"
    assert not (workspace / "sample_assay_revisions.json").exists()
    assert not confirmation_repository.load_confirmation(token["confirmation_id"]).consumed

    state, applied = call_tool("run_quality_repair", {**args, **token})
    assert applied["status"] == "quarantined" and applied["quarantined_rows"] == 1
    qid = state["quarantine_dataset_id"]
    isolated, info = dataset_repository.read_structured_table(qid, "sample_assay")
    remaining, latest = dataset_repository.read_structured_table(_DATASET, "sample_assay")
    assert remaining["row_id"].tolist() == [kept]
    assert isolated["row_id"].tolist() == [chosen] and isolated["Au"].tolist() == ["0.12"]
    assert latest["quarantine"]["dataset_id"] == qid
    assert info["revision"] == 1 and info["sha256"] == applied["quarantine_artifact"]["sha256"]
    metadata = json.loads((dataset_repository._DATASETS_DIR / qid / "meta.json").read_text())
    assert metadata["parent_dataset_id"] == _DATASET
    assert metadata["source_sha256"] == latest["parent_sha256"]
    log_path = dataset_repository._DATASETS_DIR / _DATASET / "repair_logs" / f"{applied['repair_log_id']}.json"
    log = json.loads(log_path.read_text())
    assert log["quarantined_row_ids"] == [chosen] and log["quarantine_dataset_id"] == qid
    _, replay = call_tool("run_quality_repair", {**args, **token})
    assert replay["status"] == "blocked"
    assert dataset_repository.read_structured_table(_DATASET, "sample_assay")[1]["revision"] == 2


def test_missing_unknown_and_mixed_table_selections_are_blocked(workspace):
    _write(workspace, "sample_assay", _SAMPLES)
    for ids in ([], ["sample_assay:missing"], [_SAMPLES[0]["row_id"], "hole_record:ZK"], ["unknown:ZK"]):
        assert _direct(action="quarantine", row_ids=ids)["status"] == "blocked"
    assert _direct(action="patch", table_name="geology_interval")["status"] == "blocked"
    assert not confirmation_repository._CONFIRMATIONS_DIR.exists()


def test_stale_flat_and_revision_sources_are_rejected_without_writes(workspace):
    _write(workspace, "sample_assay", _SAMPLES)
    flat = _direct(action="patch")
    changed = [{**row, "Au": "0.3"} for row in _SAMPLES]
    _write(workspace, "sample_assay", changed)
    assert _direct(action="patch", confirmation_id=flat["confirmation_id"])["status"] == "blocked"
    assert not (workspace / "sample_assay_revisions.json").exists()

    table, _ = dataset_repository.read_structured_table(_DATASET, "sample_assay")
    dataset_repository.save_table_revision(_DATASET, "sample_assay", table, 0, "baseline")
    first, stale = _direct(action="patch"), _direct(action="patch")
    assert _direct(action="patch", confirmation_id=first["confirmation_id"])["status"] == "applied"
    assert _direct(action="patch", confirmation_id=stale["confirmation_id"])["status"] == "blocked"
    assert dataset_repository.read_structured_table(_DATASET, "sample_assay")[1]["revision"] == 2


def test_quarantine_commit_failure_rolls_back_published_rows_and_can_retry(workspace, monkeypatch):
    _write(workspace, "sample_assay", _SAMPLES)
    preview = _direct(action="quarantine", row_ids=[_SAMPLES[0]["row_id"]])
    original_write = dataset_repository._atomic_write_text

    def fail_pointer(path, content):
        if path == workspace / "sample_assay_revisions.json":
            raise OSError("simulated source pointer failure")
        return original_write(path, content)

    cid = preview["confirmation_id"]
    with monkeypatch.context() as fault:
        fault.setattr(dataset_repository, "_atomic_write_text", fail_pointer)
        assert _direct(action="quarantine", confirmation_id=cid)["status"] == "failed"
    assert not list(dataset_repository._DATASETS_DIR.glob("quarantined_*"))
    assert not list((workspace / "sample_assay").glob("r*.csv"))
    assert not confirmation_repository.load_confirmation(cid).consumed
    assert _direct(action="quarantine", confirmation_id=cid)["status"] == "quarantined"


def test_concurrent_confirmation_commits_only_once(workspace):
    _write(workspace, "sample_assay", _SAMPLES)
    preview = _direct(action="patch")
    confirmation_id = preview["confirmation_id"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: _direct(action="patch", confirmation_id=confirmation_id), range(2)))
    assert {result["status"] for result in results} == {"applied", "blocked"}
    assert dataset_repository.read_structured_table(_DATASET, "sample_assay")[1]["revision"] == 2


def test_reupload_only_clears_active_references(call_tool):
    state, result = call_tool("run_quality_repair", {"action": "reupload", "dataset_id": _DATASET, "reason": "源记录待更新"})
    assert result["status"] == "reupload_pending"
    assert state["active_dataset_id"] is None and state["active_dataset_version"] is None


def test_public_request_schema_matches_agent_visible_contract_and_accepts_overrides(call_tool):
    schema = json.loads((Path(__file__).resolve().parents[1] / "contract.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    runtime_schema = run_quality_repair.tool_call_schema.model_json_schema()
    assert set(schema["properties"]) == set(runtime_schema["properties"])
    args = {"action": "patch", "dataset_id": _DATASET, "table_name": "sample_assay"}
    Draft202012Validator(schema).validate(args)
    assert call_tool("run_quality_repair", args)[1]["status"] == "blocked"


@pytest.mark.parametrize("error", [PermissionError("read denied"), TimeoutError("read timed out")])
def test_unavailable_source_fails_without_creating_confirmation(workspace, monkeypatch, error):
    def failed_read(*args):
        raise error

    monkeypatch.setattr(adapter, "read_structured_table", failed_read)
    assert _direct(action="patch")["status"] == "failed"
    assert not confirmation_repository._CONFIRMATIONS_DIR.exists()
