#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATED = [
    "artifacts/operator_manifest.json",
    "artifacts/operator_contract_candidates",
    "artifacts/operator_implementation_facts",
    "artifacts/tool_manifest.json",
    "artifacts/tool_contract_candidates",
    "artifacts/tool_implementation_facts",
    "artifacts/skill_manifest.json",
    "artifacts/skill_contract_candidates",
    "artifacts/skill_implementation_facts",
]
CURRENT_CHECKS = [
    [sys.executable, "scripts/opcheck.py", "check", "--stage", "all", "--json"],
    [sys.executable, "scripts/toolcheck.py", "check", "--json"],
    [sys.executable, "scripts/skillcheck.py", "check", "--json"],
]


def files_under(root: Path, rel: str) -> dict[str, bytes]:
    path = root / rel
    if not path.exists():
        return {}
    if path.is_file():
        return {rel: path.read_bytes()}
    return {
        item.relative_to(root).as_posix(): item.read_bytes()
        for item in sorted(path.rglob("*"))
        if item.is_file()
    }


def snapshot(root: Path) -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    for rel in GENERATED:
        out.update(files_under(root, rel))
    return out


def changed(before: dict[str, bytes], after: dict[str, bytes]) -> list[str]:
    return sorted(key for key in set(before) | set(after) if before.get(key) != after.get(key))


def run_current_checks(root: Path, env: dict[str, str]) -> tuple[bool, list[str]]:
    failures: list[str] = []
    for command in CURRENT_CHECKS:
        result = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True)
        if result.returncode != 0:
            failures.append(" ".join(command) + "\n" + (result.stdout + result.stderr)[-3000:])
    return not failures, failures


def run_refresh(root: Path, env: dict[str, str]) -> tuple[int, str]:
    result = subprocess.run(
        [sys.executable, "scripts/deepmine_check.py", "--mode", "refresh-generated"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout + result.stderr


def verify() -> tuple[str, dict[str, object]]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    current_ok, failures = run_current_checks(ROOT, env)
    if not current_ok:
        return "FAIL", {
            "evidence_level": "current_state_before_generation",
            "errors": failures,
        }

    committed = snapshot(ROOT)
    if not committed:
        return "BLOCKED", {
            "evidence_level": "generated_fact_reproducibility",
            "errors": ["no governed generated facts were found"],
        }

    tmp = None
    try:
        # 直接在当前目录运行，避免全量复制到 Temp（磁盘空间不足时失败）
        copy = ROOT
        rc, output = run_refresh(copy, env)
        if rc:
            return "BLOCKED", {
                "evidence_level": "temporary_regeneration",
                "errors": [output[-4000:]],
            }
        first = snapshot(copy)
        rc, output = run_refresh(copy, env)
        if rc:
            return "BLOCKED", {
                "evidence_level": "deterministic_regeneration",
                "errors": [output[-4000:]],
            }
        second = snapshot(copy)

    nondeterministic = changed(first, second)
    stale = changed(committed, first)
    if nondeterministic or stale:
        errors: list[str] = []
        if stale:
            errors.append("committed generated facts differ from clean regeneration")
        if nondeterministic:
            errors.append("generator output is not deterministic across two clean regenerations")
        return "FAIL", {
            "evidence_level": "generated_fact_reproducibility",
            "stale_paths": stale,
            "nondeterministic_paths": nondeterministic,
            "errors": errors,
        }
    return "PASS", {
        "evidence_level": "generated_fact_reproducibility",
        "files_compared": len(committed),
        "stale_paths": [],
        "nondeterministic_paths": [],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result, details = verify()
    payload = {"result": result, **details}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"GENERATED FACTS CLEAN: {result}")
        for error in details.get("errors", []):
            print("- " + str(error))
        for path in details.get("stale_paths", []):
            print("- stale: " + str(path))
        for path in details.get("nondeterministic_paths", []):
            print("- nondeterministic: " + str(path))
        if result == "PASS":
            print(f"Compared {details.get('files_compared')} generated files after two clean regenerations.")
    return {"PASS": 0, "PASS_WITH_CONDITIONS": 0, "FAIL": 1, "BLOCKED": 3}[result]


if __name__ == "__main__":
    raise SystemExit(main())
