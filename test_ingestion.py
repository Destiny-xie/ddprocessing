"""
测试脚本：验证数据接入 7 个 Operator + 1 个 Tool
运行: cd backend && uv run python ../test_ingestion.py
"""
import sys, os, json, pathlib

# 确保能导入 backend 下的模块
_script_dir = pathlib.Path(__file__).parent
_backend_dir = str(_script_dir / "backend")
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)
os.environ.setdefault("PYTHONPATH", _backend_dir)

import pandas as pd

# ── 1. 测试所有 Operator 导入 ──────────────────────────────────────
print("=" * 60)
print("1. 测试 Operator 导入")
print("=" * 60)

from app.ddprocessing.operators.build_hole_record_table import build_hole_record_table
from app.ddprocessing.operators.build_survey_record_table import build_survey_record_table
from app.ddprocessing.operators.build_geology_interval_table import build_geology_interval_table
from app.ddprocessing.operators.build_sample_assay_table import build_sample_assay_table
from app.ddprocessing.operators.build_hole_structure_table import build_hole_structure_table
from app.ddprocessing.operators.build_geological_event_table import build_geological_event_table
from app.ddprocessing.operators.summarize_structured_tables import summarize_structured_tables
print("✅ 所有 Operator 导入成功")

# ── 2. 测试钻孔信息表 Operator ─────────────────────────────────────
print("\n" + "=" * 60)
print("2. 测试 build_hole_record_table")
print("=" * 60)

hole_rows = [
    {"hole_id": "ZK3002", "x": "3824150.37", "y": "3612458.61", "z": "286.54",
     "total_depth": "531.35", "exploration_line": "L8",
     "open_date": "2024-01-15", "close_date": "2024-03-20",
     "dip": "85", "azimuth": "45"},
]
df = build_hole_record_table(hole_rows)
assert len(df) == 1, f"预期 1 行，实际 {len(df)}"
assert df.iloc[0]["hole_id"] == "ZK3002"
assert abs(df.iloc[0]["x"] - 3824150.37) < 0.01
assert abs(df.iloc[0]["total_depth"] - 531.35) < 0.01
print(f"✅ 钻孔信息表: {len(df)} 行, hole_id={df.iloc[0]['hole_id']}")

# ── 3. 测试测斜记录表 Operator ─────────────────────────────────────
print("\n" + "=" * 60)
print("3. 测试 build_survey_record_table")
print("=" * 60)

survey_rows = [
    {"hole_id": "ZK3002", "from_depth": "0", "to_depth": "30", "inclination": "84.4", "azimuth": "40.3"},
    {"hole_id": "ZK3002", "from_depth": "30", "to_depth": "60", "inclination": "88.7", "azimuth": "268.0"},
]
df = build_survey_record_table(survey_rows)
assert len(df) == 2, f"预期 2 行，实际 {len(df)}"
assert abs(df.iloc[0]["from_depth"]) < 0.01
assert abs(df.iloc[1]["azimuth"] - 268.0) < 0.01
print(f"✅ 测斜记录表: {len(df)} 行")

# ── 4. 测试地质分层表 Operator ─────────────────────────────────────
print("\n" + "=" * 60)
print("4. 测试 build_geology_interval_table")
print("=" * 60)

interval_rows = [
    {"hole_id": "ZK3002", "layer_no": "1", "from_depth": "0.00", "to_depth": "6.93",
     "thickness": "6.93", "recovery": "0", "rock_name": "坡残积",
     "description": "主要成分为含砾细砂及黏土"},
    {"hole_id": "ZK3002", "layer_no": "2", "from_depth": "6.93", "to_depth": "17.07",
     "thickness": "10.14", "recovery": "100", "rock_name": "砂岩",
     "description": "浅灰白色、砂状结构"},
]
df = build_geology_interval_table(interval_rows)
assert len(df) == 2, f"预期 2 行，实际 {len(df)}"
assert df.iloc[0]["rock_name"] == "坡残积"
assert abs(df.iloc[1]["thickness"] - 10.14) < 0.01
print(f"✅ 地质分层表: {len(df)} 行")

# ── 5. 测试采样化验表 Operator ─────────────────────────────────────
print("\n" + "=" * 60)
print("5. 测试 build_sample_assay_table")
print("=" * 60)

