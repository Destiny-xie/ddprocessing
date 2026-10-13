# Control System Integration

## Purpose

Use the target repository's active DeepMine Coding Agent Control System. Do not bundle or reinterpret a stale copy of its rules.

## Four Bound Surfaces

A Frozen v2.2 handoff pins:

1. root architecture instructions, normally `AGENTS.md`;
2. Shared decision, enforcement and Meta contracts;
3. involved layer rules, load-map and Development Skill;
4. effective checker adoption config and the real code roots it inspects.

File existence is insufficient. Every pinned record must retain its path and SHA-256 digest, and every routed checker root must exist and must not still be `examples/*`.

## Scope and Precedence

Read root `AGENTS.md` and the nearest applicable `AGENTS.md` for each target path. A deeper instruction file may specialize the root within its directory scope; it must not be ignored because the root was already read.

Then load the route frozen in `standards_baseline.<layer>.route`, but use the repository file currently at that exact path only when its digest still matches. The Shared `decision-contract.yaml` is the machine authority for legal layer decisions.

## Handoff Gate

`init_development_run.py` blocks before code changes when any of these is true:

- Manifest is not v2.2 or not frozen;
- semantic `design_digest` is invalid;
- structured BLOCKING_HITL approval or refactor Gate is missing;
- architecture/Shared/layer/adoption digest drift exists;
- the routed checker config is absent, its real root is missing, or it points to `examples/*`;
- task DAG is invalid or contains execution status inside the Manifest.

Do not downgrade these failures to warnings.

## No-copy Policy

Do not copy `standards/`, Layer Development Skills or checkers into this Skill. Their current repository versions are the implementation authority. This Skill pins and verifies them; it does not become a second source.

## Version Policy

V1.2 is the minimum strong-handoff baseline. Later compatible versions are allowed when the exact paths and contracts required by the Frozen Manifest still exist. If the newer control system changes those contracts, return to Feature Decomposition, rebind and refreeze.
