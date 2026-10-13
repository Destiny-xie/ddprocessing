#!/usr/bin/env python3
"""Initialize a DeepMine development run from Frozen FeatureManifest v2.2.

This is a handoff gate, not a replacement for the FeatureManifest validator or layer checkers.
It verifies immutable design identity, structured approval, control/adoption digests and task DAG,
then creates mutable execution state.
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required", file=sys.stderr)
    raise SystemExit(2)

from manifest_contract import CONTRACT, MANIFEST_VERSION, semantic_digest

LAYERS = ("operator", "tool", "skill")
ALLOWED_MODES = {"new_feature", "refactor_existing"}
FINAL_CONFIRMATION_FAILURES = {"rejected", "request_information", "unresolved"}


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError(f"cannot parse YAML {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"YAML root must be mapping: {path}")
    return value


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


def git(args: list[str], repo: Path) -> str | None:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo), *args], stderr=subprocess.DEVNULL, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def involved_layers(tasks: list[dict[str, Any]]) -> set[str]:
    return {
        str(task.get("layer"))
        for task in tasks
        if isinstance(task, dict) and task.get("layer") in LAYERS
    }


def topological_order(tasks: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    ids: list[str] = []
    dependencies: dict[str, set[str]] = {}
    for index, task in enumerate(tasks):
        if not isinstance(task, dict):
            errors.append(f"development_tasks[{index}] must be mapping")
            continue
        task_id = str(task.get("id") or "").strip()
        if not task_id:
            errors.append(f"development_tasks[{index}] missing id")
            continue
        if task_id in dependencies:
            errors.append(f"duplicate development task id: {task_id}")
            continue
        if "status" in task:
            errors.append(f"task {task_id} contains execution status; v2.2 stores status only in development_run.yaml")
        raw = task.get("depends_on") or []
        if isinstance(raw, str):
            raw = [raw]
        ids.append(task_id)
        dependencies[task_id] = {str(item) for item in raw}

    all_ids = set(ids)
    for task_id, deps in dependencies.items():
        missing = sorted(deps - all_ids)
        if missing:
            errors.append(f"task {task_id} depends on missing tasks: {missing}")
    if errors:
        return [], errors

    indegree = {task_id: len(dependencies[task_id]) for task_id in ids}
    dependents = {task_id: [] for task_id in ids}
    for task_id, deps in dependencies.items():
        for dep in deps:
            dependents[dep].append(task_id)
    queue = [task_id for task_id in ids if indegree[task_id] == 0]
    order: list[str] = []
    while queue:
        current = queue.pop(0)
        order.append(current)
        for nxt in dependents[current]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
    if len(order) != len(ids):
        return [], ["development_tasks contains dependency cycle"]
    return order, []


def verify_record(repo: Path, record: Any, label: str, errors: list[str], checked: list[dict[str, str]]) -> None:
    if not isinstance(record, dict) or not record.get("path") or not record.get("digest"):
        errors.append(f"{label}: path/digest missing")
        return
    rel = str(record["path"])
    path = repo / rel
    if not path.is_file():
        errors.append(f"{label}: file missing: {rel}")
        return
    current = file_sha256(path)
    checked.append({"label": label, "path": rel, "expected_digest": str(record["digest"]), "current_digest": current})
    if current != record["digest"]:
        errors.append(f"{label}: digest drift")


def validate_decisions(manifest: dict[str, Any]) -> tuple[list[str], dict[str, dict[str, Any]]]:
    errors: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}
    for index, decision in enumerate(manifest.get("decisions") or []):
        if not isinstance(decision, dict):
            errors.append(f"decisions[{index}] must be mapping")
            continue
        decision_id = str(decision.get("id") or "")
        if not decision_id:
            errors.append(f"decisions[{index}] missing id")
            continue
        if decision_id in by_id:
            errors.append(f"duplicate decision id: {decision_id}")
        by_id[decision_id] = decision
        mode = decision.get("review_mode")
        confirmation = decision.get("confirmation") or {}
        status = confirmation.get("status")
        actor_type = confirmation.get("actor_type")
        if status in FINAL_CONFIRMATION_FAILURES:
            errors.append(f"decision {decision_id} confirmation is {status}")
        if mode == "AUTO" and not (status == "auto_recorded" and actor_type == "agent"):
            errors.append(f"decision {decision_id} AUTO lacks agent auto_recorded confirmation")
        if mode == "BLOCKING_HITL" and not (
            status == "approved"
            and actor_type == "human"
            and confirmation.get("actor")
            and confirmation.get("at")
        ):
            errors.append(f"decision {decision_id} BLOCKING_HITL lacks structured human approval")
    return errors, by_id


def validate_refactor_gates(manifest: dict[str, Any], decisions: dict[str, dict[str, Any]]) -> list[str]:
    decomposition = manifest.get("decomposition") or {}
    if decomposition.get("mode") != "refactor_existing":
        return []
    errors: list[str] = []
    gates = ((manifest.get("refactor") or {}).get("gates") or {})
    expected = {"business_intent": "BUSINESS_INTENT", "target_design": "TARGET_DESIGN"}
    for gate_name, stage in expected.items():
        gate = gates.get(gate_name) or {}
        if gate.get("status") != "approved":
            errors.append(f"refactor.gates.{gate_name} must be approved")
        refs = gate.get("decision_refs") or []
        if not refs:
            errors.append(f"refactor.gates.{gate_name} has no decision_refs")
        for ref in refs:
            decision = decisions.get(str(ref))
            if not decision:
                errors.append(f"refactor.gates.{gate_name} references missing decision {ref}")
                continue
            confirmation = decision.get("confirmation") or {}
            if decision.get("stage") != stage or decision.get("review_mode") != "BLOCKING_HITL":
                errors.append(f"decision {ref} does not satisfy {gate_name} stage/review contract")
            if not (
                confirmation.get("status") == "approved"
                and confirmation.get("actor_type") == "human"
                and confirmation.get("actor")
                and confirmation.get("at")
            ):
                errors.append(f"decision {ref} lacks human approval for {gate_name}")
    return errors


def validate_handoff(manifest: dict[str, Any], repo: Path, tasks: list[dict[str, Any]]) -> tuple[list[str], list[dict[str, str]]]:
    errors: list[str] = []
    checked: list[dict[str, str]] = []
    if str(manifest.get("manifest_version")) != MANIFEST_VERSION:
        errors.append(f"manifest_version must be {MANIFEST_VERSION}")
    decomposition = manifest.get("decomposition") or {}
    if not decomposition.get("name"):
        errors.append("decomposition.name is required")
    if decomposition.get("mode") not in ALLOWED_MODES:
        errors.append(f"decomposition.mode invalid: {decomposition.get('mode')!r}")
    if not isinstance(decomposition.get("success_criteria"), list):
        errors.append("decomposition.success_criteria must be list")

    handoff = manifest.get("handoff") or {}
    if handoff.get("contract") != CONTRACT:
        errors.append("handoff.contract mismatch")
    if handoff.get("state") != "frozen":
        errors.append(f"handoff.state must be frozen, got {handoff.get('state')!r}")
    for key in ("frozen_at", "frozen_by", "repository_commit", "design_digest"):
        if not handoff.get(key):
            errors.append(f"handoff.{key} is required")
    if handoff.get("deviation_policy") != "block_and_return_to_design":
        errors.append("handoff.deviation_policy must be block_and_return_to_design")
    if handoff.get("design_digest") != semantic_digest(manifest):
        errors.append("semantic design_digest mismatch")

    routed = involved_layers(tasks)
    control = handoff.get("control_system") or {}
    if routed and control.get("compatible") is not True:
        errors.append("handoff.control_system.compatible must be true")
    if routed and control.get("adoption_ready") is not True:
        errors.append("handoff.control_system.adoption_ready must be true")

    baseline = manifest.get("standards_baseline") or {}
    architecture = baseline.get("architecture") or {}
    verify_record(repo, {"path": architecture.get("path"), "digest": architecture.get("digest")}, "architecture", errors, checked)
    shared = baseline.get("shared") or {}
    if shared.get("status") != "found":
        errors.append("standards_baseline.shared.status must be found")
    for key in ("decision_contract", "enforcement", "meta_rules", "meta_load_map"):
        verify_record(repo, shared.get(key), f"shared.{key}", errors, checked)

    adoption = baseline.get("adoption") or {}
    adoption_layers = adoption.get("layers") or {}
    for layer in sorted(routed):
        layer_baseline = baseline.get(layer) or {}
        if layer_baseline.get("status") != "found":
            errors.append(f"standards_baseline.{layer}.status must be found")
        route = layer_baseline.get("route") or {}
        for key in ("rules", "load_map", "development_skill"):
            verify_record(repo, route.get(key), f"{layer}.route.{key}", errors, checked)
        adopted = adoption_layers.get(layer) or {}
        if adopted.get("status") != "ready" or adopted.get("sample_default") is True:
            errors.append(f"adoption.{layer} is not ready")
        verify_record(repo, adopted.get("config"), f"adoption.{layer}.config", errors, checked)
        roots = adopted.get("roots") or ([adopted.get("root")] if adopted.get("root") else [])
        if not roots:
            errors.append(f"adoption.{layer} has no configured root")
        for root in roots:
            if not (repo / str(root)).is_dir():
                errors.append(f"adoption.{layer} root missing: {root}")
    return errors, checked


def element_entries(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for layer in LAYERS:
        for item in manifest.get(f"{layer}s") or []:
            if not isinstance(item, dict) or not item.get("name"):
                continue
            entries.append({
                "layer": layer,
                "manifest_ref": str(item["name"]),
                "manifest_action": item.get("action"),
                "standard_decision": None,
                "target_id": None,
                "target_version": None,
                "target_paths": [],
                "reason": None,
                "evidence": [],
                "requires_approval": False,
                "status": "pending",
            })
    return entries


def task_entry(task: dict[str, Any]) -> dict[str, Any]:
    raw_dependencies = task.get("depends_on") or []
    if isinstance(raw_dependencies, str):
        raw_dependencies = [raw_dependencies]
    return {
        "id": str(task.get("id")),
        "layer": task.get("layer"),
        "task": task.get("task"),
        "manifest_ref": task.get("target") or task.get("name"),
        "depends_on": [str(item) for item in raw_dependencies],
        "status": "pending",
        "manifest_action": task.get("change_type"),
        "development_mode": task.get("development_mode"),
        "execution_route": None,
        "standard_decision": None,
        "target_id": None,
        "target_version": None,
        "target_paths": [],
        "changed_paths": [],
        "evidence": [],
        "approvals": [],
        "notes": None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize DeepMine Feature Development run")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    repo = Path(args.repo).resolve()
    output = Path(args.output).resolve()
    if not manifest_path.is_file() or not repo.is_dir():
        print("ERROR: manifest or repository not found", file=sys.stderr)
        return 2
    try:
        manifest = load_yaml(manifest_path)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    tasks = manifest.get("development_tasks") or []
    if not isinstance(tasks, list):
        print("ERROR: development_tasks must be list", file=sys.stderr)
        return 1
    order, dag_errors = topological_order(tasks)
    decision_errors, decisions = validate_decisions(manifest)
    handoff_errors, checked = validate_handoff(manifest, repo, tasks)
    errors = dag_errors + decision_errors + validate_refactor_gates(manifest, decisions) + handoff_errors
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"BLOCKED: {len(errors)} handoff error(s)", file=sys.stderr)
        return 1

    decomposition = manifest.get("decomposition") or {}
    handoff = manifest.get("handoff") or {}
    repository_status = git(["status", "--porcelain"], repo)
    dirty_paths = [line[3:] for line in (repository_status or "").splitlines() if len(line) > 3]
    success_criteria = [
        {"index": index + 1, "criterion": criterion, "result": "pending", "evidence": []}
        for index, criterion in enumerate(decomposition.get("success_criteria") or [])
    ]
    run = {
        "run_version": "1.1",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "feature": {
            "name": decomposition.get("name"),
            "mode": decomposition.get("mode"),
            "goal": decomposition.get("goal"),
            "success_criteria": decomposition.get("success_criteria") or [],
        },
        "manifest": {
            "path": str(manifest_path),
            "file_sha256": file_sha256(manifest_path),
            "design_digest": handoff.get("design_digest"),
            "manifest_version": manifest.get("manifest_version"),
        },
        "repository": {
            "path": str(repo),
            "baseline_commit": git(["rev-parse", "HEAD"], repo) or "not-a-git-repository",
            "baseline_dirty": bool(repository_status) if repository_status is not None else None,
            "baseline_dirty_paths": dirty_paths,
        },
        "control_system": {
            "family": (handoff.get("control_system") or {}).get("family"),
            "version": (handoff.get("control_system") or {}).get("version"),
            "checked_files": checked,
            "status": "pinned",
        },
        "elements": element_entries(manifest),
        "topological_order": order,
        "tasks": [task_entry(task) for task in tasks],
        "deviations": [],
        "feature_verification": {
            "success_criteria": success_criteria,
            "commands": [],
            "automated_gate": None,
            "complete_gate": None,
            "result": "pending",
        },
        "result": "IN_PROGRESS",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(yaml.safe_dump(run, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"OK: wrote {output}")
    print("Topological order:", " -> ".join(order) if order else "(none)")
    print(f"Pinned control files: {len(checked)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
