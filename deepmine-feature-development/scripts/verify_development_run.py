#!/usr/bin/env python3
"""Verify DeepMine Feature Development execution state and optional V1.2+ gates."""
from __future__ import annotations

import argparse
import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required", file=sys.stderr)
    raise SystemExit(2)

from manifest_contract import MANIFEST_VERSION, semantic_digest

FINAL_TASK_STATUSES = {"done", "skipped_reuse"}
ALLOWED_TASK_STATUSES = FINAL_TASK_STATUSES | {"pending", "in_progress", "blocked", "failed"}
FINAL_ELEMENT_STATUSES = {"resolved", "not_applicable"}
FINAL_RESULTS = {"PASS", "PASS_WITH_CONDITIONS", "BLOCKED", "FAIL"}
LAYERS = {"operator", "tool", "skill"}
CRITERION_RESULTS = {"PASS", "PASS_WITH_CONDITIONS", "BLOCKED", "FAIL", "not_run", "pending"}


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


def run_command(command: list[str], cwd: Path) -> tuple[int, str]:
    proc = subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return proc.returncode, proc.stdout


def by_id(items: list[Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("id")): item
        for item in items
        if isinstance(item, dict) and item.get("id")
    }


def verify_checked_files(run: dict[str, Any], repo: Path, errors: list[str]) -> None:
    for item in ((run.get("control_system") or {}).get("checked_files") or []):
        if not isinstance(item, dict):
            errors.append("control_system.checked_files contains non-mapping entry")
            continue
        rel = item.get("path")
        expected = item.get("expected_digest")
        if not rel or not expected:
            errors.append("control_system.checked_files entry lacks path/expected_digest")
            continue
        path = repo / str(rel)
        if not path.is_file():
            errors.append(f"pinned control file missing: {rel}")
            continue
        current = file_sha256(path)
        if current != expected:
            errors.append(f"pinned control file drift: {rel}")




def load_legal_decisions(manifest: dict[str, Any], repo: Path, errors: list[str]) -> dict[str, set[str]]:
    record = (((manifest.get("standards_baseline") or {}).get("shared") or {}).get("decision_contract") or {})
    rel = record.get("path")
    if not rel:
        errors.append("Frozen Manifest lacks Shared decision-contract path")
        return {}
    path = repo / str(rel)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"Cannot parse Shared decision contract: {exc}")
        return {}
    layers = (data or {}).get("layer_decisions") if isinstance(data, dict) else None
    if not isinstance(layers, dict):
        errors.append("Shared decision contract lacks layer_decisions")
        return {}
    return {str(layer): {str(value) for value in values or []} for layer, values in layers.items()}

