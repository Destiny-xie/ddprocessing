#!/usr/bin/env python3
"""Validate structured metadata for one Operator change."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:
    raise SystemExit("PyYAML is required: python -m pip install pyyaml") from exc

BASE_TESTS = {
    "contract", "typical", "boundary", "invalid_input_and_error",
    "output_schema_and_semantics", "input_mutation", "reproducibility",
}
STATE_METADATA = {
    "operator_id", "operator_major_version", "state_schema_version", "source_or_content_hash",
}
STATUS_VALUES = {"not_run", "pass", "fail", "not_applicable"}
DERIVED_CAPABILITIES = {"stateful", "persistent_state"}


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"cannot parse {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a YAML mapping")
    return data


def get(data: dict[str, Any], *path: str) -> Any:
    cur: Any = data
    for segment in path:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(segment)
    return cur


def has_value(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set, dict)):
        return bool(value)
    return True


def verify_test_entries(entries: dict[str, Any], expected: set[str], label: str,
                        require_pass: bool, errors: list[str]) -> None:
    missing = expected - set(entries)
    if missing:
        errors.append(f"{label} is missing tests: {sorted(missing)}")
    for test_id in expected & set(entries):
        entry = entries[test_id]
        if not isinstance(entry, dict) or entry.get("status") not in STATUS_VALUES:
            errors.append(f"{label}.{test_id} must have a valid status")
            continue
        status = entry.get("status")
        evidence = entry.get("evidence")
        if status == "pass" and (not isinstance(evidence, list) or not evidence):
            errors.append(f"{label}.{test_id} status=pass requires non-empty evidence")
        if require_pass and status != "pass":
            errors.append(f"{label}.{test_id} must pass for --require-pass")


def active_capabilities(contract: dict[str, Any], errors: list[str]) -> set[str]:
    caps = contract.get("capabilities") if isinstance(contract.get("capabilities"), dict) else {}
    repeated = DERIVED_CAPABILITIES & set(caps)
    if repeated:
        errors.append(
            "contract.capabilities must not duplicate derived state facts: " + ", ".join(sorted(repeated))
        )
    active = {name for name, enabled in caps.items() if enabled}
    state = contract.get("state") if isinstance(contract.get("state"), dict) else {}
    mode = state.get("mode")
    if mode and mode != "stateless_compute":
        active.add("stateful")
    if state.get("persistent") is True:
        active.add("persistent_state")
    return active


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--test-evidence", type=Path, required=True)
    parser.add_argument("--change-record", type=Path)
    parser.add_argument(
        "--matrix", type=Path,
        default=Path(__file__).resolve().parents[1] / "standards/operator/capability-test-matrix.yaml",
    )
    parser.add_argument("--require-pass", action="store_true")
    args = parser.parse_args()

    try:
        spec = load_yaml(args.spec)
        registry = load_yaml(args.registry)
        evidence = load_yaml(args.test_evidence)
        matrix = load_yaml(args.matrix)
        change_record = load_yaml(args.change_record) if args.change_record else None
    except ValueError as exc:
        print(f"METADATA INVALID\n- {exc}")
        return 1

    errors: list[str] = []
    operator_id = get(spec, "identity", "operator_id")
    version = get(spec, "identity", "version")
    if not has_value(operator_id) or not has_value(version):
        errors.append("spec.identity.operator_id and spec.identity.version are required")
    if registry.get("operator_id") != operator_id:
        errors.append("registry.operator_id must equal spec.identity.operator_id")

    governance = get(registry, "governance") or {}
    visibility = governance.get("visibility") if isinstance(governance, dict) else None
    if visibility not in {"public", "private"}:
        errors.append("registry.governance.visibility must be public or private")
    public = visibility == "public"
    for field in ("scope", "lifecycle", "risk_tier"):
        if not has_value(governance.get(field)):
            errors.append(f"registry.governance.{field} is required")

    contract = spec.get("contract") if isinstance(spec.get("contract"), dict) else {}
    if public:
        required_contract_paths = [
            ("goal",), ("inputs", "type"), ("parameters", "type"),
            ("outputs", "type"), ("outputs", "result_semantics"),
            ("errors",), ("execution_profile",),
        ]
        for path in required_contract_paths:
            if not has_value(get(contract, *path)):
                errors.append(f"public spec missing contract.{'.'.join(path)}")
        public_api = spec.get("public_api") if isinstance(spec.get("public_api"), dict) else {}
        for field in ("public_symbol", "invocation_protocol", "result_protocol"):
            if not has_value(public_api.get(field)):
                errors.append(f"public spec missing public_api.{field}")

    state = get(contract, "state") or {}
    if not isinstance(state, dict) or not has_value(state.get("mode")):
        errors.append("contract.state.mode is required")
    if isinstance(state, dict) and state.get("persistent"):
        for field in (
            "state_schema_version", "supported_schema_versions", "trusted_formats",
            "untrusted_format_policy", "failure_atomicity", "state_aliasing",
        ):
            if not has_value(state.get(field)):
                errors.append(f"persistent state missing contract.state.{field}")
        metadata_fields = set(get(state, "metadata", "required_fields") or [])
        missing_metadata = STATE_METADATA - metadata_fields
        if missing_metadata:
            errors.append(f"persistent state metadata is missing: {sorted(missing_metadata)}")
        if state.get("untrusted_format_policy") != "reject":
            errors.append("persistent state must reject untrusted formats by default")

    dependencies = get(contract, "dependencies") or {}
    if isinstance(dependencies, dict):
        for index, dep in enumerate(dependencies.get("operators", []) or []):
            if not isinstance(dep, dict) or not has_value(dep.get("operator_id")):
                errors.append(f"operator dependency {index} must be a mapping with operator_id")
                continue
            for field in ("version_range", "purpose", "required"):
                if not has_value(dep.get(field)):
                    errors.append(f"operator dependency {index} is missing {field}")
        for index, dep in enumerate(dependencies.get("third_party", []) or []):
            if not isinstance(dep, dict) or not has_value(dep.get("package")):
                errors.append(f"third-party dependency {index} must be a mapping with package")
                continue
            for field in ("version_range", "purpose", "license", "alternative"):
                if not has_value(dep.get(field)):
                    errors.append(f"third-party dependency {index} is missing {field}")

    active = active_capabilities(contract, errors)
    matrix_caps = matrix.get("capabilities") if isinstance(matrix.get("capabilities"), dict) else {}
    unknown_caps = active - set(matrix_caps)
    if unknown_caps:
        errors.append(f"capabilities not present in test matrix: {sorted(unknown_caps)}")

    base_tests = evidence.get("base_tests") if isinstance(evidence.get("base_tests"), dict) else {}
    if public:
        verify_test_entries(base_tests, BASE_TESTS, "base_tests", args.require_pass, errors)

    capability_tests = evidence.get("capability_tests") if isinstance(evidence.get("capability_tests"), dict) else {}
    for capability in sorted(active):
        expected_tests = set(matrix_caps.get(capability, []))
        entries = capability_tests.get(capability, {})
        if not isinstance(entries, dict):
            errors.append(f"capability_tests.{capability} must be a mapping")
            continue
        verify_test_entries(entries, expected_tests, f"capability_tests.{capability}", args.require_pass, errors)

    risk_tier = governance.get("risk_tier") if isinstance(governance, dict) else None
    risk_evidence = evidence.get("risk_tier_evidence") if isinstance(evidence.get("risk_tier_evidence"), dict) else {}
    if risk_tier in {"scientific_critical", "platform_critical"} and not risk_evidence.get(risk_tier):
        errors.append(f"risk_tier_evidence.{risk_tier} must contain evidence")

    expected_ref = f"{operator_id}@{version}"
    if evidence.get("operator_ref") != expected_ref:
        errors.append("test evidence operator_ref must equal spec identity")
    if change_record:
        if change_record.get("operator_ref") != expected_ref:
            errors.append("change record operator_ref must equal spec identity")
        decision = get(change_record, "final", "decision")
        result = get(change_record, "final", "result")
        decisions = {"reuse", "compose_in_tool", "compatible_extend", "new_major_version", "new_operator", "blocked"}
        if decision not in decisions:
            errors.append("change record final.decision is invalid")
        if result not in {"PASS", "PASS_WITH_CONDITIONS", "FAIL"}:
            errors.append("change record final.result is invalid")
        if decision == "blocked" and result == "PASS":
            errors.append("final.decision=blocked cannot have final.result=PASS")

    if errors:
        print("METADATA INVALID")
        print("\n".join(f"- {error}" for error in errors))
        return 1
    print(f"METADATA OK: {expected_ref}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
