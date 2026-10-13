#!/usr/bin/env python3
"""Validate Tool governance records, conditional capability contracts, and evidence."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "Install validation dependencies with: python -m pip install -r automation/requirements.txt"
    ) from exc

SCHEMA_BY_ARGUMENT = {
    "spec": "tool-spec.schema.json",
    "registry": "registry-record.schema.json",
    "boundary_card": "tool-boundary-card.schema.json",
    "change_record": "tool-change-record.schema.json",
    "test_evidence": "tool-test-evidence.schema.json",
}


def load_document(path: Path) -> Any:
    with path.open(encoding="utf-8") as stream:
        if path.suffix.lower() == ".json":
            return json.load(stream)
        return yaml.safe_load(stream)


def render_error(error: Any) -> str:
    location = ".".join(str(part) for part in error.absolute_path) or "<root>"
    return f"{location}: {error.message}"


def caller_regression_required(
    registry: dict[str, Any] | None,
    change_record: dict[str, Any] | None,
    matrix: dict[str, Any],
) -> bool:
    gate = matrix.get("caller_regression", {})
    when = gate.get("required_when", {})
    lifecycle = registry.get("lifecycle") if registry else None
    change_type = change_record.get("change_type") if change_record else None
    return (
        lifecycle in set(when.get("lifecycle", []))
        or (change_type is not None and change_type not in set(when.get("change_type_not", [])))
    )


def required_test_ids(
    spec: dict[str, Any],
    matrix: dict[str, Any],
    registry: dict[str, Any] | None = None,
    change_record: dict[str, Any] | None = None,
) -> set[str]:
    required = set(matrix["baseline"]["required_tests"])
    capabilities = spec["capabilities"]
    for capability, enabled in capabilities.items():
        if capability == "execution_mode":
            if enabled != "inline":
                key = f"execution_mode.{enabled}"
                required.update(matrix["capabilities"][key]["required_tests"])
        elif enabled is True:
            required.update(matrix["capabilities"][capability]["required_tests"])
    if caller_regression_required(registry, change_record, matrix):
        required.update(matrix["caller_regression"]["required_tests"])
    return required


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--registry", required=True, type=Path)
    parser.add_argument("--boundary-card", type=Path)
    parser.add_argument("--change-record", type=Path)
    parser.add_argument("--test-evidence", type=Path)
    parser.add_argument(
        "--standard-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
    )
    parser.add_argument(
        "--require-pass",
        action="store_true",
        help="require all triggered tests and any required caller regression to have passed evidence",
    )
    args = parser.parse_args()
    root = args.standard_root.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    documents: dict[str, dict[str, Any]] = {}
    schema_valid: dict[str, bool] = {}
    format_checker = FormatChecker()

    for argument, schema_name in SCHEMA_BY_ARGUMENT.items():
        path = getattr(args, argument)
        if path is None:
            continue
        try:
            document = load_document(path)
            schema = load_document(root / "standards/tool/schemas" / schema_name)
        except (OSError, ValueError, yaml.YAMLError) as exc:
            errors.append(f"cannot load {argument}: {exc}")
            continue
        if not isinstance(document, dict):
            errors.append(f"{argument} must contain an object: {path}")
            continue
        documents[argument] = document
        validator = Draft202012Validator(schema, format_checker=format_checker)
        validation_errors = sorted(validator.iter_errors(document), key=lambda item: list(item.path))
        schema_valid[argument] = not validation_errors
        for error in validation_errors:
            errors.append(f"{argument}: {render_error(error)}")

    spec = documents.get("spec")
    registry = documents.get("registry")
    change_record = documents.get("change_record")
    evidence = documents.get("test_evidence")

    if spec and registry and spec.get("tool_id") != registry.get("tool_id"):
        errors.append("ToolSpec and RegistryRecord tool_id values differ")

    for name in ("boundary_card", "change_record", "test_evidence"):
        document = documents.get(name)
        if document and spec and document.get("tool_id") not in {None, spec.get("tool_id")}:
            errors.append(f"{name} tool_id differs from ToolSpec")

    if change_record and registry and change_record.get("to_version") != registry.get("version"):
        errors.append("ToolChangeRecord to_version differs from RegistryRecord version")

    boundary_card = documents.get("boundary_card")
    if boundary_card and change_record and boundary_card.get("final_decision") != change_record.get("decision"):
        errors.append("Boundary Card and ToolChangeRecord decisions differ")

    if evidence and registry and evidence.get("tool_version") != registry.get("version"):
        errors.append("Tool test evidence version differs from RegistryRecord version")

    if spec and schema_valid.get("spec"):
        matrix = load_document(root / "standards/tool/capability-test-matrix.yaml")
        required = required_test_ids(spec, matrix, registry, change_record)
        caller_required = caller_regression_required(registry, change_record, matrix)
        if evidence:
            test_items = evidence.get("tests", [])
            indexed: dict[str, dict[str, Any]] = {}
            for item in test_items:
                test_id = item.get("id")
                if test_id in indexed:
                    errors.append(f"duplicate test evidence ID: {test_id}")
                indexed[test_id] = item
            missing = required - set(indexed)
            if missing:
                errors.append(f"missing triggered test evidence: {sorted(missing)}")

            if args.require_pass:
                not_passed = sorted(
                    test_id
                    for test_id in required & set(indexed)
                    if indexed[test_id].get("status") != "passed" or not indexed[test_id].get("evidence")
                )
                if not_passed:
                    errors.append(f"triggered tests lack passed evidence: {not_passed}")
                if evidence.get("result") != "pass":
                    errors.append("test evidence result must be pass with --require-pass")

                callers = evidence.get("callers", [])
                if caller_required and not callers:
                    errors.append("at least one real caller regression is required for this lifecycle/change type")
                failed_callers = [
                    item.get("caller")
                    for item in callers
                    if item.get("status") != "passed" or not item.get("evidence")
                ]
                if failed_callers:
                    errors.append(f"caller regressions lack passed evidence: {failed_callers}")
                if evidence.get("open_gaps"):
                    errors.append("test evidence has open_gaps with --require-pass")
        elif args.require_pass:
            errors.append("--test-evidence is required with --require-pass")
        else:
            warnings.append("test evidence not supplied; capability test coverage was not checked")

    if change_record and change_record.get("pending_approvals"):
        warnings.append("ToolChangeRecord contains pending human approvals")
    if registry and registry.get("approval", {}).get("status") != "approved":
        warnings.append("RegistryRecord is not human-approved; lifecycle must remain experimental")

    if warnings:
        print("WARNINGS")
        print("\n".join(f"- {warning}" for warning in warnings))
    if errors:
        print("TOOL METADATA INVALID")
        print("\n".join(f"- {error}" for error in errors))
        return 1

    print(f"TOOL METADATA OK: {spec.get('tool_id') if spec else '<unknown>'}")
    if evidence and spec:
        matrix = load_document(root / "standards/tool/capability-test-matrix.yaml")
        print(f"Validated {len(required_test_ids(spec, matrix, registry, change_record))} triggered test requirements.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
