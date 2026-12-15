"""Validate the chart service against scoped repositories and real borehole uploads."""

import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from xml.etree.ElementTree import fromstring

import pandas as pd
import pytest
from jsonschema import Draft202012Validator

from app.ddprocessing.repositories.dataset_repository import register_structured_dataset
from app.ddprocessing.schemas.borehole_column import BoreholeColumn, BoreholeColumnRequest
from app.ddprocessing.schemas.structured_tables import FIXED_SCHEMAS, SAMPLE_ASSAY_BASE_FIELDS
from app.ddprocessing.tools.borehole_column.adapter import run
from app.ddprocessing.tools.borehole_column.core_geology_layout import fit_geology_rows
from app.ddprocessing.tools.ingestion.adapter import run as ingest
from app.ddprocessing.tools.quality_repair.adapter import run as repair
from app.ddprocessing.tools.runtime import ToolContext

_ROOT = Path(__file__).resolve().parents[6]
_SVG = {"s": "http://www.w3.org/2000/svg"}


@pytest.fixture
def scoped(tmp_path):
    return ToolContext(storage_dir=tmp_path / "data", conversation_id="borehole-column")


def _registered(scoped, *, legacy=False, extra_tables=None):
    collar = pd.DataFrame([{"hole_id": "ZK01", "total_depth": 12, "row_id": "hole_record:ZK01"}])
    tables = {"hole_record": collar, **(extra_tables or {})}
    if legacy:
        # The compatibility writer chooses a primary among the established table names.
        for name in ("sample_assay", "geology_interval"):
            tables.setdefault(name, pd.DataFrame(columns=SAMPLE_ASSAY_BASE_FIELDS if name == "sample_assay" else FIXED_SCHEMAS[name]))
    with scoped.storage():
        dataset_id = register_structured_dataset(tables, {}, retain_legacy_files=False)
    if legacy:
        base = scoped.storage_dir / "datasets" / dataset_id / "tables"
        for name in tables:
            (base / f"{name}_revisions.json").unlink()
            (base / name / "r1.csv").rename(base / f"{name}.csv")
    return replace(scoped, active_dataset_id=dataset_id)


def _artifact(context, result):
    path = context.storage_dir / result["artifact"]["path"]
    assert sha256(path.read_bytes()).hexdigest() == result["artifact"]["sha256"]
    return path


def test_real_zk3002_sources_svg_json_and_repair_lineage(scoped, tmp_path):
    uploads = tmp_path / "inputs"
    uploads.mkdir()
    files = list((_ROOT / "test_data").glob("ZK3002*.docx"))
    assert len(files) == 3
    for file in files:
        shutil.copy2(file, uploads)
    context = replace(scoped, uploads_dir=uploads)
    intake = ingest(context, [file.name for file in files]).payload
    context = replace(context, active_dataset_id=intake["dataset_id"])
    result = run(context, "ZK3002")
    assert result["status"] == "completed"
    assert result["coverage"] == {"geology_interval": 21, "sample_assay": 389, "survey_record": 11, "hole_structure": 4}
    assert result["summary"] == {"total_depth": 531.35, "plot_depth": 531.35}

    tree = fromstring(_artifact(context, result).read_bytes())
    assert tree.tag == "{http://www.w3.org/2000/svg}svg"
    assert json.loads(tree.findtext("s:metadata", namespaces=_SVG))["sources"] == result["sources"]
    assert len(tree.findall(".//s:g[@data-track='sample_assay']/s:g[@data-row-id]", _SVG)) == 389
    descriptions = {
        row.attrib["data-row-id"]: "".join("".join(row.find("s:g[@data-role='geology_description']", _SVG).itertext()).split())
        for row in tree.findall(".//s:g[@data-track='geology_interval']/s:g[@data-row-id]", _SVG)
    }
    assert len(descriptions) == 21
    for row in result["data"]["geology_interval"]:
        assert "".join((row["description"] or "").split()) in descriptions[row["row_id"]]
    for name, source in result["sources"].items():
        path = context.storage_dir / "datasets" / context.active_dataset_id / "tables" / name / "r1.csv"
        assert source["revision"] == 1 and source["sha256"] == sha256(path.read_bytes()).hexdigest()

    preview = repair(context, "patch").payload
    token = preview["confirmation_id"]
    changed = repair(replace(context, approved_confirmation_id=token), "patch", confirmation_id=token).payload
    assert changed["new_revision"] == 2
    newer = run(context, "ZK3002", elements=["Cu", "Au"], output_format="json")
    content = json.loads(_artifact(context, newer).read_text())
    assert content["data"] == newer["data"] and content["diagnostics"] == newer["diagnostics"]
    assert BoreholeColumn.model_validate({**content["data"], "diagnostics": content["diagnostics"]}).elements == ["Cu", "Au"]
    assert content["schema_version"] == 1
    assert content["data"]["elements"] == ["Cu", "Au"]
    assert newer["sources"]["sample_assay"]["revision"] == 2
    assert newer["sources"]["sample_assay"]["sha256"] == changed["new_artifact_hash"]
    assert newer["sources"]["geology_interval"] == result["sources"]["geology_interval"]