sample_rows = [
    {"hole_id": "ZK3002", "sample_no": "H01", "from_depth": "0.00", "to_depth": "1.00",
     "sample_length": "1.00", "core_length": "0.80", "recovery": "80",
     "rock_name": "砂岩", "Au": "0.05", "Cu": "0.01"},
    {"hole_id": "ZK3002", "sample_no": "H02", "from_depth": "1.00", "to_depth": "2.00",
     "sample_length": "1.00", "core_length": "1.00", "recovery": "100",
     "rock_name": "砂岩", "Au": "1.20", "Cu": "0.02"},
]
df = build_sample_assay_table(sample_rows)
assert len(df) == 2, f"预期 2 行，实际 {len(df)}"
assert "Au" in df.columns, f"缺少 Au 列，现有列: {list(df.columns)}"
assert abs(df.iloc[1]["Au"] - 1.20) < 0.01
print(f"✅ 采样化验表: {len(df)} 行, 元素列: {[c for c in df.columns if c not in ['hole_id','sample_no','from_depth','to_depth','sample_length','core_length','recovery','rock_name']]}")

# ── 6. 测试钻孔结构表 Operator ─────────────────────────────────────
print("\n" + "=" * 60)
print("6. 测试 build_hole_structure_table")
print("=" * 60)

struct_rows = [
    {"hole_id": "ZK3002", "from_depth": "0", "to_depth": "8.5", "diameter": "130", "type": "openHole", "remark": "开孔"},
    {"hole_id": "ZK3002", "from_depth": "8.5", "to_depth": "25.0", "diameter": "110", "type": "openHole", "remark": "第一段"},
    {"hole_id": "ZK3002", "from_depth": "25.0", "to_depth": "280.0", "diameter": "95", "type": "openHole", "remark": "主孔段"},
]
df = build_hole_structure_table(struct_rows)
assert len(df) == 3, f"预期 3 行，实际 {len(df)}"
assert abs(df.iloc[0]["diameter"] - 130) < 0.01
print(f"✅ 钻孔结构表: {len(df)} 行")

# ── 7. 测试地质事件表 Operator ─────────────────────────────────────
print("\n" + "=" * 60)
print("7. 测试 build_geological_event_table")
print("=" * 60)

event_rows = [
    {"hole_id": "ZK3002", "depth": "109.76", "event_type": "构造", "name": "破碎带", "description": "构造破碎带，裂隙发育"},
    {"hole_id": "ZK3002", "depth": "256.52", "event_type": "蚀变", "name": "硅化带", "description": "强硅化，石英脉发育"},
]
df = build_geological_event_table(event_rows)
assert len(df) == 2, f"预期 2 行，实际 {len(df)}"
assert df.iloc[0]["name"] == "破碎带"
print(f"✅ 地质事件表: {len(df)} 行")

# ── 8. 测试汇总统计 Operator ──────────────────────────────────────
print("\n" + "=" * 60)
print("8. 测试 summarize_structured_tables")
print("=" * 60)

tables = {
    "hole_record": pd.DataFrame({"hole_id": ["ZK3002"], "total_depth": [531.35]}),
    "survey_record": pd.DataFrame({"hole_id": ["ZK3002"] * 11}),
    "geology_interval": pd.DataFrame({"hole_id": ["ZK3002"] * 21}),
    "sample_assay": pd.DataFrame({"hole_id": ["ZK3002"] * 387}),
    "hole_structure": pd.DataFrame({"hole_id": ["ZK3002"] * 3}),
    "geological_event": pd.DataFrame({"hole_id": ["ZK3002"] * 15}),
}
summary = summarize_structured_tables(tables)
print(f"  汇总: {json.dumps(summary, ensure_ascii=False)}")
assert summary["total_holes"] == 1
assert summary["total_layers"] == 21
assert summary["total_samples"] == 387
print("✅ 汇总统计: 所有字段正确")

# ── 9. 测试空输入边界 ─────────────────────────────────────────────
print("\n" + "=" * 60)
print("9. 测试空输入边界")
print("=" * 60)

empty = build_hole_record_table([])
assert len(empty) == 0
print("✅ build_hole_record_table([]) -> 空 DataFrame")

empty = build_geology_interval_table([])
assert len(empty) == 0
print("✅ build_geology_interval_table([]) -> 空 DataFrame")

empty_summary = summarize_structured_tables({k: pd.DataFrame() for k in tables})
assert empty_summary["total_holes"] == 0
print("✅ summarize_structured_tables(空表) -> 全零")

# ── 10. 测试 Tool 导入（不执行，仅验证代码无语法错误） ─────────────
print("\n" + "=" * 60)
print("10. 测试 Tool 导入 (语法验证)")
print("=" * 60)

import ast
tool_path = _script_dir / "backend/app/ddprocessing/tools/run_data_ingestion.py"
with open(tool_path, "r", encoding="utf-8") as f:
    ast.parse(f.read())
print("✅ run_data_ingestion.py 语法正确")

# ── 完成 ──────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("🎉 全部测试通过！")
print("=" * 60)