# Changelog

## v1.1 — 2026-08-17

- Consume Frozen FeatureManifest v2.2 and `decomposition.*` instead of legacy `feature.*`.
- Validate structured HITL, refactor double gates, semantic design digest and control/adoption drift before code changes.
- Separate immutable Manifest design state from mutable `development_run.yaml` execution state.
- Validate layer decisions against the active Shared decision contract.
- Preserve exact `PASS / PASS_WITH_CONDITIONS / BLOCKED / FAIL` Gate semantics.
- Add worktree-first refactor execution and scenario-based entry routing.