def test_partial_missing_tracks_isolation_and_legacy_flat_sources(scoped):
    context = _registered(scoped, legacy=True)
    result = run(context, "ZK01", elements=["Au"])
    assert result["status"] == "partial"
    assert result["sources"]["hole_record"]["revision"] is None
    assert len(result["sources"]["hole_record"]["sha256"]) == 64
    assert result["sources"]["survey_record"]["status"] == "missing"
    assert result["data"]["geology_interval"] == []
    assert result["unavailable_fields"] == ["core_angle", "depth_check", "engineering_signatures"]
    tree = fromstring(_artifact(context, result).read_bytes())
    assert "缺少标准表" in "".join(tree.itertext())
    assert run(replace(context, storage_dir=context.storage_dir.parent / "other"), "ZK01")["error_code"] == "COLUMN_COLLAR_MISSING"
    assert run(context, "NO_SUCH_HOLE")["error_code"] == "COLUMN_HOLE_NOT_FOUND"
    assert run(context, "ZK01", dataset_id="../elsewhere")["error_code"] == "COLUMN_INVALID_REQUEST"


def test_corrupt_pointer_and_io_failure_return_no_artifact(scoped, monkeypatch):
    context = _registered(scoped, extra_tables={"geology_interval": pd.DataFrame(columns=FIXED_SCHEMAS["geology_interval"])})
    with monkeypatch.context() as scoped_patch:
        def deny_replace(*args):
            raise PermissionError("simulated output denial")

        scoped_patch.setattr(Path, "replace", deny_replace)
        assert run(context, "ZK01", output_format="json")["error_code"] == "COLUMN_ARTIFACT_FAILED"
    assert not list((context.storage_dir / "artifacts").iterdir())
    path = context.storage_dir / "datasets" / context.active_dataset_id / "tables/geology_interval_revisions.json"
    path.write_text("{", encoding="utf-8")
    result = run(context, "ZK01")
    assert result["error_code"] == "COLUMN_SOURCE_READ_FAILED"
    assert result["table"] == "geology_interval" and "artifact" not in result


def test_untrusted_text_is_escaped_and_intervals_have_independent_svg_geometry(scoped):
    marker = '<script onload="unsafe()">execute</script>'
    geology = pd.DataFrame([{"hole_id": "ZK01", "row_id": "layer:1", "layer_no": 1, "rock_name": "灰岩", "description": marker, "from_depth": 0, "to_depth": 4}])
    samples = pd.DataFrame([{"hole_id": "ZK01", "row_id": "sample:1", "sample_no": marker, "from_depth": 3, "to_depth": 5, "Au": "<0.10"}])
    context = _registered(scoped, extra_tables={"geology_interval": geology, "sample_assay": samples})
    result = run(context, "ZK01")
    tree = fromstring(_artifact(context, result).read_bytes())
    assert marker in "".join(tree.itertext()) and "<0.10" in "".join(tree.itertext())
    assert not any(node.tag.endswith("script") or any(k.startswith("on") for k in node.attrib) for node in tree.iter())
    ids = {node.get("id") for node in tree.iter() if node.get("id")}
    links = [value for node in tree.iter() for key, value in node.attrib.items() if key.endswith("href")]
    assert links and all(link.startswith("#rock-") and link[1:] in ids for link in links)
    layer = tree.find(".//s:g[@data-row-id='layer:1']/s:rect", _SVG)
    sample = tree.find(".//s:g[@data-row-id='sample:1']/s:rect", _SVG)
    assert float(layer.attrib["y"]) + .75 * float(layer.attrib["height"]) == pytest.approx(float(sample.attrib["y"]))
    assert float(sample.attrib["height"]) * 2 == pytest.approx(float(layer.attrib["height"]))


