# Task Execution

## Layer Dispatch

For an Operator, Tool or Skill task:

1. read root and nearest applicable `AGENTS.md`;
2. load the routed `.agents/skills/<layer>-development/SKILL.md` whose digest was frozen;
3. perform layer discovery and obtain a legal decision from the active Shared decision contract;
4. execute the layer's full contract-first workflow.

Do not hard-code decision values in this orchestrator. The current machine contract is authoritative.

## Required Loop

```text
discover → decide → contract first → implement
→ check current state → necessary generate → review diff
→ check again → capability/scenario/caller regression
```

`generate` is allowed only after the authoritative source or contract has deliberately changed. It is not the first response to an unexplained checker failure.

## Supporting Tasks

- **test**: bind to the affected layer and Feature success criterion; do not create a fourth development standard.
- **registry**: modify only the governance source allowed by V1.2+; generated manifests, ImplementationFacts and candidate snapshots remain checker-derived.
- **integration/docs/migration/other**: obey root and affected-layer rules. Reclassify the task if it actually introduces a public Operator, Tool or Skill.

## Run Status

Only `development_run.yaml` uses:

`pending | in_progress | done | skipped_reuse | blocked | failed`.

`done` requires an execution route, legal decision where applicable, evidence, required tests and approvals. A completed task cannot precede an incomplete dependency.

## Whole-feature Gate

Layer PASS does not imply Feature PASS. After all runnable tasks:

1. verify each Frozen success criterion;
2. execute caller and integration regression;
3. execute the automated Gate and preserve `PASS_WITH_CONDITIONS` exactly;
4. execute the complete Gate before final PASS;
5. verify `development_run.yaml` against the unchanged Frozen Manifest and pinned control files.
