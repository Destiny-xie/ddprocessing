# Development Planning

## Goal

Resolve Frozen design intent against current repository facts without rewriting the Manifest.

## Planning Record

For each `operators[]`, `tools[]` and `skills[]` element, write only to `development_run.yaml`:

| Field | Meaning |
|---|---|
| manifest_ref | Frozen design element name |
| manifest_action | KEEP/REUSE/EXTEND/NEW/MOVE/SPLIT/MERGE/RENAME/REFACTOR/DELETE |
| standard_decision | Exact legal value from the active Shared/layer decision contract |
| target_id/version/paths | Actual repository object resolved through discovery |
| reason/evidence | Registry, Spec, snapshot, caller and Rule evidence |
| requires_approval | Active control-system Gate requirement |

Do not infer fixed paths from layer names.

## Resolution Rules

### Same resolution

When repository discovery supports the Manifest action, bind the target and proceed.

### NEW resolves to reuse/extend/compose

Continue only when the resolution preserves Capability, target layer, public semantics, parameter exposure/defaults, side effects, acceptance and protected behavior. Record a `repository-resolution` deviation with evidence.

### REUSE target is absent or incompatible

Repeat discovery. A new capability or major version may proceed only when the Frozen feature contract stays unchanged and the V1.2+ control system permits it. Otherwise block.

### Layer allocation conflicts with active boundaries

Do not implement around the conflict. A change to the target layer or public contract is a `feature-contract` deviation and must return to Feature Decomposition. A justified standards exception enters the repository governance Gate.

## Task DAG

Preserve Manifest task IDs and `depends_on`. Do not impose a conventional operator→tool→skill order. A task may become `skipped_reuse` only after a legal standard decision and evidence are recorded.

The Manifest owns the DAG. The development run owns task status and actual execution order.
