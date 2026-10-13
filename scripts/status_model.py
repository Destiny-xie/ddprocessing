#!/usr/bin/env python3
"""Shared verification status aggregation and gate policy."""
from __future__ import annotations

STATUSES = ("PASS", "PASS_WITH_CONDITIONS", "BLOCKED", "FAIL")
_SEVERITY = {status: index for index, status in enumerate(STATUSES)}


def aggregate_status(statuses: list[str]) -> str:
    """Return the most severe status without collapsing review conditions."""
    if not statuses:
        return "BLOCKED"
    unknown = [status for status in statuses if status not in _SEVERITY]
    if unknown:
        raise ValueError(f"unknown verification status: {unknown}")
    return max(statuses, key=_SEVERITY.__getitem__)


def gate_exit_code(status: str, gate: str) -> int:
    """Map an exact status to a policy-specific process exit code.

    automated: PASS_WITH_CONDITIONS is allowed to continue because all blocking
    automated checks passed, but the exact status remains visible.
    complete: only PASS is accepted; unresolved review/approval conditions fail.
    """
    if status not in _SEVERITY:
        raise ValueError(f"unknown verification status: {status}")
    if gate not in {"automated", "complete"}:
        raise ValueError(f"unknown gate policy: {gate}")
    if status == "PASS":
        return 0
    if status == "PASS_WITH_CONDITIONS":
        return 0 if gate == "automated" else 2
    if status == "BLOCKED":
        return 3
    return 1
