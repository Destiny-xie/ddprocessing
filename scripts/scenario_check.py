#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path
from typing import Any

warnings.filterwarnings("ignore", category=DeprecationWarning)

import yaml
from jsonschema import Draft202012Validator, RefResolver

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIRS = [ROOT / "standards/tool/schemas", ROOT / "standards/tool/reference-contracts"]
EVIDENCE_SCOPE = "reference_contract_fixture"


def load(path: Path) -> Any:
    if path.suffix == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def build_store() -> dict[str, Any]:
    store: dict[str, Any] = {}
    for directory in SCHEMA_DIRS:
        for path in directory.glob("*.json"):
            schema = load(path)
            store[path.name] = schema
            if isinstance(schema, dict) and schema.get("$id"):
                store[schema["$id"]] = schema
    return store


def schema_for(name: str) -> Path | None:
    for directory in SCHEMA_DIRS:
        path = directory / name
        if path.is_file():
            return path
    return None


def validate_instance(instance: Any, schema: dict[str, Any], store: dict[str, Any]) -> list[str]:
    validator = Draft202012Validator(schema, resolver=RefResolver.from_schema(schema, store=store))
    out = []
    for error in validator.iter_errors(instance):
        loc = ".".join(str(x) for x in error.absolute_path) or "<root>"
        out.append(f"{loc}: {error.message}")
    return out


def validate_scenarios() -> tuple[str, dict[str, Any]]:
    errors: list[str] = []
    matrix_path = ROOT / "standards/tool/capability-test-matrix.yaml"
    matrix = load(matrix_path) or {}
    catalog = matrix.get("scenario_catalog") or {}
    if not catalog:
        errors.append("scenario_catalog is empty")
    required_names = set(matrix.get("baseline", {}).get("required_scenarios") or [])
    for capability in (matrix.get("capabilities") or {}).values():
        required_names.update(capability.get("required_scenarios") or [])
    unknown = sorted(required_names - set(catalog))
    if unknown:
        errors.append("required_scenarios missing from catalog: " + ", ".join(unknown))
    orphan = sorted(set(catalog) - required_names)
    if orphan:
        errors.append("scenario_catalog entries are not mapped from any capability: " + ", ".join(orphan))

    store = build_store()
    seen_kinds: dict[str, str] = {}
    seen_tool_ids: dict[str, str] = {}
    assertion_sets: dict[tuple[str, ...], str] = {}
    validated_documents = 0

    for name, entry in catalog.items():
        rel = entry.get("path") if isinstance(entry, dict) else None
        if not rel:
            errors.append(f"{name}: catalog path missing")
            continue
        scenario_dir = ROOT / rel
        manifest_path = scenario_dir / "manifest.yaml"
        if not manifest_path.is_file():
            errors.append(f"{name}: missing manifest.yaml at {rel}")
            continue
        manifest = load(manifest_path) or {}
        kind = manifest.get("kind")
        tool_id = manifest.get("tool_id")
        if not kind or not tool_id:
            errors.append(f"{name}: manifest requires kind and tool_id")
        if manifest.get("evidence_scope") != EVIDENCE_SCOPE:
            errors.append(f"{name}: evidence_scope must be {EVIDENCE_SCOPE}")
        assertions = manifest.get("required_runtime_assertions") or []
        if not isinstance(assertions, list) or not assertions or len(assertions) != len(set(assertions)):
            errors.append(f"{name}: required_runtime_assertions must be a non-empty unique list")
        else:
            signature = tuple(sorted(str(item) for item in assertions))
            if signature in assertion_sets:
                errors.append(f"{name}: runtime assertion set duplicates {assertion_sets[signature]}")
            assertion_sets[signature] = name
        if kind:
            if kind in seen_kinds:
                errors.append(f"{name}: kind duplicates {seen_kinds[kind]}")
            seen_kinds[kind] = name
        if tool_id:
            if tool_id in seen_tool_ids:
                errors.append(f"{name}: tool_id duplicates {seen_tool_ids[tool_id]}")
            seen_tool_ids[tool_id] = name

        for document in manifest.get("documents") or []:
            doc_path = scenario_dir / str(document.get("path", ""))
            schema_name = str(document.get("schema", ""))
            schema_path = schema_for(schema_name)
            if not doc_path.is_file():
                errors.append(f"{name}: missing document {document.get('path')}")
                continue
            if schema_path is None:
                errors.append(f"{name}: unknown schema {schema_name}")
                continue
            try:
                instance = load(doc_path)
                schema = load(schema_path)
                for message in validate_instance(instance, schema, store):
                    errors.append(f"{doc_path.relative_to(ROOT)}: {message}")
                validated_documents += 1
            except Exception as exc:
                errors.append(f"{doc_path.relative_to(ROOT)}: {exc}")
        stream_rel = manifest.get("stream_events")
        if stream_rel:
            stream_path = scenario_dir / str(stream_rel)
            schema_path = schema_for("stream-event.schema.json")
            if not stream_path.is_file():
                errors.append(f"{name}: missing stream events {stream_rel}")
            elif schema_path is None:
                errors.append("stream-event.schema.json missing")
            else:
                schema = load(schema_path)
                events = load(stream_path)
                if not isinstance(events, list) or not events:
                    errors.append(f"{name}: stream events must be a non-empty list")
                else:
                    for index, event in enumerate(events):
                        for message in validate_instance(event, schema, store):
                            errors.append(f"{stream_path.relative_to(ROOT)}[{index}]: {message}")
                    validated_documents += 1

    result = "FAIL" if errors else "PASS"
    return result, {
        "evidence_level": "reference_contract_fixture_validation",
        "runtime_behavior_executed": False,
        "catalog_scenarios": len(catalog),
        "documents_validated": validated_documents,
        "errors": errors,
        "limitation": (
            "PASS proves schema, coverage, and fixture distinctness only. Target repositories must still execute "
            "capability-triggered runtime integration tests for permissions, side effects, retries, confirmation, "
            "cancellation, recovery, streaming, and artifact lineage."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result, details = validate_scenarios()
    payload = {"result": result, **details}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"RUNTIME REFERENCE CONTRACT CHECK: {result}")
        for error in details["errors"]:
            print("- " + error)
        if result == "PASS":
            print(
                f"Validated {details['catalog_scenarios']} reference fixture packs and "
                f"{details['documents_validated']} structured documents."
            )
            print("Runtime behavior was not executed by this checker.")
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
