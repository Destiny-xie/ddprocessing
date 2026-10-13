"""Generate manifest, candidate contract snapshots, and ImplementationFacts."""
from __future__ import annotations

import ast
import hashlib
import json
import os
from typing import Any

from .common import Config, Operator, find_operators

GENERATED_BANNER = "# GENERATED — 由 opcheck 产出，请勿手工编辑（OP-GOV-004）。\n"


def _active_capabilities(contract: dict[str, Any]) -> list[str]:
    caps = {k for k, v in (contract.get("capabilities", {}) or {}).items() if v}
    state = contract.get("state", {}) or {}
    if state.get("mode") and state.get("mode") != "stateless_compute":
        caps.add("stateful")
    if state.get("persistent") is True:
        caps.add("persistent_state")
    return sorted(caps)


def build_manifest(cfg: Config, ops: list[Operator]) -> dict:
    entries = []
    for op in sorted(ops, key=lambda o: o.operator_id):
        spec = op.spec or {}
        contract = spec.get("contract", {}) or {}
        gov = (op.registry or {}).get("governance", {}) or {}
        entries.append({
            "operator_id": op.operator_id,
            "version": (spec.get("identity", {}) or {}).get("version"),
            "goal": contract.get("goal", ""),
            "visibility": gov.get("visibility", "private"),
            "scope": gov.get("scope", ""),
            "lifecycle": gov.get("lifecycle", "experimental"),
            "risk_tier": gov.get("risk_tier", "standard"),
            "capabilities": _active_capabilities(contract),
            "state_mode": (contract.get("state", {}) or {}).get("mode"),
            "reproducibility": (contract.get("reproducibility", {}) or {}).get("level"),
            "domain_profiles": contract.get("domain_profiles", []) or [],
            "dependencies": (contract.get("dependencies", {}) or {}).get("operators", []) or [],
            "public_api": spec.get("public_api", {}) or {},
            "path": os.path.relpath(op.path, cfg.root),
        })
    return {"schema_version": 1, "generated_by": "opcheck", "operators": entries}


def contract_snapshot(op: Operator) -> dict:
    spec = op.spec or {}
    return {
        "schema_version": 1,
        "operator_id": op.operator_id,
        "version": (spec.get("identity", {}) or {}).get("version"),
        "contract": spec.get("contract", {}) or {},
        "public_api": spec.get("public_api", {}) or {},
    }


def _imports(tree: ast.AST) -> list[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return sorted(found)


def _callables(tree: ast.AST) -> list[dict[str, Any]]:
    out = []
    for node in tree.body if isinstance(tree, ast.Module) else []:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [a.arg for a in node.args.args]
            out.append({"name": node.name, "kind": "function", "args": args, "lineno": node.lineno})
        elif isinstance(node, ast.ClassDef):
            out.append({"name": node.name, "kind": "class", "args": [], "lineno": node.lineno})
    return out


def implementation_facts(cfg: Config, op: Operator) -> dict:
    spec = op.spec or {}
    public_symbol = (spec.get("public_api", {}) or {}).get("public_symbol", "")
    source_files: list[str] = []
    hashes: list[dict[str, str]] = []
    imports: set[str] = set()
    callables: list[dict[str, Any]] = []
    symbol_locations: list[str] = []
    for path in op.py_files:
        rel = os.path.relpath(path, cfg.root)
        source_files.append(rel)
        raw = open(path, "rb").read()
        hashes.append({"path": rel, "sha256": hashlib.sha256(raw).hexdigest()})
        try:
            tree = ast.parse(raw.decode("utf-8"))
        except Exception:
            continue
        imports.update(_imports(tree))
        for item in _callables(tree):
            item = dict(item)
            item["path"] = rel
            callables.append(item)
            if public_symbol and item["name"] == public_symbol:
                symbol_locations.append(f"{rel}:{item['lineno']}")
    contract = spec.get("contract", {}) or {}
    return {
        "schema_version": 1,
        "operator_id": op.operator_id,
        "version": (spec.get("identity", {}) or {}).get("version"),
        "implementation": {
            "source_files": source_files,
            "source_hashes": hashes,
            "imports": sorted(imports),
            "discovered_callables": callables,
            "declared_public_symbol": public_symbol,
            "public_symbol_found": bool(symbol_locations) if public_symbol else None,
            "public_symbol_locations": symbol_locations,
            "adapter": None,
            "import_path": None,
        },
        "derived_capabilities": _active_capabilities(contract),
        "operator_calls": [],
    }


def _dump_yaml(data: Any) -> str:
    try:
        import yaml  # type: ignore
        return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("PyYAML is required to generate structured artifacts") from exc


def _write_generated(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(GENERATED_BANNER)
        fh.write(_dump_yaml(data))


def generate_all(cfg: Config) -> list[str]:
    ops = find_operators(cfg)
    written: list[str] = []
    os.makedirs(cfg.artifacts_dir, exist_ok=True)
    cand_dir = os.path.join(cfg.artifacts_dir, "operator_contract_candidates")
    facts_dir = os.path.join(cfg.artifacts_dir, "operator_implementation_facts")
    os.makedirs(cand_dir, exist_ok=True)
    os.makedirs(facts_dir, exist_ok=True)

    manifest_path = os.path.join(cfg.artifacts_dir, "operator_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        payload = build_manifest(cfg, ops)
        payload["generated_notice"] = "GENERATED by opcheck; do not edit manually (OP-GOV-004)"
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    written.append(manifest_path)

    for op in ops:
        ver = ((op.spec or {}).get("identity", {}) or {}).get("version", "unversioned")
        cand_path = os.path.join(cand_dir, f"{op.operator_id}@{ver}.yaml")
        _write_generated(cand_path, contract_snapshot(op))
        written.append(cand_path)
        facts_path = os.path.join(facts_dir, f"{op.operator_id}@{ver}.yaml")
        _write_generated(facts_path, implementation_facts(cfg, op))
        written.append(facts_path)
    return written


def promote_snapshot(cfg: Config, operator_id: str) -> str:
    """Promote an approved version to immutable compatibility baseline; never overwrite."""
    ops = [op for op in find_operators(cfg) if op.operator_id == operator_id]
    if len(ops) != 1:
        raise ValueError(f"operator not found or ambiguous: {operator_id}")
    op = ops[0]
    reg = op.registry or {}
    approval = reg.get("approval", {}) or {}
    ver = ((op.spec or {}).get("identity", {}) or {}).get("version")
    if approval.get("status") != "approved" or approval.get("approved_version") != ver:
        raise ValueError("snapshot promotion requires RegistryRecord approval.status=approved and approved_version=current version")
    target_dir = os.path.join(cfg.artifacts_dir, "operator_contract_snapshots")
    os.makedirs(target_dir, exist_ok=True)
    target = os.path.join(target_dir, f"{operator_id}@{ver}.yaml")
    if os.path.exists(target):
        raise ValueError(f"approved snapshot already exists and is immutable: {target}")
    _write_generated(target, contract_snapshot(op))
    return target
