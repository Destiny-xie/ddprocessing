"""
验证脚本：三份 ZK3002 DOCX 解析 + 类型分流 + 六表构建
运行: cd backend && uv run python ../test_ingestion_verify.py
"""
import sys, os, json, pathlib

_script_dir = pathlib.Path(__file__).parent
_backend_dir = str(_script_dir / "backend")
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)
os.environ.setdefault("PYTHONPATH", _backend_dir)

import pandas as pd

from app.ddprocessing.tools.run_data_ingestion import (
    _classify_files,
    _parse_construction_docx,
    _parse_geology_interval_docx,
    _parse_sample_assay_docx,
)
from app.ddprocessing.operators.build_hole_record_table import build_hole_record_table
from app.ddprocessing.operators.build_survey_record_table import build_survey_record_table
from app.ddprocessing.operators.build_geology_interval_table import build_geology_interval_table
from app.ddprocessing.operators.build_sample_assay_table import build_sample_assay_table
from app.ddprocessing.operators.build_hole_structure_table import build_hole_structure_table
from app.ddprocessing.operators.build_geological_event_table import build_geological_event_table
from app.ddprocessing.operators.summarize_structured_tables import summarize_structured_tables

TEST_DIR = pathlib.Path("../test_data")
CONS = str((TEST_DIR / "ZK3002_钻孔施工技术汇总表.docx").resolve())
GEO = str((TEST_DIR / "ZK3002钻孔分层综合描述表.docx").resolve())
SAMPLE = str((TEST_DIR / "ZK3002_钻孔采样登记及化验结果表.docx").resolve())

# ── 1. 分类 ────────────────────────────────────────────────────
print("=" * 60)
print("1. 文件分类")
print("=" * 60)
classified = _classify_files([CONS, GEO, SAMPLE])
for hid, fm in classified.items():
    for ft, fp in fm.items():
        print(f"  {hid}: {ft} -> {pathlib.Path(fp).name}")
assert "ZK3002" in classified
assert classified["ZK3002"].get("construction_summary")
assert classified["ZK3002"].get("geology_interval")
assert classified["ZK3002"].get("sample_assay")
print("✅ 分类正确")

# ── 2. 三个解析器 ─────────────────────────────────────────────
print("\n" + "=" * 60)
print("2. 三个解析器")
print("=" * 60)
cons_rows = _parse_construction_docx(CONS)
geo_rows = _parse_geology_interval_docx(GEO)
sample_rows = _parse_sample_assay_docx(SAMPLE)
print(f"  施工解析: {len(cons_rows)} 条")
print(f"  分层解析: {len(geo_rows)} 条")
print(f"  采样解析: {len(sample_rows)} 条")

# 类型分布
from collections import Counter
cons_types = Counter(r.get("_record_type") for r in cons_rows)
geo_types = Counter(r.get("_record_type") for r in geo_rows)
sample_types = Counter(r.get("_record_type") for r in sample_rows)
print(f"  施工类型分布: {dict(cons_types)}")
print(f"  分层类型分布: {dict(geo_types)}")
print(f"  采样类型分布: {dict(sample_types)}")
assert cons_types == {"hole_info": 1, "survey": 11, "structure": 4}, f"施工类型分布错误: {cons_types}"
assert geo_types == {"interval": 21}, f"分层类型分布错误: {geo_types}"
assert sample_types == {"sample": 389}, f"采样类型分布错误: {sample_types}"
print("✅ 所有解析记录都有合法 _record_type，分布正确")

# ── 3. 检查采样表字段 ────────────────────────────────────────
print("\n" + "=" * 60)
print("3. 采样表字段检查")
print("=" * 60)
sample0 = sample_rows[0]
for k, v in sample0.items():
    if k.startswith("elem_"):
        print(f"  {k} = {v!r}")
assert any(k.startswith("elem_") for k in sample0), "采样记录缺少元素列"
print(f"  样条记录字段数: {len(sample0)}")
print(f"  包含 from_depth: {'from_depth' in sample0}")
print(f"  包含 to_depth: {'to_depth' in sample0}")
print(f"  包含 core_length: {'core_length' in sample0}")
print("✅ 采样表字段检查完成")

# ── 4. 类型分流 + 六表构建 ────────────────────────────────────
print("\n" + "=" * 60)
print("4. 类型分流 + 六表构建")
print("=" * 60)

all_raw = cons_rows + geo_rows + sample_rows
print(f"  原始总记录: {len(all_raw)} 条")

_RECORD_TYPE_TO_TABLE = {
    "hole_info": "hole_record",
    "survey": "survey_record",
    "interval": "geology_interval",
    "sample": "sample_assay",
    "structure": "hole_structure",
    "event": "geological_event",
}
records_by_type = {
    "hole_info": [], "survey": [], "interval": [], "sample": [], "structure": [], "event": [],
}
for row in all_raw:
    rt = row.get("_record_type")
    if rt in records_by_type:
        records_by_type[rt].append(row)

builders = {
    "hole_record": build_hole_record_table,
    "survey_record": build_survey_record_table,
    "geology_interval": build_geology_interval_table,
    "sample_assay": build_sample_assay_table,
    "hole_structure": build_hole_structure_table,
    "geological_event": build_geological_event_table,
}
tables = {}
for table_name, bf in builders.items():
    expected_type = _RECORD_TYPE_TO_TABLE.get(table_name)
    rec_type = [k for k, v in _RECORD_TYPE_TO_TABLE.items() if v == table_name][0]
    tables[table_name] = bf(records_by_type[rec_type])

for table_name in tables:
    print(f"  {table_name}: {len(tables[table_name])} 行")

# 期望结果
expected = {
    "hole_record": 1,
    "survey_record": 11,
    "geology_interval": 21,
    "sample_assay": 389,
    "hole_structure": 4,
    "geological_event": 0,
}
for table_name, exp in expected.items():
    actual = len(tables[table_name])
    status = "✅" if actual == exp else "❌"
    print(f"  {status} {table_name}: 期望 {exp}, 实际 {actual}")
    assert actual == exp, f"{table_name} 期望 {exp} 实际 {actual}"

print("\n🎉 串表问题已消除，六表行数全部符合预期！")

# ── 5. 汇总统计 ───────────────────────────────────────────────
print("\n" + "=" * 60)
print("5. 汇总统计（基于分流后的标准表）")
print("=" * 60)
summary = summarize_structured_tables(tables)
print(f"  {json.dumps(summary, ensure_ascii=False)}")
assert summary["total_holes"] == 1
assert summary["total_layers"] == 21
assert summary["total_samples"] == 389
print("✅ 汇总统计正确")

# ── 6. 反例：sample 记录传给测斜 Operator ─────────────────────
print("\n" + "=" * 60)
print("6. 反例测试：sample 记录传给测斜 Operator")
print("=" * 60)
wrong_df = build_survey_record_table(records_by_type["sample"])
print(f"  测斜表收到 sample 记录后行数: {len(wrong_df)}")
assert len(wrong_df) == 0, "sample 记录不应进入测斜表"
print("✅ 类型校验生效，sample 记录不会误入测斜表")

print("\n🎉 全部验证通过！")