def test_engineering_sheet_has_print_scale_grouped_columns_and_sourced_footer(scoped):
    description = "浅灰绿色粉砂岩，夹薄层泥质条带。" * 30
    tables = {
        "geology_interval": pd.DataFrame([
            {"hole_id": "ZK01", "row_id": "g1", "layer_no": "1", "rock_name": "泥岩",
             "description": description, "from_depth": 0, "to_depth": 1.5, "thickness": 1.5},
        ]),
        "sample_assay": pd.DataFrame([
            {"hole_id": "ZK01", "row_id": "s1", "sample_no": "ZK01-001", "from_depth": 0, "to_depth": 1.5, "Au": "<0.10"},
        ]),
        "survey_record": pd.DataFrame([
            {"hole_id": "ZK01", "row_id": "d1", "from_depth": 0, "to_depth": 12, "inclination": 78.25, "azimuth": 135.25},
        ]),
    }
    context = _registered(scoped, extra_tables=tables)
    result = run(context, "ZK01")
    tree = fromstring(_artifact(context, result).read_bytes())
    plot_metadata = json.loads(tree.findtext("s:metadata", namespaces=_SVG))["drawing_layout"]
    assert plot_metadata["depth_scale"] == "1:200"
    view_width, view_height = map(float, tree.attrib["viewBox"].split()[2:])
    unit_mm = float(tree.attrib["width"].removesuffix("mm")) / view_width
    assert float(tree.attrib["height"].removesuffix("mm")) / view_height == pytest.approx(unit_mm)
    layer = tree.find(".//s:g[@data-row-id='g1']/s:rect", _SVG)
    assert float(layer.attrib["height"]) * unit_mm == pytest.approx(7.5)
    row = tree.find(".//s:g[@data-row-id='g1']", _SVG)
    description_group = row.find("s:g[@data-role='geology_description']", _SVG)
    assert not any(line.text.startswith(("。", "，")) for line in description_group.findall("s:text", _SVG))
    layer_fields = row.find("s:rect[@data-role='layer_fields']", _SVG)
    desc_box = description_group.find("s:rect", _SVG)
    assert "".join(description_group.itertext()).endswith(description)
    assert (layer_fields.attrib["y"], layer_fields.attrib["height"]) == (desc_box.attrib["y"], desc_box.attrib["height"])
    assert float(desc_box.attrib["height"]) > 12 * 5 / unit_mm
    sample = tree.find(".//s:g[@data-row-id='s1']/s:rect", _SVG)
    assert sample.attrib["y"] == layer.attrib["y"] and sample.attrib["height"] == layer.attrib["height"]
    assert "续表" not in "".join(tree.itertext())
    connectors = tree.findall(".//s:line[@data-role='layer_boundary_connector']", _SVG)
    rock_end = float(layer.attrib["y"]) + float(layer.attrib["height"])
    display_end = float(desc_box.attrib["y"]) + float(desc_box.attrib["height"])
    assert any(line.attrib["data-side"] == "left" and float(line.attrib["y1"]) == display_end
               and float(line.attrib["y2"]) == rock_end for line in connectors)
    assert any(line.attrib["data-side"] == "right" and float(line.attrib["y1"]) == rock_end
               and float(line.attrib["y2"]) == display_end for line in connectors)

    audit_header = tree.find("s:g[@data-header='sample_assay']", _SVG)
    assert {"采样情况", "分析结果", "样品号", "Au"}.issubset(set(audit_header.itertext()))
    assert {"ZK01-001", "<0.10"}.issubset(set(tree.itertext()))
    assert tree.find("s:g[@data-header='hydrology_and_remarks']", _SVG) is not None
    survey = tree.find("s:g[@data-section='survey_record']", _SVG)
    assert {"78.25", "135.25"}.issubset(set(survey.itertext()))
    assert not tree.findall(".//s:svg", _SVG)
    correction = tree.find("s:g[@data-section='depth_check']", _SVG)
    assert set(correction.itertext()) == {"孔深校正结果表", "记录孔深 (m)", "校测孔深 (m)", "误差 (m)", "误差率 (%)"}
    assert tree.find("s:g[@data-section='title_block']", _SVG) is not None


def test_geology_display_rows_share_moved_boundaries_and_preserve_source_gaps():
    fits = [(105, 150, 22), (160, 200, 22)]
    assert fit_geology_rows(fits, 100, 210) == [(105, 150), (160, 200)]

    adjacent = [(100, 140, 22), (140, 142, 38), (142, 200, 22)]
    first, thin, third = fit_geology_rows(adjacent, 100, 200)
    assert first[0] == 100 and third[1] == 200
    assert first[1] == thin[0] < 140 < thin[1] == third[0]
    assert thin[1] - thin[0] == pytest.approx(38)
    assert first[1] - first[0] >= 22 and third[1] - third[0] >= 22


