#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from status_model import aggregate_status, gate_exit_code  # noqa: E402


@dataclass(frozen=True)
class Component:
    name: str
    command: list[str]
    parser: Callable[[subprocess.CompletedProcess[str]], tuple[str, dict[str, Any]]]


def _status_from_returncode(result: subprocess.CompletedProcess[str]) -> tuple[str, dict[str, Any]]:
    status = "PASS" if result.returncode == 0 else "FAIL"
    return status, {"stdout": result.stdout, "stderr": result.stderr}


def _status_from_json(result: subprocess.CompletedProcess[str]) -> tuple[str, dict[str, Any]]:
    try:
        payload = json.loads(result.stdout)
    except Exception as exc:
        return "BLOCKED", {
            "error": f"component did not return valid JSON: {exc}",
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
    status = payload.get("result") or payload.get("status")
    if status not in {"PASS", "PASS_WITH_CONDITIONS", "FAIL", "BLOCKED"}:
        return "BLOCKED", {"error": f"component returned unknown status: {status}", "payload": payload}
    if result.returncode != 0 and status in {"PASS", "PASS_WITH_CONDITIONS"}:
        return "BLOCKED", {
            "error": f"component exit code {result.returncode} conflicts with status {status}",
            "payload": payload,
            "stderr": result.stderr,
        }
    return status, payload


def _components(release: bool) -> list[Component]:
    validator = [sys.executable, "automation/validate_standard_package.py"]
    if release:
        validator.append("--release")
    return [
        Component("standard_package", validator, _status_from_returncode),
        Component(
            "operator",
            [sys.executable, "scripts/opcheck.py", "check", "--stage", "all", "--json"],
            _status_from_json,
        ),
        Component(
            "tool",
            [sys.executable, "scripts/toolcheck.py", "check", "--json"],
            _status_from_json,
        ),
        Component(
            "skill",
            [sys.executable, "scripts/skillcheck.py", "check", "--json"],
            _status_from_json,
        ),
        Component(
            "runtime_reference_contracts",
            [sys.executable, "scripts/scenario_check.py", "--json"],
            _status_from_json,
        ),
        Component(
            "agent_conformance_case_contracts",
            [sys.executable, "scripts/conformance_eval.py", "validate-cases", "--json"],
            _status_from_json,
        ),
        Component(
            "generated_facts_reproducibility",
            [sys.executable, "scripts/verify_generated_clean.py", "--json"],
            _status_from_json,
        ),
    ]


GENERATE_COMMANDS = [
    [sys.executable, "scripts/opcheck.py", "generate"],
    [sys.executable, "scripts/toolcheck.py", "generate"],
    [sys.executable, "scripts/skillcheck.py", "generate"],
]


def _run_generate() -> int:
    env = os.environ.copy()
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    for cmd in GENERATE_COMMANDS:
        print("\n> " + " ".join(cmd), flush=True)
        result = subprocess.run(cmd, cwd=ROOT, env=env)
        if result.returncode != 0:
            return result.returncode
    print("\nGenerated facts refreshed. Review and commit the diff before verification.")
    return 0


def _extract_notes(payload: dict[str, Any]) -> list[str]:
    notes: list[str] = []
    for key in ("blocking", "conditions", "human_review", "errors"):
        value = payload.get(key)
        if isinstance(value, list):
            notes.extend(str(item) for item in value)
    checks = payload.get("checks")
    if isinstance(checks, list):
        for check in checks:
            if not isinstance(check, dict):
                continue
            for finding in check.get("blocking") or []:
                if isinstance(finding, dict):
                    notes.append(f"{finding.get('rule')}: {finding.get('message')}")
                else:
                    notes.append(str(finding))
            notes.extend(str(item) for item in (check.get("human_review") or []))
    error = payload.get("error")
    if error:
        notes.append(str(error))
    return notes


def _verify(gate: str, release: bool, output_format: str) -> int:
    env = os.environ.copy()
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    component_results: list[dict[str, Any]] = []

    for component in _components(release):
        if output_format == "text":
            print("\n> " + " ".join(component.command), flush=True)
        try:
            result = subprocess.run(
                component.command,
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
            )
            status, payload = component.parser(result)
        except OSError as exc:
            status = "BLOCKED"
            payload = {"error": f"unable to execute component: {exc}"}
            result = subprocess.CompletedProcess(component.command, 127, "", str(exc))

        record = {
            "name": component.name,
            "status": status,
            "returncode": result.returncode,
            "details": payload,
        }
        component_results.append(record)

        if output_format == "text":
            print(f"[{status}] {component.name}")
            notes = _extract_notes(payload)
            for note in notes[:20]:
                print("  - " + note)
            if len(notes) > 20:
                print(f"  - ... {len(notes) - 20} more")
            if status in {"FAIL", "BLOCKED"}:
                raw = (payload.get("stdout") or "") + ("\n" + payload.get("stderr", ""))
                raw = raw.strip()
                if raw:
                    print(raw[-4000:])

    overall = aggregate_status([item["status"] for item in component_results])
    payload = {
        "schema_version": 1,
        "standard_version": "1.2",
        "gate": gate,
        "release_integrity_checked": release,
        "result": overall,
        "components": component_results,
    }
    if output_format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"\nDEEP MINE VERIFY: {overall}")
        if overall == "PASS_WITH_CONDITIONS":
            print("Automated blocking checks passed; human review or approval conditions remain.")
    return gate_exit_code(overall, gate)


def main() -> int:
    parser = argparse.ArgumentParser(description="DeepMine Coding Agent Control System checker")
    parser.add_argument("--mode", choices=["verify", "refresh-generated"], default="verify")
    parser.add_argument("--gate", choices=["automated", "complete"], default="automated")
    parser.add_argument("--release", action="store_true", help="also validate FILE-MANIFEST and release cleanliness")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()
    if args.mode == "refresh-generated":
        if args.release:
            parser.error("--release applies only to --mode verify")
        if args.format == "json":
            parser.error("--format json is not supported for refresh-generated")
        return _run_generate()
    return _verify(args.gate, args.release, args.format)


if __name__ == "__main__":
    raise SystemExit(main())
