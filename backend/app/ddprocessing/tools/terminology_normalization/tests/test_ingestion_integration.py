"""真实数据接入 → 定名审查 集成测试。

通过 monkeypatch.chdir 把相对 ``.deer-flow/`` 隔离到临时目录，
直接调用真实的 run_data_ingestion Tool 解析 ZK3002 DOCX 文件，
验证数据接入产出四件产物（平铺 CSV / r1.csv / revisions.json / v1.csv），
再调用 run_terminology_normalization 验证 apply 后 legacy 产物不变、仅新增 r2、指针更新。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[6]
_TEST_DATA = _REPO_ROOT / "test_data"


def _payload(command):
    return json.loads(command.update["messages"][0].content)


@pytest.fixture
def ingest_env(tmp_path, monkeypatch):
    """chdir 到临时目录，使 .deer-flow 相对路径全部落在 tmp 下。"""
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _docx_paths():
    return [
        str(_TEST_DATA / "ZK3002钻孔分层综合描述表.docx"),
        str(_TEST_DATA / "ZK3002_钻孔施工技术汇总表.docx"),
        str(_TEST_DATA / "ZK3002_钻孔采样登记及化验结果表.docx"),
    ]


def test_real_ingestion_then_terminology_apply(ingest_env):
    from app.ddprocessing.tools.run_data_ingestion import run_data_ingestion
    from app.ddprocessing.tools.terminology_normalization import run_terminology_normalization

    # ── 真实数据接入 ──────────────────────────────────────────────
    ing = run_data_ingestion.func(
        file_paths=_docx_paths(),
        runtime=None,
        tool_call_id="ing",
    )
    ing_payload = _payload(ing)
    assert ing_payload["status"] == "ready"
    dataset_id = ing_payload["dataset_id"]

    datasets_dir = ingest_env / ".deer-flow" / "ddprocessing" / "datasets" / dataset_id
    tables_dir = datasets_dir / "tables"
    flat_path = tables_dir / "geology_interval.csv"
    r1_path = tables_dir / "geology_interval" / "r1.csv"
    ptr_path = tables_dir / "geology_interval_revisions.json"
    v1_path = datasets_dir / "v1.csv"

    # 数据接入产出四件产物
    assert flat_path.exists(), "平铺兼容 CSV 缺失"
    assert r1_path.exists(), "权威 r1 缺失"
    assert ptr_path.exists(), "revision 指针缺失"
    assert v1_path.exists(), "legacy v1.csv 缺失"
    # r1 与平铺副本初始一致
    assert flat_path.read_bytes() == r1_path.read_bytes()

    v1_before = v1_path.read_bytes()
    r1_before = r1_path.read_bytes()
    flat_before = flat_path.read_bytes()

    # ── 定名审查 preview + apply ─────────────────────────────────
    p = run_terminology_normalization.func(action="preview", dataset_id=dataset_id, domains=None, confirmation_id="", runtime=None, tool_call_id="p")
    pp = _payload(p)
    assert pp["status"] == "preview", pp
    assert pp["table_name"] == "geology_interval"
    assert pp["source_revision"] == 1

    a = run_terminology_normalization.func(action="apply", dataset_id=dataset_id, domains=None, confirmation_id=pp["confirmation_id"], runtime=None, tool_call_id="a")
    ap = _payload(a)
    assert ap["status"] == "applied", ap
    assert ap["new_revision"] == 2

    # legacy 产物不变，仅新增 r2，指针更新
    assert v1_path.read_bytes() == v1_before
    assert r1_path.read_bytes() == r1_before
    assert flat_path.read_bytes() == flat_before
    assert (tables_dir / "geology_interval" / "r2.csv").exists()
    ptr = json.loads(ptr_path.read_text(encoding="utf-8"))
    assert ptr["latest_revision"] == 2

    # 就地覆盖：r2 的 rock_name/description 被替换，无 normalized_* 平行列
    import pandas as pd

    r1 = pd.read_csv(r1_path, dtype=str)
    r2 = pd.read_csv(tables_dir / "geology_interval" / "r2.csv", dtype=str)
    assert list(r1.columns) == list(r2.columns)
    assert "normalized_rock_name" not in r2.columns
    assert "normalized_description" not in r2.columns
    # 真实 ZK3002 数据：至少一处 rock_name/description 就地改变，且无 normalized_* 平行列
    assert list(r1.columns) == list(r2.columns)
    diff_count = (r1.fillna("") != r2.fillna("")).any(axis=1).sum()
    assert diff_count > 0, "apply 后 r2 应就地改变至少一行标准字段"