def parse_gate_json(output: str) -> dict[str, Any] | None:
    try:
        value = json.loads(output)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify DeepMine development_run.yaml")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--run", required=True, dest="run_file")
    parser.add_argument("--repo", required=True)
    parser.add_argument("--control-root", help="control-system root; defaults to --repo")
    parser.add_argument("--run-control-gates", action="store_true")
    parser.add_argument("--gate", choices=["automated", "complete"], default="automated")
    parser.add_argument("--project-test", action="append", default=[], help="repeatable project test command; parsed without shell")
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    run_path = Path(args.run_file).resolve()
    repo = Path(args.repo).resolve()
    control_root = Path(args.control_root).resolve() if args.control_root else repo
    if not manifest_path.is_file() or not run_path.is_file() or not repo.is_dir() or not control_root.is_dir():
        print("ERROR: manifest, run, repo or control-root not found", file=sys.stderr)
        return 2

    try:
        manifest = load_yaml(manifest_path)
        run = load_yaml(run_path)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    errors: list[str] = []
    warnings: list[str] = []
    if str(manifest.get("manifest_version")) != MANIFEST_VERSION:
        errors.append(f"Manifest version must be {MANIFEST_VERSION}")
    handoff = manifest.get("handoff") or {}
    if handoff.get("design_digest") != semantic_digest(manifest):
        errors.append("Manifest semantic design_digest mismatch")
    run_manifest = run.get("manifest") or {}
    if run_manifest.get("file_sha256") != file_sha256(manifest_path):
        errors.append("Manifest file changed after run initialization")
    if run_manifest.get("design_digest") != handoff.get("design_digest"):
        errors.append("Run design_digest does not match Frozen Manifest")
    if run_manifest.get("manifest_version") != manifest.get("manifest_version"):
        errors.append("Run manifest_version does not match")

    verify_checked_files(run, repo, errors)
    legal_decisions = load_legal_decisions(manifest, repo, errors)

    manifest_elements = {
        (layer, str(item.get("name")))
        for layer in LAYERS
        for item in (manifest.get(f"{layer}s") or [])
        if isinstance(item, dict) and item.get("name")
    }
    run_elements = {
        (str(item.get("layer")), str(item.get("manifest_ref"))): item
        for item in (run.get("elements") or [])
        if isinstance(item, dict) and item.get("layer") and item.get("manifest_ref")
    }
    for key in sorted(manifest_elements):
        item = run_elements.get(key)
        if not item:
            errors.append(f"Run missing Manifest element: {key[0]} {key[1]}")
            continue
        status = item.get("status")
        if status in FINAL_ELEMENT_STATUSES:
            decision = item.get("standard_decision")
            if not decision:
                errors.append(f"Resolved element {key[0]} {key[1]} lacks standard_decision")
            elif decision not in legal_decisions.get(key[0], set()):
                errors.append(f"Resolved element {key[0]} {key[1]} has illegal standard_decision: {decision}")
            if not item.get("evidence"):
                errors.append(f"Resolved element {key[0]} {key[1]} lacks evidence")
        else:
            warnings.append(f"Manifest element unresolved: {key[0]} {key[1]} ({status})")

    manifest_tasks = manifest.get("development_tasks") or []
    manifest_by_id = by_id(manifest_tasks)
    run_by_id = by_id(run.get("tasks") or [])
    missing = sorted(set(manifest_by_id) - set(run_by_id))
    extra = sorted(set(run_by_id) - set(manifest_by_id))
    if missing:
        errors.append(f"Run missing Manifest tasks: {missing}")
    if extra:
        warnings.append(f"Run contains extra tasks: {extra}")

    for task_id in sorted(set(manifest_by_id) & set(run_by_id)):
        manifest_task = manifest_by_id[task_id]
        task = run_by_id[task_id]
        if task.get("layer") != manifest_task.get("layer"):
            errors.append(f"Task {task_id} layer changed from Manifest")
        if task.get("depends_on") != [str(item) for item in (manifest_task.get("depends_on") or [])]:
            errors.append(f"Task {task_id} dependencies changed from Manifest")
        status = task.get("status")
        if status not in ALLOWED_TASK_STATUSES:
            errors.append(f"Task {task_id} has invalid status: {status!r}")
            continue
        if status in FINAL_TASK_STATUSES:
            incomplete_dependencies = [
                dep for dep in task.get("depends_on") or []
                if (run_by_id.get(str(dep)) or {}).get("status") not in FINAL_TASK_STATUSES
            ]
            if incomplete_dependencies:
                errors.append(f"Task {task_id} is final before dependencies: {incomplete_dependencies}")
            if not task.get("execution_route"):
                errors.append(f"Task {task_id} is {status} but lacks execution_route")
            if task.get("layer") in LAYERS:
                decision = task.get("standard_decision")
                if not decision:
                    errors.append(f"Layer task {task_id} is {status} but lacks standard_decision")
                elif decision not in legal_decisions.get(str(task.get("layer")), set()):
                    errors.append(f"Layer task {task_id} has illegal standard_decision: {decision}")
                if status == "skipped_reuse" and decision != "reuse":
                    errors.append(f"Task {task_id} uses skipped_reuse but decision is {decision!r}")
            if not task.get("evidence"):
                errors.append(f"Task {task_id} is {status} but lacks evidence")
        else:
            warnings.append(f"Task {task_id} incomplete: {status}")

    deviations = run.get("deviations") or []
    for deviation in deviations:
        if not isinstance(deviation, dict):
            errors.append("deviations contains non-mapping entry")
            continue
        if deviation.get("type") in {"feature-contract", "governance-exception"} and not deviation.get("resolved"):
            errors.append(f"Unresolved {deviation.get('type')} deviation: {deviation.get('item') or deviation.get('id')}")

    expected_criteria = (manifest.get("decomposition") or {}).get("success_criteria") or []
    actual_criteria = ((run.get("feature_verification") or {}).get("success_criteria") or [])
    if len(actual_criteria) != len(expected_criteria):
        errors.append("feature_verification.success_criteria count does not match Manifest")
    for index, expected in enumerate(expected_criteria):
        if index >= len(actual_criteria) or not isinstance(actual_criteria[index], dict):
            continue
        item = actual_criteria[index]
        if item.get("criterion") != expected:
            errors.append(f"success criterion {index + 1} changed from Manifest")
        if item.get("result") not in CRITERION_RESULTS:
            errors.append(f"success criterion {index + 1} has invalid result: {item.get('result')!r}")
        if item.get("result") in {"PASS", "PASS_WITH_CONDITIONS"} and not item.get("evidence"):
            errors.append(f"success criterion {index + 1} passed without evidence")

    if args.run_control_gates:
        command = [
            sys.executable,
            "scripts/deepmine_check.py",
            "--mode",
            "verify",
            "--gate",
            args.gate,
            "--format",
            "json",
        ]
        return_code, output = run_command(command, control_root)
        gate_result = parse_gate_json(output)
        if not gate_result:
            errors.append(f"Control gate did not return JSON:\n{output[-2000:]}")
        else:
            observed = gate_result.get("result")
            print(f"[GATE] {args.gate}: {observed} (rc={return_code})")
            if args.gate == "complete" and observed != "PASS":
                errors.append(f"Complete gate requires PASS, got {observed}")
            elif args.gate == "automated" and observed not in {"PASS", "PASS_WITH_CONDITIONS"}:
                errors.append(f"Automated gate failed: {observed}")
            expected_rc_ok = return_code == 0 if observed == "PASS" else return_code in {0, 2} if observed == "PASS_WITH_CONDITIONS" else False
            if not expected_rc_ok:
                errors.append(f"Control gate exit/result mismatch: rc={return_code}, result={observed}")

    for raw_command in args.project_test:
        command = shlex.split(raw_command)
        if not command:
            errors.append("Empty --project-test command")
            continue
        return_code, output = run_command(command, repo)
        if return_code:
            errors.append(f"Project test failed ({return_code}): {raw_command}\n{output[-2000:]}")
        else:
            print(f"[PASS] project test: {raw_command}")

    run_result = run.get("result")
    if run_result not in FINAL_RESULTS | {"IN_PROGRESS"}:
        errors.append(f"Invalid run result: {run_result!r}")
    if run_result in {"PASS", "PASS_WITH_CONDITIONS"}:
        incomplete_tasks = [task_id for task_id in manifest_by_id if (run_by_id.get(task_id) or {}).get("status") not in FINAL_TASK_STATUSES]
        unresolved_elements = [
            f"{layer}:{name}" for layer, name in manifest_elements
            if (run_elements.get((layer, name)) or {}).get("status") not in FINAL_ELEMENT_STATUSES
        ]
        if incomplete_tasks:
            errors.append(f"Run result {run_result} but tasks incomplete: {sorted(incomplete_tasks)}")
        if unresolved_elements:
            errors.append(f"Run result {run_result} but elements unresolved: {sorted(unresolved_elements)}")
        verification_result = (run.get("feature_verification") or {}).get("result")
        if verification_result not in {"PASS", "PASS_WITH_CONDITIONS"}:
            errors.append(f"Run result {run_result} but feature_verification.result={verification_result!r}")
        if any(item.get("result") not in {"PASS", "PASS_WITH_CONDITIONS"} for item in actual_criteria if isinstance(item, dict)):
            errors.append(f"Run result {run_result} but not all success criteria passed")

    for warning in warnings:
        print(f"[WARN] {warning}")
    for error in errors:
        print(f"[ERROR] {error}")
    print(f"Result: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
