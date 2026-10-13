#!/usr/bin/env python3
"""Shared FeatureManifest v2.2 semantic digest helpers."""
from __future__ import annotations

import copy
import hashlib
import json
from typing import Any

MANIFEST_VERSION = "2.2"
CONTRACT = "deepmine.feature-manifest"


def canonical_payload(manifest: dict[str, Any]) -> bytes:
    clone = copy.deepcopy(manifest)
    handoff = clone.setdefault("handoff", {})
    handoff["design_digest"] = None
    return json.dumps(
        clone,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def semantic_digest(manifest: dict[str, Any]) -> str:
    return "sha256:" + hashlib.sha256(canonical_payload(manifest)).hexdigest()
