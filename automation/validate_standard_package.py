#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_NAME = 'deepmine-coding-agent-control-system-v1.2-candidate-20260817'
STANDARD_VERSION = '1.2'
LAYERS = {
    'operator': {
        'prefix': 'OP',
        'rules': 'standards/operator/rules.yaml',
        'load': 'standards/operator/load-map.yaml',
        'docs': 'docs/dev-standards/operator',
        'agents': 'src/operators/AGENTS.md',
        'skill': '.agents/skills/operator-development/SKILL.md',
        'capability': 'standards/operator/capability-test-matrix.yaml',
        'capability_schema': 'standards/operator/schemas/capability-test-matrix.schema.json',
    },
    'tool': {
        'prefix': 'TOOL',
        'rules': 'standards/tool/rules.yaml',
        'load': 'standards/tool/load-map.yaml',
        'docs': 'docs/dev-standards/tool',
        'agents': 'src/tools/AGENTS.md',
        'skill': '.agents/skills/tool-development/SKILL.md',
        'capability': 'standards/tool/capability-test-matrix.yaml',
        'capability_schema': 'standards/tool/schemas/capability-test-matrix.schema.json',
    },
    'skill': {
        'prefix': 'SKILL',
        'rules': 'standards/skill/rules.yaml',
        'load': 'standards/skill/load-map.yaml',
        'docs': 'docs/dev-standards/skill',
        'agents': 'src/skills/AGENTS.md',
        'skill': '.agents/skills/skill-development/SKILL.md',
        'capability': 'standards/skill/capability-test-matrix.yaml',
        'capability_schema': 'standards/skill/schemas/capability-test-matrix.schema.json',
    },
}


def load(path: Path) -> Any:
    if path.suffix == '.json':
        return json.loads(path.read_text(encoding='utf-8'))
    return yaml.safe_load(path.read_text(encoding='utf-8'))


def add(errors: list[str], message: str) -> None:
    errors.append(message)


def validate(instance: Any, schema_path: Path, label: str, errors: list[str]) -> None:
    try:
        schema = load(schema_path)
        Draft202012Validator.check_schema(schema)
        for error in Draft202012Validator(schema).iter_errors(instance):
            loc = '.'.join(str(x) for x in error.absolute_path) or '<root>'
            add(errors, f'{label}: {loc}: {error.message}')
    except Exception as exc:
        add(errors, f'{label}: schema validation failed: {exc}')


def validate_rule_index(
    data: dict[str, Any],
    docs_dir: Path,
    prefix: str,
    rule_schema: Path,
    allowed_enforcement: set[str],
    errors: list[str],
    label: str,
) -> set[str]:
    validate(data, rule_schema, label + ' rules', errors)
    rules = data.get('rules') or []
    ids = [r.get('id') for r in rules if isinstance(r, dict)]
    indexed = set(ids)
    if len(ids) != len(indexed) or None in indexed:
        add(errors, f'{label}: duplicate or missing rule ids')
    pattern = re.compile(rf'^#{{2,6}} ({prefix}-[A-Z]+-\d{{3}}) -?—? ', re.M)
    seen: list[str] = []
    for path in docs_dir.glob('*.md'):
        seen.extend(pattern.findall(path.read_text(encoding='utf-8')))
    if set(seen) != indexed:
        add(errors, f'{label}: canonical docs/rules mismatch docs_only={sorted(set(seen)-indexed)} index_only={sorted(indexed-set(seen))}')
    if len(seen) != len(set(seen)):
        add(errors, f'{label}: duplicate canonical rule headings')
    for rule in rules:
        rid = rule.get('id')
        canonical = ROOT / str(rule.get('canonical_file', ''))
        if rule.get('canonical_section') != rid:
            add(errors, f'{label} {rid}: canonical_section must equal rule id')
        if not canonical.is_file():
            add(errors, f'{label} {rid}: canonical file missing')
        elif len(re.findall(rf'^#{{2,6}} {re.escape(str(rid))} -?—? ', canonical.read_text(encoding='utf-8'), re.M)) != 1:
            add(errors, f'{label} {rid}: canonical heading must appear exactly once')
        bad = set(rule.get('enforcement') or []) - allowed_enforcement
        if bad:
            add(errors, f'{label} {rid}: unknown enforcement {sorted(bad)}')
    return indexed


