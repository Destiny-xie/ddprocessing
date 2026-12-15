"""Exercise the tool adapters with an in-process host and real drillhole uploads."""

import os
import shutil
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from zipfile import ZipFile

import pytest

from app.ddprocessing.repositories.dataset_repository import read_structured_table
from app.ddprocessing.tools.ingestion.adapter import run as ingest
from app.ddprocessing.tools.quality_check.adapter import run as full_qc
from app.ddprocessing.tools.quality_repair.adapter import run as repair
from app.ddprocessing.tools.runtime import ToolContext
from app.ddprocessing.tools.single_quality_check.adapter import run as selected_qc
from app.ddprocessing.tools.terminology_normalization.adapter import run as terminology

_REPO_ROOT = Path(__file__).resolve().parents[5]
_TEST_DATA = _REPO_ROOT / "test_data"


@pytest.fixture
def uploaded_bundle(tmp_path):
    uploads = tmp_path / "inputs"
    uploads.mkdir()
    samples = sorted(_TEST_DATA.glob("ZK3002*.docx"))
    assert len(samples) == 3
    for sample in samples:
        shutil.copy2(sample, uploads)
    return ToolContext(storage_dir=tmp_path / "data", uploads_dir=uploads, conversation_id="qc"), [path.name for path in samples]


def test_portable_real_docx_to_qc_repair_quarantine_and_recheck(uploaded_bundle):
    context, files = uploaded_bundle
    ingested = ingest(context, files)
    assert ingested.payload["status"] == "ready"
    assert ingested.payload["tables"]["sample_assay"] == 389
    context = replace(context, active_dataset_id=ingested.state_updates["active_dataset_id"])
    dataset = context.storage_dir / "datasets" / context.active_dataset_id
    assert not (dataset / "v1.csv").exists()
    assert len(list((dataset / "tables").glob("*/r1.csv"))) == 6

    term = terminology(context, "preview").payload
    term_id = term["confirmation_id"]
    assert terminology(context, "apply", confirmation_id=term_id).payload["status"] == "blocked"
    approved = replace(context, approved_confirmation_id=term_id)
    other_conversation = replace(approved, conversation_id="other")
    assert terminology(other_conversation, "apply", confirmation_id=term_id).payload["status"] == "blocked"
    assert terminology(approved, "apply", confirmation_id=term_id).payload["new_revision"] == 2
    assert terminology(approved, "apply", confirmation_id=term_id).payload["status"] == "blocked"

    report = full_qc(context)
    assert report["summary"]["total_issues"] == 14
    assert (context.storage_dir / "results" / f"{report['report_id']}.json").is_file()
    initial = selected_qc(context, ["sample_length"])
    assert initial["total_issues"] == 14
    rows = [row_id for issue in initial["results"]["sample_length"] for row_id in issue["source_rows"]["sample_assay"]]
    preview = repair(context, "patch", row_ids=rows).payload
    stale = repair(context, "patch").payload
    repair_id = preview["confirmation_id"]
    assert repair(context, "patch", confirmation_id=repair_id).payload["status"] == "blocked"
    assert repair(replace(approved, conversation_id="other", approved_confirmation_id=repair_id), "patch", confirmation_id=repair_id).payload["status"] == "blocked"
    assert not (dataset / "tables/sample_assay/r2.csv").exists()
    result = repair(replace(context, approved_confirmation_id=repair_id), "patch", confirmation_id=repair_id).payload
    assert result["applied_count"] == 14 and result["new_revision"] == 2
    stale_id = stale["confirmation_id"]
    assert repair(replace(context, approved_confirmation_id=stale_id), "patch", confirmation_id=stale_id).payload["status"] == "blocked"

    recheck = selected_qc(context, ["sample_length"])
    assert recheck["total_issues"] == 0
    assert recheck["rule_status"]["sample_length"]["sources"]["sample_assay"]["revision"] == 2

    quarantine = repair(context, "quarantine", row_ids=rows[:1]).payload
    isolation_id = quarantine["confirmation_id"]
    assert repair(context, "quarantine", confirmation_id=isolation_id).payload["status"] == "blocked"
    isolated = repair(replace(context, approved_confirmation_id=isolation_id), "quarantine", confirmation_id=isolation_id).payload
    assert isolated["status"] == "quarantined"
    assert isolated["clean_row_count"] == 388 and isolated["new_revision"] == 3
    with context.storage():
        table, revision = read_structured_table(isolated["quarantine_dataset_id"], "sample_assay")
    assert table["row_id"].tolist() == rows[:1] and revision["revision"] == 1
    assert selected_qc(replace(context, storage_dir=dataset / "other"), ["sample_length"])["status"] == "blocked"


