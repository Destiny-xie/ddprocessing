# Refactor Execution

## Baseline Before Change

For `decomposition.mode=refactor_existing`, record before modification:

- repository commit and dirty state;
- original public entrypoints and versions;
- replayable input or fixture identifiers;
- command, environment and dependency facts;
- output, metric, hash or snapshot evidence;
- the mapping to Frozen protected behavior, tests disposition and success criteria.

If the required legacy behavior cannot be reproduced, return `BLOCKED`; do not claim semantic equivalence from code reading alone.

## Isolation

Use this order:

1. independent `git worktree`;
2. independent branch;
3. controlled patch pinned to a pre-change commit/hash;
4. physical copy only when reliable version control is unavailable or side-by-side delivery is explicitly required.

The development environment must remain attached to the real Registry, checkers, CI and callers.

## Mapping

Manifest actions are design migration intent, not implementation commands. Resolve every target through the active Layer Development Skill and Shared decision contract.

## Behavior Policy

Allowed behavior changes come only from:

- the Frozen Manifest;
- a newly approved and refrozen Manifest;
- repository resolution that preserves the complete feature contract.

“Cleaner architecture”, “better algorithm” and “obvious legacy bug” are not approval.

## Regression

Use the same baseline input and the Frozen tolerance, fields, errors, artifacts and side-effect semantics. On failure, fix the implementation, prove an already-approved change, or block; never loosen the criterion in the development run.