def file_record(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    try:
        text = raw.decode('utf-8')
        lines = len(text.splitlines())
    except UnicodeDecodeError:
        lines = None
    return {
        'path': path.relative_to(ROOT).as_posix(),
        'bytes': len(raw),
        'lines': lines,
        'sha256': hashlib.sha256(raw).hexdigest(),
    }


def validate_manifest(errors: list[str]) -> None:
    path = ROOT / 'FILE-MANIFEST.json'
    if not path.is_file():
        add(errors, 'release: FILE-MANIFEST.json missing')
        return
    manifest = load(path) or {}
    if manifest.get('package') != PACKAGE_NAME:
        add(errors, 'release: FILE-MANIFEST package mismatch')
    if manifest.get('standard_version') != STANDARD_VERSION:
        add(errors, 'release: FILE-MANIFEST standard_version mismatch')
    expected_paths = []
    for p in sorted(ROOT.rglob('*')):
        if not p.is_file() or p.name == 'FILE-MANIFEST.json' or '.git' in p.parts:
            continue
        if '__pycache__' in p.parts or '.pytest_cache' in p.parts or p.suffix == '.pyc':
            continue
        expected_paths.append(p)
    records = manifest.get('files') or []
    if manifest.get('file_count') != len(records):
        add(errors, 'release: FILE-MANIFEST file_count does not match records')
    by_path = {r.get('path'): r for r in records if isinstance(r, dict)}
    expected_names = {p.relative_to(ROOT).as_posix() for p in expected_paths}
    if set(by_path) != expected_names:
        add(errors, f'release: FILE-MANIFEST path mismatch missing={sorted(expected_names-set(by_path))} extra={sorted(set(by_path)-expected_names)}')
        return
    for p in expected_paths:
        current = file_record(p)
        if by_path[current['path']] != current:
            add(errors, f'release: stale FILE-MANIFEST record {current["path"]}')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--layer', choices=['all', 'operator', 'tool', 'skill'], default='all')
    parser.add_argument('--release', action='store_true')
    args = parser.parse_args()
    errors: list[str] = []

    # Parse every structured file first.
    for path in list(ROOT.rglob('*.yaml')) + list(ROOT.rglob('*.json')):
        if '.git' in path.parts:
            continue
        try:
            load(path)
        except Exception as exc:
            add(errors, f'invalid structured file {path.relative_to(ROOT)}: {exc}')

    # Every JSON schema must itself be a valid Draft 2020-12 schema.
    for path in ROOT.rglob('*.schema.json'):
        try:
            Draft202012Validator.check_schema(load(path))
        except Exception as exc:
            add(errors, f'invalid JSON schema {path.relative_to(ROOT)}: {exc}')

    enforcement = load(ROOT / 'standards/shared/enforcement.yaml') or {}
    allowed = set((enforcement.get('enforcement_types') or {}).keys())
    rule_schema = ROOT / 'standards/shared/rules.schema.json'
    load_schema = ROOT / 'standards/shared/load-map.schema.json'

    meta = load(ROOT / 'standards/shared/meta-rules.yaml') or {}
    meta_ids = validate_rule_index(
        meta,
        ROOT / 'docs/dev-standards',
        'META',
        rule_schema,
        allowed,
        errors,
        'meta',
    )

    meta_load_path = ROOT / 'standards/shared/meta-load-map.yaml'
    if not meta_load_path.is_file():
        add(errors, 'meta: missing standards/shared/meta-load-map.yaml')
    else:
        validate(load(meta_load_path), load_schema, 'meta load-map', errors)
        meta_routed = set(re.findall(r'META-[A-Z]+-\d{3}', meta_load_path.read_text(encoding='utf-8')))
        if meta_routed != meta_ids:
            add(errors, f'meta: load-map coverage mismatch unrouted={sorted(meta_ids-meta_routed)} unknown={sorted(meta_routed-meta_ids)}')

    total = len(meta_ids)
    all_rule_ids = set(meta_ids)
    for layer, cfg in LAYERS.items():
        if args.layer != 'all' and args.layer != layer:
            continue
        for key in ['rules', 'load', 'agents', 'skill', 'capability', 'capability_schema']:
            if not (ROOT / cfg[key]).is_file():
                add(errors, f'{layer}: missing {cfg[key]}')
        docs_dir = ROOT / cfg['docs']
        if not docs_dir.is_dir():
            add(errors, f'{layer}: missing docs directory {cfg["docs"]}')
            continue
        rules_path = ROOT / cfg['rules']
        load_path = ROOT / cfg['load']
        if not rules_path.is_file() or not load_path.is_file():
            continue
        ids = validate_rule_index(load(rules_path) or {}, docs_dir, cfg['prefix'], rule_schema, allowed, errors, layer)
        total += len(ids)
        all_rule_ids.update(ids)
        validate(load(load_path), load_schema, layer + ' load-map', errors)
        routed = set(re.findall(rf'{cfg["prefix"]}-[A-Z]+-\d{{3}}', load_path.read_text(encoding='utf-8')))
        if routed != ids:
            add(errors, f'{layer}: load-map coverage mismatch unrouted={sorted(ids-routed)} unknown={sorted(routed-ids)}')
        validate(load(ROOT / cfg['capability']), ROOT / cfg['capability_schema'], layer + ' capability matrix', errors)
        profile = ROOT / f'standards/{layer}/enforcement-profile.yaml'
        validate(load(profile), ROOT / 'standards/shared/enforcement-profile.schema.json', layer + ' enforcement profile', errors)
        required = set((load(profile) or {}).get('required_enforcement_types') or [])
        if not required <= allowed:
            add(errors, f'{layer}: enforcement profile references unknown types {sorted(required-allowed)}')

    # Restored machine contracts and generated fact schemas are not optional.
    required_assets = [
        'standards/operator/schemas/operator-spec.schema.json',
        'standards/operator/schemas/implementation-facts.schema.json',
        'standards/operator/reference-contracts/operator-invocation.schema.json',
        'standards/operator/reference-contracts/operator-execution-result.schema.json',
        'standards/operator/reference-contracts/operator-error.schema.json',
        'standards/tool/schemas/implementation-facts.schema.json',
        'standards/skill/schemas/implementation-facts.schema.json',
        'standards/shared/standard-change-record.schema.json',
        'standards/shared/meta-load-map.yaml',
        'scripts/status_model.py',
        'automation/README.md',
        'evals/agent-conformance-cases.schema.json',
        'evals/agent-conformance-responses.schema.json',
    ]
    for rel in required_assets:
        if not (ROOT / rel).is_file():
            add(errors, 'missing machine-governance asset ' + rel)

    examples = {
        'operator': (
            ROOT / 'examples/operators/stats.array.zscore',
            ROOT / 'standards/operator/schemas',
            [
                ('operator.spec.yaml', 'operator-spec.schema.json'),
                ('registry.record.yaml', 'registry-record.schema.json'),
                ('boundary-card.yaml', 'operator-boundary-card.schema.json'),
                ('changes/EXAMPLE-001.yaml', 'operator-change-record.schema.json'),
                ('operator-test-evidence.yaml', 'operator-test-evidence.schema.json'),
            ],
        ),
        'tool': (
            ROOT / 'examples/tools/example.dataset_quality_report',
            ROOT / 'standards/tool/schemas',
            [
                ('tool.spec.yaml', 'tool-spec.schema.json'),
                ('registry.record.yaml', 'registry-record.schema.json'),
                ('boundary-card.yaml', 'tool-boundary-card.schema.json'),
                ('changes/EXAMPLE-001.yaml', 'tool-change-record.schema.json'),
                ('tool-test-evidence.yaml', 'tool-test-evidence.schema.json'),
            ],
        ),
        'skill': (
            ROOT / 'examples/skills/dataset-quality-review',
            ROOT / 'standards/skill/schemas',
            [
                ('skill.spec.yaml', 'skill-spec.schema.json'),
                ('registry.record.yaml', 'registry-record.schema.json'),
                ('boundary-card.yaml', 'skill-boundary-card.schema.json'),
                ('changes/EXAMPLE-001.yaml', 'skill-change-record.schema.json'),
                ('skill-test-evidence.yaml', 'skill-test-evidence.schema.json'),
            ],
        ),
    }
    for layer, (base, schemas, pairs) in examples.items():
        if args.layer not in {'all', layer}:
            continue
        for rel, schema_name in pairs:
            path = base / rel
            if not path.is_file():
                add(errors, f'{layer} example missing {rel}')
            else:
                validate(load(path), schemas / schema_name, f'{layer} example {rel}', errors)

    fact_pairs = [
        ('artifacts/operator_implementation_facts/stats.array.zscore@1.0.0.yaml', 'standards/operator/schemas/implementation-facts.schema.json'),
        ('artifacts/tool_implementation_facts/example.dataset_quality_report@0.1.0.yaml', 'standards/tool/schemas/implementation-facts.schema.json'),
        ('artifacts/skill_implementation_facts/example.dataset_quality_review@0.1.0.yaml', 'standards/skill/schemas/implementation-facts.schema.json'),
    ]
    for rel, schema_rel in fact_pairs:
        path = ROOT / rel
        if path.is_file():
            validate(load(path), ROOT / schema_rel, rel, errors)
        else:
            add(errors, 'missing generated fact example ' + rel)

    for path in (ROOT / 'changes').glob('*.yaml'):
        validate(load(path), ROOT / 'standards/shared/standard-change-record.schema.json', str(path.relative_to(ROOT)), errors)

    eval_cases = load(ROOT / 'evals/agent-conformance-cases.yaml')
    validate(eval_cases, ROOT / 'evals/agent-conformance-cases.schema.json', 'agent conformance cases', errors)
    for case in (eval_cases or {}).get('cases', []):
        for rid in (case.get('expected') or {}).get('required_rule_ids') or []:
            if rid not in all_rule_ids:
                add(errors, f'{case.get("id")}: unknown required Rule ID {rid}')
    validate(load(ROOT / 'evals/responses.example.yaml'), ROOT / 'evals/agent-conformance-responses.schema.json', 'conformance response fixture', errors)

    # V1.0 path may remain only as a thin compatibility adapter.
    for name in ['operator-development', 'tool-development', 'skill-development']:
        legacy = ROOT / f'.agent/skills/{name}/SKILL.md'
        if legacy.is_file():
            text = legacy.read_text(encoding='utf-8')
            if f'.agents/skills/{name}/SKILL.md' not in text or len(text.splitlines()) > 12:
                add(errors, f'legacy adapter for {name} must remain thin and point to .agents/skills')
    for name in ['operator-development', 'tool-development', 'skill-development']:
        canonical = ROOT / f'.agents/skills/{name}/SKILL.md'
        wrapper = ROOT / f'.claude/skills/{name}/SKILL.md'
        if not canonical.is_file() or not wrapper.is_file():
            add(errors, f'agent skill adapter missing for {name}')
        elif f'.agents/skills/{name}/SKILL.md' not in wrapper.read_text(encoding='utf-8'):
            add(errors, f'Claude wrapper for {name} must point to canonical skill')
    for rel in ['.claude/settings.json', '.claude/hooks/protect-generated.py', '.claude/hooks/stop-gate.py']:
        if not (ROOT / rel).is_file():
            add(errors, 'Claude deterministic adapter asset missing: ' + rel)

    # Guard the control-system properties that previously regressed while text-only checks stayed green.
    required_snippets = {
        'AGENTS.md': ['standards/shared/decision-contract.yaml'],
        'scripts/operator_std/checks.py': ['check_operator_generated_facts', 'implementation_facts(cfg, op)'],
        'scripts/verify_generated_clean.py': ['TemporaryDirectory', 'nondeterministic_paths'],
        '.claude/settings.json': ['Bash'],
        '.claude/hooks/protect-generated.py': ['operator_contract_snapshots', 'tool_contract_snapshots', 'skill_contract_snapshots'],
        'scripts/conformance_eval.py': ['required_rule_recall_min', 'unknown responses', '--require-live'],
        'README.md': ['pytest -q -p no:cacheprovider'],
    }
    for rel, snippets in required_snippets.items():
        path = ROOT / rel
        if not path.is_file():
            add(errors, 'missing control-plane asset ' + rel)
            continue
        body = path.read_text(encoding='utf-8')
        for snippet in snippets:
            if snippet not in body:
                add(errors, f'{rel}: missing required control-plane marker {snippet}')

    decision_contract = load(ROOT / 'standards/shared/decision-contract.yaml') or {}
    if (decision_contract.get('results') or {}).get('verification') != ['PASS', 'PASS_WITH_CONDITIONS', 'FAIL', 'BLOCKED']:
        add(errors, 'shared decision contract verification results must remain PASS/PASS_WITH_CONDITIONS/FAIL/BLOCKED')

    ci_text = (ROOT / '.github/workflows/deepmine-standards.yml').read_text(encoding='utf-8')
    if re.search(r'(opcheck\.py|toolcheck\.py|skillcheck\.py).*\bgenerate\b|--mode\s+refresh-generated', ci_text):
        add(errors, 'CI must not regenerate generated facts before verification')
    tests_text = (ROOT / 'tests/test_standard_package.py').read_text(encoding='utf-8')
    if re.search(r"['\"]generate['\"]|refresh-generated", tests_text):
        add(errors, 'verification tests must not regenerate generated facts')

    if args.release:
        forbidden = []
        for path in ROOT.rglob('*'):
            if path.name in {'__pycache__', '.pytest_cache'} or path.suffix == '.pyc':
                forbidden.append(str(path.relative_to(ROOT)))
        if forbidden:
            add(errors, 'release contains runtime caches: ' + ', '.join(sorted(forbidden)))
        validate_manifest(errors)

    if errors:
        print('STANDARD PACKAGE INVALID')
        for error in errors:
            print('- ' + error)
        return 1
    print(f'STANDARD PACKAGE OK: {ROOT}')
    print(f'Validated {total} canonical rules plus schemas, machine governance, adapters and eval assets.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
