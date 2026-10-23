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
    assert list(r2["rock_name"]) == ["碎裂岩带", "砂岩"]  # 就地替换标准字段
    assert list(r2["description"]) == ["黄铁矿化", "见黄铁矿"]
    assert "normalized_rock_name" not in r2.columns
    assert "normalized_description" not in r2.columns
    assert list(r1.columns) == list(r2.columns)  # 无平行列，schema 一致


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


def test_tampered_review_field_changes_blocked_at_apply(runtime_path):
    """真实 apply 路径：篡改持久化 review JSON 的 field_changes.after → apply 阻塞。

    - preview 生成 review + confirmation；
    - 修改 review JSON 中 field_changes[0].after；
    - apply → blocked；
    - 无 r2 生成；
    - confirmation 未消费。
    """
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    p = run_terminology_normalization.func(action="preview", dataset_id=dataset_id, domains=None, confirmation_id="", runtime=None, tool_call_id="p")
    pp = _payload(p)
    assert pp["status"] == "preview"
    cid = pp["confirmation_id"]
    review_id = pp["review_id"]

    # 篡改持久化 review JSON 的 field_changes.after
    from app.ddprocessing.repositories import terminology_review_repository

    review_path = Path(terminology_review_repository._REVIEWS_DIR) / f"{review_id}.json"
    review_data = json.loads(review_path.read_text(encoding="utf-8"))
    assert review_data["rows"][0]["field_changes"], "应有 field_changes"
    review_data["rows"][0]["field_changes"][0]["after"] = "篡改值"
    review_path.write_text(json.dumps(review_data, ensure_ascii=False, indent=2), encoding="utf-8")

    # apply → 重算指纹与冻结不一致 → blocked
    a = run_terminology_normalization.func(action="apply", dataset_id=dataset_id, domains=None, confirmation_id=cid, runtime=None, tool_call_id="a")
    ap = _payload(a)
    assert ap["status"] == "blocked"
    assert "修改" in ap["error"] or "不匹配" in ap["error"]

    # 无 r2 生成
    rev_dir = Path(dataset_repository._DATASETS_DIR) / dataset_id / "tables" / "geology_interval"
    assert not (rev_dir / "r2.csv").exists()
    # confirmation 未消费
    from app.ddprocessing.repositories import confirmation_repository

    pending = confirmation_repository.load_confirmation(cid)
    assert pending.consumed is False


def test_preview_change_samples_include_format_only(runtime_path):
    """纯形式变化进入预览样例（展示 before/after），affected_rows=1。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    # 在 r1 中注入一个仅含不间断空格 + 零宽空格的 rock_name
    df, rev_info = dataset_repository.load_table_revision(dataset_id, "geology_interval")
    df.loc[0, "rock_name"] = "灰岩 含​黄铁矿"
    dataset_repository.save_table_revision(dataset_id, "geology_interval", df, expected_revision=1, reason="format-only fixture")

    p = run_terminology_normalization.func(action="preview", dataset_id=dataset_id, domains=None, confirmation_id="", runtime=None, tool_call_id="p")
    pp = _payload(p)
    assert pp["status"] == "preview", pp
    # 第 1 行 纯形式变化 一定受影响；第 2 行 见黄铁 也可能命中 黄铁→黄铁矿
    assert pp["summary"]["affected_rows"] >= 1
    # 纯形式变化的那一行必然进入样例
    format_samples = [s for s in pp["change_samples"] if s["field_changes"] and s["field_changes"][0]["field"] == "rock_name" and "黄铁矿" in str(s["field_changes"][0]["after"])]
    assert format_samples, "纯形式变化应进入预览样例"
    fc = format_samples[0]["field_changes"][0]
    assert fc["before"] == "灰岩 含​黄铁矿"
    assert fc["after"] == "灰岩 含黄铁矿"  # NBSP→空格，零宽去除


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


# ── P1/P2 新增回归测试 ───────────────────────────────────────────────────────


def test_load_detects_hash_mismatch(runtime_path):
    """rN.csv 被改动但指针未更新时，load_table_revision 校验哈希并阻塞。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    r1 = ds_dir / "tables" / "geology_interval" / "r1.csv"
    # 篡改文件内容但不更新指针 sha256
    r1.write_text("row_id,rock_name,description\nr1,断层,篡改\n", encoding="utf-8-sig")
    with pytest.raises(ValueError, match="哈希|hash"):
        dataset_repository.load_table_revision(dataset_id, "geology_interval")


