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


def _registered_bundle(runtime_path):
    """构造一个带 geology_interval 表级 revision 的注册数据集（r1 已初始化）。"""
    dataset_id = "ingestion_test"
    ds_dir = runtime_path / "datasets" / dataset_id
    tables_dir = ds_dir / "tables"
    tables_dir.mkdir(parents=True)
    (ds_dir / "meta.json").write_text("{}", encoding="utf-8")
    flat = pd.DataFrame(
        [
            {"row_id": "r1", "rock_name": "破碎带", "description": "黄铁矿化"},
            {"row_id": "r2", "rock_name": "砂岩", "description": "见黄铁"},
        ]
    )
    flat.to_csv(tables_dir / "geology_interval.csv", index=False, encoding="utf-8-sig")
    # 通过 save_table_revision(expected_revision=0) 初始化 r1
    dataset_repository.save_table_revision(dataset_id, "geology_interval", flat, expected_revision=0, reason="data_ingestion")
    return dataset_id, ds_dir


@pytest.fixture(autouse=True)
def _monkeypatch_repos(runtime_path, monkeypatch):
    monkeypatch.setattr(dataset_repository, "_DATASETS_DIR", runtime_path / "datasets")
    monkeypatch.setattr(confirmation_repository, "_CONFIRMATIONS_DIR", runtime_path / "confirmations")
    monkeypatch.setattr(terminology_review_repository, "_REVIEWS_DIR", runtime_path / "reviews")


def test_preview_reads_table_r1_not_root_v1(runtime_path):
    """preview 明确读取 tables/geology_interval/r1.csv，不依赖根 v1.csv。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    # 根目录不创建 v1.csv，确保 preview 不走根级加载
    preview = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p",
    )
    payload = _payload(preview)
    assert payload["status"] == "preview"
    assert payload["table_name"] == "geology_interval"
    assert payload["source_revision"] == 1
    assert not (ds_dir / "v1.csv").exists()


def test_preview_blocked_when_table_missing(runtime_path):
    """表不存在时返回 blocked，不回退 fixture。"""
    result = run_terminology_normalization.func(
        action="preview",
        dataset_id="missing_ds",
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p",
    )
    assert _payload(result)["status"] == "blocked"


def test_apply_creates_r2_and_preserves_r1(runtime_path):
    """apply 生成 geology_interval r2，r1 不变，其他五表不产生。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    preview = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p",
    )
    cid = _payload(preview)["confirmation_id"]
    applied = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=cid,
        runtime=None,
        tool_call_id="a",
    )
    ap = _payload(applied)
    assert ap["status"] == "applied"
    assert ap["table_name"] == "geology_interval"
    assert ap["source_revision"] == 1
    assert ap["new_revision"] == 2

    r1 = pd.read_csv(ds_dir / "tables" / "geology_interval" / "r1.csv", dtype=str)
    r2 = pd.read_csv(ds_dir / "tables" / "geology_interval" / "r2.csv", dtype=str)
    assert list(r1["rock_name"]) == ["破碎带", "砂岩"]  # r1 不变
    assert "normalized_rock_name" not in r1.columns
    assert list(r2["rock_name"]) == ["破碎带", "砂岩"]  # 原列保留
    assert list(r2["normalized_rock_name"]) == ["碎裂岩带", "砂岩"]
    assert list(r2["normalized_description"]) == ["黄铁矿化", "见黄铁矿"]


