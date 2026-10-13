#!/usr/bin/env python3
"""Resolve phase/condition Rule IDs and print exact canonical sections."""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    raise SystemExit("PyYAML is required") from exc

ROOT = Path(__file__).resolve().parents[1]
PREFIX = {"meta": "META", "operator": "OP", "tool": "TOOL", "skill": "SKILL"}


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def rules_path(layer: str) -> Path:
    if layer == "meta":
        return ROOT / "standards/shared/meta-rules.yaml"
    return ROOT / f"standards/{layer}/rules.yaml"


def load_map_path(layer: str) -> Path:
    if layer == "meta":
        return ROOT / "standards/shared/meta-load-map.yaml"
    return ROOT / f"standards/{layer}/load-map.yaml"


def flatten_ids(value: Any, prefix: str) -> list[str]:
    out: list[str] = []
    if isinstance(value, str):
        if re.fullmatch(rf"{prefix}-[A-Z]+-\d{{3}}", value):
            out.append(value)
    elif isinstance(value, list):
        for item in value:
            out.extend(flatten_ids(item, prefix))
    elif isinstance(value, dict):
        for item in value.values():
            out.extend(flatten_ids(item, prefix))
    return out


def phase_rules(layer: str, phase: str, conditions: list[str]) -> list[str]:
    load_map = load_yaml(load_map_path(layer)) or {}
    prefix = PREFIX[layer]
    out: list[str] = []
    out.extend(flatten_ids(load_map.get("always_on_rules", []), prefix))
    phases = load_map.get("phases", {}) or {}
    if phase not in phases:
        raise ValueError(f"unknown phase: {phase}")
    out.extend(flatten_ids(phases[phase], prefix))
    condition_map = load_map.get("conditional_rules", {}) or {}
    for condition in conditions:
        if condition not in condition_map:
            raise ValueError(f"unknown condition: {condition}")
        out.extend(flatten_ids(condition_map[condition], prefix))
    return list(dict.fromkeys(out))


def section_text(layer: str, rule_id: str) -> str:
    data = load_yaml(rules_path(layer)) or {}
    index = {rule["id"]: rule for rule in data.get("rules", [])}
    if rule_id not in index:
        raise ValueError(f"unknown rule: {rule_id}")
    rule = index[rule_id]
    path = ROOT / rule["canonical_file"]
    text = path.read_text(encoding="utf-8")
    start = re.search(rf"^#{{2,6}} {re.escape(rule_id)} — .*$", text, re.M)
    if not start:
        raise ValueError(f"canonical section not found: {rule_id}")
    next_heading = re.search(r"^#{2,6} (?:META|OP|TOOL|SKILL)-[A-Z]+-\d{3} — .*$", text[start.end():], re.M)
    end = start.end() + next_heading.start() if next_heading else len(text)
    return text[start.start():end].strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    plan = sub.add_parser("plan")
    plan.add_argument("--layer", choices=PREFIX, required=True)
    plan.add_argument("--phase", required=True)
    plan.add_argument("--condition", action="append", default=[])
    show = sub.add_parser("show")
    show.add_argument("--layer", choices=PREFIX, required=True)
    show.add_argument("--rule", action="append", required=True)
    args = parser.parse_args()
    try:
        if args.cmd == "plan":
            for rule_id in phase_rules(args.layer, args.phase, args.condition):
                print(rule_id)
        else:
            for rule_id in args.rule:
                print(section_text(args.layer, rule_id) + "\n")
        return 0
    except ValueError as exc:
        print("BLOCKED:", exc)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