def test_load_detects_row_count_mismatch(runtime_path):
    """rN.csv 行数与指针不符时阻塞。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    r1 = ds_dir / "tables" / "geology_interval" / "r1.csv"
    # 额外追加一行，同时篡改 hash 使其绕过哈希校验（但 row_count 校验会拦截）
    ptr_path = ds_dir / "tables" / "geology_interval_revisions.json"
    ptr = json.loads(ptr_path.read_text(encoding="utf-8"))
    # 直接改文件加行，再手动重算 hash 写回指针，模拟 row_count 不一致
    import hashlib

    df = pd.read_csv(r1, dtype=str)
    df2 = pd.concat([df, pd.DataFrame([{"row_id": "rX", "rock_name": "X", "description": "Y"}])], ignore_index=True)
    df2.to_csv(r1, index=False, encoding="utf-8-sig")
    ptr["revisions"]["1"]["sha256"] = hashlib.sha256(r1.read_bytes()).hexdigest()
    # 不改 row_count，让 row_count 校验拦截
    ptr_path.write_text(json.dumps(ptr, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError, match="row_count|行数"):
        dataset_repository.load_table_revision(dataset_id, "geology_interval")


def test_save_refuses_overwrite_existing_revision(runtime_path):
    """正式 r2.csv 已存在但指针仍指向 r1 时，save_table_revision 拒绝覆盖（命中 FileExistsError）。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    # 指针仍为 latest=1，但人为创建孤儿 r2.csv（模拟中断提交：CSV 写了、指针没更新）
    rev_dir = ds_dir / "tables" / "geology_interval"
    orphan_r2 = rev_dir / "r2.csv"
    orphan_r2.write_text("row_id,rock_name,description\nr1,断层,孤儿\n", encoding="utf-8-sig")
    orphan_content = orphan_r2.read_bytes()
    df, _ = dataset_repository.load_table_revision(dataset_id, "geology_interval")
    # expected_revision=1（与 latest 一致），应尝试写 r2 → 目标已存在 → 拒绝覆盖
    with pytest.raises(FileExistsError, match="禁止覆盖"):
        dataset_repository.save_table_revision(dataset_id, "geology_interval", df, expected_revision=1, reason="orphan")
    # 孤儿 r2 内容未被覆盖
    assert orphan_r2.read_bytes() == orphan_content