def test_schema_and_concurrent_artifacts_match_request(scoped):
    schema = Draft202012Validator(json.loads((Path(__file__).parents[1] / "contract.schema.json").read_text()))
    valid = {"hole_id": "ZK01", "elements": ["Au", "Cu"], "output_format": "json"}
    schema.validate(valid)
    assert BoreholeColumnRequest.model_validate(valid).elements == ["Au", "Cu"]
    assert not schema.is_valid({**valid, "elements": ["Au", "Au"]})
    assert not schema.is_valid({**valid, "output_format": "png"})
    assert not schema.is_valid({"hole_id": " "})
    assert run(scoped, "ZK01")["error_code"] == "COLUMN_DATASET_REQUIRED"
    context = _registered(scoped)
    with ThreadPoolExecutor(max_workers=2) as workers:
        first, second = list(workers.map(lambda _: run(context, **valid), range(2)))
    assert first["artifact"]["path"] != second["artifact"]["path"]
    assert _artifact(context, first).read_bytes() == _artifact(context, second).read_bytes()


def test_skill_contract_resolves_the_configured_deerflow_tool_and_artifact(tmp_path, monkeypatch):
    import yaml
    from langchain_core.messages import AIMessage
    from langgraph.graph import END, START, StateGraph
    from langgraph.prebuilt import ToolNode

    from ddprocessing_agent.state import DDProcessingState
    from deerflow.config.app_config import AppConfig
    from deerflow.skills.storage.local_skill_storage import LocalSkillStorage
    from deerflow.skills.validation import _validate_skill_frontmatter
    from deerflow.tools import get_available_tools

    skill_dir = _ROOT / "skills/custom/ddprocessing/borehole-column"
    is_valid, failure, _ = _validate_skill_frontmatter(skill_dir)
    assert is_valid, failure
    skill = next(s for s in LocalSkillStorage(host_path=str(_ROOT / "skills")).load_skills(enabled_only=True) if s.name == "borehole-column")
    assert skill.skill_file == skill_dir / "SKILL.md"
    spec = yaml.safe_load((skill_dir / "skill.spec.yaml").read_text())
    registry = yaml.safe_load((Path(__file__).parents[1] / "registry.record.yaml").read_text())
    assert spec["tool_dependencies"][0]["tool_id"] == registry["tool_id"]
    assert not spec["resources"]["scripts"]
    instruction = skill.skill_file.read_text()
    assert registry["tool_id"].split(".")[-1] in instruction
    assert "Tool 缺失" in instruction and "只作为图件数据" in instruction

    config = AppConfig.model_validate({
        "sandbox": {"use": "deerflow.sandbox.local:LocalSandboxProvider"},
        "tool_groups": [{"name": "ddprocessing"}],
        "tools": [{
            "name": "run_borehole_column", "group": "ddprocessing",
            "use": "app.ddprocessing.tools.borehole_column.binding:run_borehole_column",
        }],
    })
    tools = get_available_tools(groups=["ddprocessing"], include_mcp=False, app_config=config)
    bound = next(tool for tool in tools if tool.name == "run_borehole_column")
    assert set(bound.tool_call_schema.model_json_schema()["properties"]) == {"hole_id", "dataset_id", "elements", "output_format"}

    monkeypatch.chdir(tmp_path)
    collar = pd.DataFrame([{"hole_id": "ZK01", "total_depth": 10, "row_id": "hole_record:ZK01"}])
    dataset_id = register_structured_dataset({"hole_record": collar}, {})
    runner = StateGraph(DDProcessingState)
    runner.add_node("tools", ToolNode([bound], handle_tool_errors=False))
    runner.add_edge(START, "tools")
    runner.add_edge("tools", END)
    output_dir = tmp_path / "outputs"
    arguments = {"hole_id": "ZK01", "output_format": "svg"}
    state = runner.compile().invoke({
        "active_dataset_id": dataset_id, "thread_data": {"outputs_path": str(output_dir)},
        "messages": [AIMessage(content="", tool_calls=[{"name": bound.name, "args": arguments, "id": "column", "type": "tool_call"}])],
    })
    response = json.loads(state["messages"][-1].content)
    path = response["artifact"]["path"]
    assert response["status"] == "partial" and "data" not in response
    assert path.startswith("/mnt/user-data/outputs/") and path in state["artifacts"]
    assert (output_dir / Path(path).name).is_file()
