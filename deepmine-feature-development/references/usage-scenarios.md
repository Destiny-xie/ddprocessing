# Usage Scenarios

## Routing Matrix

| Scenario | Route |
|---|---|
| New cross-layer feature with Frozen v2.2 Manifest | Feature Development |
| Large existing Agent refactor with approved AS-IS/TO-BE Manifest | Feature Development |
| One known Operator/Tool/Skill review | Direct Layer Development Skill review mode |
| Small defect with unchanged contract/layer/parameters/behavior semantics | Direct Layer Development Skill |
| Bug fix discovers contract/exposure/default/layer change | Stop and return to Feature Decomposition |
| Control-system/checker/hook/eval change | Repository Meta control plane, not this Skill |
| Manifest draft, digest drift or checker still on examples | BLOCKED before code |

## Example 1 — New Feature

```text
Use deepmine-feature-development with feature_manifest.frozen.yaml and repo X. Validate the v2.2 handoff, create a development run, resolve each Manifest action through the active V1.2 decision contract, execute tasks by DAG, and run complete verification. Do not modify the Manifest.
```

```bash
python scripts/init_development_run.py \
  --manifest feature_manifest.frozen.yaml \
  --repo <repo> \
  --output <repo>/.deepmine/development-runs/<name>/development_run.yaml
```

Then execute each task through its routed Layer Development Skill and update only the run state.

## Example 2 — Existing Agent Refactor

```text
Implement the approved refactor Manifest. Create a worktree, replay and archive the pre-change baseline before editing, preserve protected behavior, then execute the task DAG. Any unapproved behavior or parameter change must block and return to Feature Decomposition.
```

The final evidence must include old/new comparison, not only new unit tests.

## Example 3 — Repository Resolution

Manifest says `NEW`; current Registry and approved snapshot prove a compatible existing Tool.

```yaml
deviations:
  - type: repository-resolution
    item: tool.filter_series
    manifest_action: NEW
    standard_decision: reuse
    resolved: true
    reason: same frozen contract and acceptance
    evidence: [registry.record.yaml, approved snapshot, caller tests]
```

Mark the implementation task `skipped_reuse` only after its route, decision and evidence are recorded.

## Example 4 — Feature Contract Difference

Implementation reveals that sample rate must become user-visible instead of derived. This changes parameter exposure, so do not patch the Manifest or continue coding.

```text
BLOCKED: FEATURE_CONTRACT_CHANGE
Return to deepmine-feature-decomposition, update parameter_flow and acceptance, obtain approval and refreeze.
```

## Example 5 — Single-layer Review

```text
Review tool X against the active Tool standard; do not modify code.
```

Do not invoke this orchestrator. Use `.agents/skills/tool-development/SKILL.md` review mode directly.

## Example 6 — Small Bug

```text
Fix Operator X's off-by-one bug while preserving input/output, units, errors, parameters, callers and layer.
```

Use Operator Development directly. Escalate only if those constraints cannot be maintained.

## Example 7 — Final Verification

```bash
python scripts/verify_development_run.py \
  --manifest feature_manifest.frozen.yaml \
  --run .deepmine/development-runs/<name>/development_run.yaml \
  --repo <repo> --control-root <repo> \
  --run-control-gates --gate complete \
  --project-test 'python -m pytest -q -p no:cacheprovider'
```

A complete Gate accepts only `PASS`. An automated `PASS_WITH_CONDITIONS` remains conditional and cannot be relabeled PASS.