def test_root_v1_not_generated_by_apply(runtime_path):
    """apply 不生成根级 v1/v2，不动根目录。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    preview = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p",
    )
    applied = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=_payload(preview)["confirmation_id"],
        runtime=None,
        tool_call_id="a",
    )
    assert _payload(applied)["status"] == "applied"
    assert not (ds_dir / "v1.csv").exists()
    assert not (ds_dir / "v2.csv").exists()


def test_second_preview_reads_r2(runtime_path):
    """第二次 preview 读取 latest（r2），source_revision=2。"""
    dataset_id, _ = _registered_bundle(runtime_path)
    p1 = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p1",
    )
    a = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=_payload(p1)["confirmation_id"],
        runtime=None,
        tool_call_id="a",
    )
    assert _payload(a)["new_revision"] == 2
    p2 = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p2",
    )
    assert _payload(p2)["source_revision"] == 2


def test_same_lexicon_second_preview_no_changes(runtime_path):
    """同一词典再次 preview 返回 no_changes，不产生 r3。"""
    dataset_id, _ = _registered_bundle(runtime_path)
    p1 = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p1",
    )
    a = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=_payload(p1)["confirmation_id"],
        runtime=None,
        tool_call_id="a",
    )
    assert _payload(a)["status"] == "applied"
    p2 = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p2",
    )
    assert _payload(p2)["status"] == "no_changes"
    # 指针 latest 仍为 2
    ptr = json.loads((Path(dataset_repository._DATASETS_DIR) / dataset_id / "tables" / "geology_interval_revisions.json").read_text(encoding="utf-8"))
    assert ptr["latest_revision"] == 2


def test_apply_blocked_when_latest_changed_after_preview(runtime_path):
    """preview 后 latest revision 变化，旧 confirmation 被阻塞。"""
    dataset_id, _ = _registered_bundle(runtime_path)
    p1 = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p1",
    )
    cid = _payload(p1)["confirmation_id"]
    # 模拟 preview 后 latest 变化：直接再写入一个新 revision
    df, _ = dataset_repository.load_table_revision(dataset_id, "geology_interval")
    dataset_repository.save_table_revision(dataset_id, "geology_interval", df, expected_revision=1, reason="simulated_concurrent")
    applied = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=cid,
        runtime=None,
        tool_call_id="a",
    )
    assert _payload(applied)["status"] == "blocked"
    assert "revision" in _payload(applied)["error"]


def test_confirmation_replay_no_r3(runtime_path):
    """确认单重放不产生 r3。"""
    dataset_id, _ = _registered_bundle(runtime_path)
    p1 = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p1",
    )
    cid = _payload(p1)["confirmation_id"]
    a1 = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=cid,
        runtime=None,
        tool_call_id="a1",
    )
    assert _payload(a1)["new_revision"] == 2
    a2 = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=cid,
        runtime=None,
        tool_call_id="a2",
    )
    assert _payload(a2)["status"] == "blocked"
    rev_dir = Path(dataset_repository._DATASETS_DIR) / dataset_id / "tables" / "geology_interval"
    assert not (rev_dir / "r3.csv").exists()


def test_corrupt_pointer_fails_closed(runtime_path):
    """revision 指针损坏时 fail closed。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    ptr_path = ds_dir / "tables" / "geology_interval_revisions.json"
    ptr_path.write_text("{ not json", encoding="utf-8")
    result = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p",
    )
    assert _payload(result)["status"] == "blocked"
    assert "损坏" in _payload(result)["error"]


def test_active_dataset_version_not_modified(runtime_path):
    """apply 不更新 active_dataset_version。"""
    dataset_id, _ = _registered_bundle(runtime_path)
    p1 = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p1",
    )
    a = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=_payload(p1)["confirmation_id"],
        runtime=None,
        tool_call_id="a",
    )
    update = a.update
    assert "active_dataset_version" not in update


def test_review_tracks_source_applied_revision(runtime_path):
    """审查记录可追溯 source/applied revision 与 hash。"""
    dataset_id, _ = _registered_bundle(runtime_path)
    p1 = run_terminology_normalization.func(
        action="preview",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id="",
        runtime=None,
        tool_call_id="p1",
    )
    review_id = _payload(p1)["review_id"]
    a = run_terminology_normalization.func(
        action="apply",
        dataset_id=dataset_id,
        domains=None,
        confirmation_id=_payload(p1)["confirmation_id"],
        runtime=None,
        tool_call_id="a",
    )
    assert _payload(a)["status"] == "applied"
    review = terminology_review_repository.load_terminology_review(review_id)
    assert review.source_table == "geology_interval"
    assert review.source_revision == 1
    assert review.applied_revision == 2
    assert review.source_artifact_hash
    assert review.applied_artifact_hash
    assert review.source_artifact_hash != review.applied_artifact_hash
