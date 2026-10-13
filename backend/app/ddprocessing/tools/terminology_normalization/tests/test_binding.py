from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

import pandas as pd
import pytest

from app.ddprocessing.repositories import (
    confirmation_repository,
    dataset_repository,
    terminology_review_repository,
)
from app.ddprocessing.tools.terminology_normalization import (
    binding as binding_module,
)
from app.ddprocessing.tools.terminology_normalization import (
    run_terminology_normalization,
)


def _payload(command):
    return json.loads(command.update["messages"][0].content)


@pytest.fixture
def runtime_path():
    path = Path(__file__).parent / "_runtime" / uuid.uuid4().hex
    path.mkdir(parents=True)
    try:
        yield path
    finally:
        shutil.rmtree(path)


def _registered_dataset(runtime_path):
    dataset_id = "ingestion_test"
    dataset_dir = runtime_path / "datasets" / dataset_id
    dataset_dir.mkdir(parents=True)
    (dataset_dir / "meta.json").write_text("{}", encoding="utf-8")
    pd.DataFrame(
        [
            {"row_id": "r1", "rock_name": "破碎带", "description": "黄铁矿化"},
            {"row_id": "r2", "rock_name": "砂岩", "description": "见黄铁"},
        ]
    ).to_csv(dataset_dir / "v1.csv", index=False, encoding="utf-8-sig")
    return dataset_id, dataset_dir


def test_preview_then_confirmed_apply_creates_new_version(runtime_path, monkeypatch):
    monkeypatch.setattr(dataset_repository, "_DATASETS_DIR", runtime_path / "datasets")
    monkeypatch.setattr(confirmation_repository, "_CONFIRMATIONS_DIR", runtime_path / "confirmations")
    monkeypatch.setattr(terminology_review_repository, "_REVIEWS_DIR", runtime_path / "reviews")
    dataset_id, dataset_dir = _registered_dataset(runtime_path)

    preview = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="preview-call",
    )
    preview_payload = _payload(preview)

    assert preview_payload["status"] == "preview"
    assert preview_payload["summary"]["term_replacement_count"] == 2
    assert len(preview_payload["normalized_fingerprint"]) == 64
    assert not (dataset_dir / "v2.csv").exists()

    # 预览输出含 原始定名↔规范化定名 对照字段
    samples = preview_payload["change_samples"]
    assert samples, "preview 应返回代表性差异样例"
    first = samples[0]
    for key in ("row_id", "original_rock_name", "normalized_rock_name", "original_description", "normalized_description", "changes"):
        assert key in first, f"preview 样例缺少对照字段 {key}"
    assert first["original_rock_name"] in ("破碎带", "砂岩")
    assert first["normalized_rock_name"] in ("碎裂岩带", "砂岩")

    applied = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=preview_payload["confirmation_id"],
        runtime=None,
        tool_call_id="apply-call",
    )
    applied_payload = _payload(applied)

    assert applied_payload["status"] == "applied"
    assert applied_payload["new_version"] == 2
    assert applied_payload["normalized_fingerprint"] == preview_payload["normalized_fingerprint"]
    result = pd.read_csv(dataset_dir / "v2.csv", dtype=str)
    assert list(result["rock_name"]) == ["破碎带", "砂岩"]
    assert list(result["normalized_rock_name"]) == ["碎裂岩带", "砂岩"]
    assert list(result["normalized_description"]) == ["黄铁矿化", "见黄铁矿"]

    replay = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=preview_payload["confirmation_id"],
        runtime=None,
        tool_call_id="replay-call",
    )
    assert _payload(replay)["status"] == "blocked"
    assert not (dataset_dir / "v3.csv").exists()


def test_apply_without_preview_is_blocked():
    result = run_terminology_normalization.func(
        action="apply",
        dataset_id="ingestion_test",
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="call",
    )

    assert _payload(result)["status"] == "blocked"


def test_applied_snapshot_is_reported_when_audit_status_update_fails(runtime_path, monkeypatch):
    monkeypatch.setattr(dataset_repository, "_DATASETS_DIR", runtime_path / "datasets")
    monkeypatch.setattr(confirmation_repository, "_CONFIRMATIONS_DIR", runtime_path / "confirmations")
    monkeypatch.setattr(terminology_review_repository, "_REVIEWS_DIR", runtime_path / "reviews")
    dataset_id, dataset_dir = _registered_dataset(runtime_path)
    preview = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="preview-call",
    )
    confirmation_id = _payload(preview)["confirmation_id"]
    monkeypatch.setattr(
        binding_module,
        "mark_terminology_review_applied",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError("audit unavailable")),
    )

    applied = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=confirmation_id,
        runtime=None,
        tool_call_id="apply-call",
    )

    payload = _payload(applied)
    assert payload["status"] == "applied_with_audit_warning"
    assert payload["new_version"] == 2
    assert (dataset_dir / "v2.csv").exists()