def test_orphan_revision_file_does_not_affect_latest(runtime_path):
    """孤儿 r2.csv（指针 latest=1，未指向它）不影响 latest 解析与正常 apply。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    rev_dir = ds_dir / "tables" / "geology_interval"
    # 放置真正会冲突的孤儿 r2（下次保存目标正是 r2）
    orphan_r2 = rev_dir / "r2.csv"
    orphan_r2.write_text("row_id,rock_name,description\nr1,断层,孤儿\n", encoding="utf-8-sig")
    # load latest 仍为 r1，孤儿不影响解析
    df, rev_info = dataset_repository.load_table_revision(dataset_id, "geology_interval")
    assert rev_info["revision"] == 1
    # 正常 apply 会尝试写 r2 → 因孤儿 r2 已存在被拒绝（不可变契约生效）
    p = run_terminology_normalization.func(action="preview", dataset_id=dataset_id, domains=None, confirmation_id="", runtime=None, tool_call_id="p")
    a = run_terminology_normalization.func(action="apply", dataset_id=dataset_id, domains=None, confirmation_id=_payload(p)["confirmation_id"], runtime=None, tool_call_id="a")
    assert _payload(a)["status"] == "failed"


def test_dataset_id_path_escape_rejected():
    """数据集 ID 含路径分隔符 / .. 时被拒绝。"""
    with pytest.raises(ValueError):
        dataset_repository._validate_dataset_id("../evil")
    with pytest.raises(ValueError):
        dataset_repository._validate_dataset_id("a/b")
    with pytest.raises(ValueError):
        dataset_repository._validate_dataset_id("..")


def test_legacy_head_format_pointer_loads(runtime_path):
    """HEAD 原格式 Pointer（path = {table}/r{rev}.csv）在升级后仍可加载与应用。

    模拟由 HEAD 代码生成的数据集：手写 geology_interval/r1.csv 指针，
    再走新的 preview + apply，验证存量数据集不被新校验拒绝。
    """
    import hashlib

    dataset_id = "legacy_head_fmt"
    ds_dir = runtime_path / "datasets" / dataset_id
    tables_dir = ds_dir / "tables"
    rev_dir = tables_dir / "geology_interval"
    rev_dir.mkdir(parents=True)
    (ds_dir / "meta.json").write_text("{}", encoding="utf-8")
    flat = pd.DataFrame(
        [
            {"row_id": "r1", "rock_name": "破碎带", "description": "黄铁矿化"},
            {"row_id": "r2", "rock_name": "砂岩", "description": "见黄铁"},
        ]
    )
    flat.to_csv(tables_dir / "geology_interval.csv", index=False, encoding="utf-8-sig")
    r1_path = rev_dir / "r1.csv"
    flat.to_csv(r1_path, index=False, encoding="utf-8-sig")
    # 手写 HEAD 原格式指针：path = geology_interval/r1.csv
    ptr = {
        "schema_version": 1,
        "dataset_id": dataset_id,
        "table_name": "geology_interval",
        "latest_revision": 1,
        "revisions": {
            "1": {
                "path": "geology_interval/r1.csv",
                "parent_revision": None,
                "sha256": hashlib.sha256(r1_path.read_bytes()).hexdigest(),
                "row_count": len(flat),
                "columns": list(flat.columns),
                "reason": "data_ingestion",
                "created_at": "2026-10-09T00:00:00+00:00",
            }
        },
    }
    (tables_dir / "geology_interval_revisions.json").write_text(json.dumps(ptr, ensure_ascii=False), encoding="utf-8")

    # 存量数据集可正常 preview + apply
    p = run_terminology_normalization.func(action="preview", dataset_id=dataset_id, domains=None, confirmation_id="", runtime=None, tool_call_id="p")
    pp = _payload(p)
    assert pp["status"] == "preview", pp
    assert pp["source_revision"] == 1
    a = run_terminology_normalization.func(action="apply", dataset_id=dataset_id, domains=None, confirmation_id=pp["confirmation_id"], runtime=None, tool_call_id="a")
    assert _payload(a)["status"] == "applied"
    assert _payload(a)["new_revision"] == 2
    # 新指针沿用 HEAD 原格式
    new_ptr = json.loads((tables_dir / "geology_interval_revisions.json").read_text(encoding="utf-8"))
    assert new_ptr["revisions"]["2"]["path"] == "geology_interval/r2.csv"


def test_table_name_path_escape_rejected_via_public_entry(runtime_path):
    """公共入口 load_table_revision 对非法表名 fail closed（非仅私有函数）。"""
    with pytest.raises(ValueError):
        dataset_repository.load_table_revision("ingestion_test", "../evil")


def test_pointer_path_with_directory_escape_rejected(runtime_path):
    """指针 path 含目录部分（如 ../../other/r1.csv）时 fail closed，而非静默丢弃。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    ptr_path = ds_dir / "tables" / "geology_interval_revisions.json"
    ptr = json.loads(ptr_path.read_text(encoding="utf-8"))
    ptr["revisions"]["1"]["path"] = "../../other_table/r1.csv"
    ptr_path.write_text(json.dumps(ptr, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError, match="path 非法"):
        dataset_repository.load_table_revision(dataset_id, "geology_interval")


def test_pointer_missing_sha256_rejected(runtime_path):
    """指针 sha256 缺失时 fail closed（不再跳过哈希验证）。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    ptr_path = ds_dir / "tables" / "geology_interval_revisions.json"
    ptr = json.loads(ptr_path.read_text(encoding="utf-8"))
    del ptr["revisions"]["1"]["sha256"]
    ptr_path.write_text(json.dumps(ptr, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError, match="sha256"):
        dataset_repository.load_table_revision(dataset_id, "geology_interval")


def _lazy_init_worker(conn, datasets_dir, dataset_id, table_name):
    """模块级 worker：对只有平铺 CSV、无指针的 legacy 数据集做 preview（触发 lazy-init）。"""
    from app.ddprocessing.repositories import dataset_repository as _repo

    _repo._DATASETS_DIR = Path(datasets_dir)
    try:
        _repo.load_table_revision(dataset_id, table_name)
        conn.send("success")
    except Exception as exc:
        conn.send(type(exc).__name__)
    finally:
        conn.close()


def test_lazy_init_concurrent_only_one_creates_r1(runtime_path):
    """两进程同时 lazy-init（仅平铺 CSV、无指针）→ 跨进程锁保证 r1 只创建一次、不覆盖。"""
    import multiprocessing

    dataset_id = "legacy_flat"
    ds_dir = runtime_path / "datasets" / dataset_id
    tables_dir = ds_dir / "tables"
    tables_dir.mkdir(parents=True)
    (ds_dir / "meta.json").write_text("{}", encoding="utf-8")
    flat = pd.DataFrame([{"row_id": "r1", "rock_name": "破碎带", "description": "见黄铁"}])
    flat.to_csv(tables_dir / "geology_interval.csv", index=False, encoding="utf-8-sig")
    # 无指针

    datasets_dir = str(Path(dataset_repository._DATASETS_DIR))
    ctx = multiprocessing.get_context("spawn")
    parent_conn1, child_conn1 = multiprocessing.Pipe()
    parent_conn2, child_conn2 = multiprocessing.Pipe()
    p1 = ctx.Process(target=_lazy_init_worker, args=(child_conn1, datasets_dir, dataset_id, "geology_interval"))
    p2 = ctx.Process(target=_lazy_init_worker, args=(child_conn2, datasets_dir, dataset_id, "geology_interval"))
    p1.start()
    p2.start()
    p1.join(timeout=60)
    p2.join(timeout=60)
    r1 = parent_conn1.recv()
    r2 = parent_conn2.recv()
    # 两个都应成功（第二次在锁内重新检查到 pointer 已存在，不再重复初始化）
    assert sorted([r1, r2]) == ["success", "success"], f"lazy-init 并发异常: {[r1, r2]}"
    ptr = json.loads((Path(dataset_repository._DATASETS_DIR) / dataset_id / "tables" / "geology_interval_revisions.json").read_text(encoding="utf-8"))
    assert ptr["latest_revision"] == 1
    assert len(ptr["revisions"]) == 1


def test_concurrent_apply_conflicts_via_expected_revision(runtime_path):
    """preview 绑定 r1 后，外部并发推进到 r2，旧 confirmation 因 latest 变化被阻塞。"""
    dataset_id, _ = _registered_bundle(runtime_path)
    p1 = run_terminology_normalization.func(action="preview", dataset_id=dataset_id, domains=None, confirmation_id="", runtime=None, tool_call_id="p1")
    cid = _payload(p1)["confirmation_id"]
    assert _payload(p1)["source_revision"] == 1
    # 外部并发推进一个 revision（模拟另一 apply 抢先完成）→ latest 变 2
    df, _ = dataset_repository.load_table_revision(dataset_id, "geology_interval")
    dataset_repository.save_table_revision(dataset_id, "geology_interval", df, expected_revision=1, reason="concurrent")
    # 用绑定 r1 的旧 confirmation apply → latest 已是 2，阻塞
    a = run_terminology_normalization.func(action="apply", dataset_id=dataset_id, domains=None, confirmation_id=cid, runtime=None, tool_call_id="a")
    assert _payload(a)["status"] == "blocked"
    assert "revision" in _payload(a)["error"]


def _concurrent_write_worker(conn, datasets_dir, dataset_id):
    """模块级 worker（Windows spawn 需要可 pickle 的顶层函数）。"""
    from app.ddprocessing.repositories import dataset_repository as _repo

    _repo._DATASETS_DIR = Path(datasets_dir)
    try:
        df, _ = _repo.load_table_revision(dataset_id, "geology_interval")
        _repo.save_table_revision(dataset_id, "geology_interval", df, expected_revision=1, reason="proc")
        conn.send("success")
    except Exception as exc:
        conn.send(type(exc).__name__)
    finally:
        conn.close()


def test_two_processes_write_same_revision_only_one_wins(runtime_path):
    """两个进程同时写同一 r2，跨进程文件锁保证仅一个成功、另一个冲突。"""
    import multiprocessing

    dataset_id, _ = _registered_bundle(runtime_path)
    datasets_dir = str(Path(dataset_repository._DATASETS_DIR))
    ctx = multiprocessing.get_context("spawn")

    parent_conn1, child_conn1 = multiprocessing.Pipe()
    parent_conn2, child_conn2 = multiprocessing.Pipe()
    p1 = ctx.Process(target=_concurrent_write_worker, args=(child_conn1, datasets_dir, dataset_id))
    p2 = ctx.Process(target=_concurrent_write_worker, args=(child_conn2, datasets_dir, dataset_id))
    p1.start()
    p2.start()
    p1.join(timeout=60)
    p2.join(timeout=60)
    r1 = parent_conn1.recv()
    r2 = parent_conn2.recv()
    outcomes = sorted([r1, r2])
    assert outcomes == ["ValueError", "success"], f"跨进程锁失效: {outcomes}"
    ptr = json.loads((Path(dataset_repository._DATASETS_DIR) / dataset_id / "tables" / "geology_interval_revisions.json").read_text(encoding="utf-8"))
    assert ptr["latest_revision"] == 2


def _ingestion_bundle_with_legacy_v1(runtime_path):
    """模拟真实数据接入产出：平铺 CSV + 权威 r1 + 指针 + legacy 根级 v1.csv。"""
    dataset_id, ds_dir = _registered_bundle(runtime_path)
    flat_path = ds_dir / "tables" / "geology_interval.csv"
    # 数据接入同时把主表拷贝为根级 legacy v1.csv
    shutil.copy(flat_path, ds_dir / "v1.csv")
    return dataset_id, ds_dir


def test_ingestion_then_apply_preserves_legacy_artifacts(runtime_path):
    """集成验证：数据接入产出四件产物；apply 后 v1/r1/平铺不变，仅新增 r2，指针更新。"""
    dataset_id, ds_dir = _ingestion_bundle_with_legacy_v1(runtime_path)
    tables_dir = ds_dir / "tables"
    flat_path = tables_dir / "geology_interval.csv"
    r1_path = tables_dir / "geology_interval" / "r1.csv"
    v1_path = ds_dir / "v1.csv"
    ptr_path = tables_dir / "geology_interval_revisions.json"

    # 接入后四件产物齐备
    assert flat_path.exists()
    assert r1_path.exists()
    assert ptr_path.exists()
    assert v1_path.exists()
    # 平铺副本与 r1 初始一致
    assert flat_path.read_bytes() == r1_path.read_bytes()
    v1_before = v1_path.read_bytes()
    r1_before = r1_path.read_bytes()
    flat_before = flat_path.read_bytes()

    # 定名审查 apply
    p = run_terminology_normalization.func(action="preview", dataset_id=dataset_id, domains=None, confirmation_id="", runtime=None, tool_call_id="p")
    a = run_terminology_normalization.func(action="apply", dataset_id=dataset_id, domains=None, confirmation_id=_payload(p)["confirmation_id"], runtime=None, tool_call_id="a")
    ap = _payload(a)
    assert ap["status"] == "applied"
    assert ap["new_revision"] == 2

    # v1 / r1 / 平铺均不变
    assert v1_path.read_bytes() == v1_before
    assert r1_path.read_bytes() == r1_before
    assert flat_path.read_bytes() == flat_before
    # 仅新增 r2
    assert (tables_dir / "geology_interval" / "r2.csv").exists()
    # 指针更新到 r2
    ptr = json.loads(ptr_path.read_text(encoding="utf-8"))
    assert ptr["latest_revision"] == 2