def test_intake_only_reads_current_uploads_and_handles_nested_zip(uploaded_bundle, tmp_path):
    context, files = uploaded_bundle
    outside = tmp_path / files[0]
    shutil.copy2(context.uploads_dir / files[0], outside)
    link = context.uploads_dir / "outside.docx"
    link.symlink_to(outside)
    assert ingest(context, [f"../{outside.name}"]).payload["status"] == "error"
    assert ingest(context, [link.name]).payload["status"] == "error"
    assert not context.storage_dir.exists()

    archive_path = context.uploads_dir / "bundle.zip"
    with ZipFile(archive_path, "w") as archive:
        for name in files:
            archive.write(context.uploads_dir / name, f"nested/{name}")
    result = ingest(context, [archive_path.name]).payload
    assert result["tables"]["sample_assay"] == 389
    assert not (context.uploads_dir / "nested").exists()


def test_adapters_import_with_agent_frameworks_unavailable():
    source = """
import sys

class BlockFrameworkImports:
    def find_spec(self, name, path=None, target=None):
        if name.split('.')[0] in {'deerflow', 'langchain', 'langchain_core', 'langgraph'}:
            raise ModuleNotFoundError(name)

sys.meta_path.insert(0, BlockFrameworkImports())
from app.ddprocessing.tools.ingestion.adapter import run
from app.ddprocessing.tools.quality_check.adapter import run
from app.ddprocessing.tools.quality_repair.adapter import run
from app.ddprocessing.tools.single_quality_check.adapter import run
from app.ddprocessing.tools.terminology_normalization.adapter import run
"""
    subprocess.run([sys.executable, "-c", source], check=True, env={**os.environ, "PYTHONPATH": str(_REPO_ROOT / "backend")})


def test_legacy_toolnode_terminology_preserves_intake_state(uploaded_bundle, tmp_path, monkeypatch):
    import json

    from langchain_core.messages import AIMessage
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.prebuilt import ToolNode

    from app.ddprocessing.tools import run_data_ingestion, run_terminology_normalization
    from ddprocessing_agent.state import DDProcessingState

    context, files = uploaded_bundle
    monkeypatch.chdir(tmp_path)
    graph = StateGraph(DDProcessingState)
    graph.add_node("tools", ToolNode([run_data_ingestion, run_terminology_normalization], handle_tool_errors=False))
    graph.add_edge(START, "tools")
    graph.add_edge("tools", END)
    runner = graph.compile(checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "terminology"}}

    def call(name, args, call_id):
        message = AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id, "type": "tool_call"}])
        state = runner.invoke({"messages": [message]}, config=config)
        return state, json.loads(state["messages"][-1].content)

    state, intake = call("run_data_ingestion", {"file_paths": [str(context.uploads_dir / name) for name in files]}, "intake")
    preview_state, preview = call("run_terminology_normalization", {"action": "preview"}, "preview")
    assert state["active_dataset_id"] == intake["dataset_id"] == preview["dataset_id"]
    assert preview_state["pending_confirmation"]["confirmation_id"] == preview["confirmation_id"]
    state, applied = call("run_terminology_normalization", {"action": "apply", "confirmation_id": preview["confirmation_id"]}, "apply")
    assert applied["status"] == "applied" and applied["new_revision"] == 2
    assert state["active_dataset_version"] == 1 and state["pending_confirmation"] is None
