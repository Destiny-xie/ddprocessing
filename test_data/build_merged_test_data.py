"""
build_merged_test_data.py
=========================
从「钻孔Agent_合成测试数据包.xlsx」读取四张核心表，
按字段映射表重命名列，并以采样信息表为主表合并成单张宽表，
输出至 merged_test_data.csv。

运行方式（在 test_data 目录下，或带路径）：
    python test_data/build_merged_test_data.py
"""

from __future__ import annotations

import os
import pandas as pd

# ── 路径配置 ─────────────────────────────────────────────────────────────────

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_PATH  = os.path.join(SCRIPT_DIR, "钻孔Agent_合成测试数据包.xlsx")
OUTPUT_PATH = os.path.join(SCRIPT_DIR, "merged_test_data.csv")

# ── 字段映射 ─────────────────────────────────────────────────────────────────

# 采样信息表：去掉 ID 列，其余全部重命名
SAMPLE_RENAME = {
    "钻孔编号":    "hole_id",
    "孔段起始(m)": "from_depth",
    "孔段终止(m)": "to_depth",
    "样长(m)":     "sample_length",
    "岩矿心长(m)": "core_length",
    "Au(g/t)":     "au_grade",
    "岩性":        "lithology",
    "岩性描述":    "lithology_description",
    "上下5m岩性":  "lithology_around_5m",
    "上下10m岩性": "lithology_around_10m",
    "测试标签":    "test_tag",
}

# 钻孔位置表
COLLAR_RENAME = {
    "钻孔编号": "hole_id",
    "X坐标":    "x",
    "Y坐标":    "y",
    "Z坐标":    "z",
    "总长度":   "total_depth",
    "勘探号":   "exploration_id",
    "测试标签": "collar_test_tag",
}

# 钻孔形态表
SURVEY_RENAME = {
    "钻孔编号":      "hole_id",
    "孔段范围":      "measured_depth",
    "X轴夹角（°）":  "x_angle",
    "Z轴夹角（°）":  "z_angle",
    "测试标签":      "survey_test_tag",
}

# 岩性表
LITH_RENAME = {
    "钻孔编号":   "hole_id",
    "起始深度(m)": "from_depth",
    "终止深度(m)": "to_depth",
    "岩性":       "lith_lithology",
    "岩性描述":   "lith_lithology_description",
    "细节":       "detail",
    "细节&描述":  "detail_description",
    "地层标号":   "formation_code",
    "地层名称":   "formation_name",
    "测试标签":   "lith_test_tag",
}


def load_sheet(xls: pd.ExcelFile, sheet: str, rename: dict) -> pd.DataFrame:
    """读取指定 Sheet，删除 ID 列（如存在），重命名字段。"""
    df = xls.parse(sheet)
    if "ID" in df.columns:
        df = df.drop(columns=["ID"])
    df = df.rename(columns=rename)
    # 仅保留映射表中有的列（防止 Excel 中有多余列干扰）
    keep = list(rename.values())
    df = df[[c for c in keep if c in df.columns]]
    return df


def build_survey_summary(survey: pd.DataFrame) -> pd.DataFrame:
    """
    形态表每孔有多个深度节点，聚合为孔级摘要：
    - x_angle / z_angle 取均值（代表整体姿态）
    - measured_depth 取最大值（即终孔深度节点，用于孔长一致性检查）
    - survey_test_tag 取首个非空值
    """
    agg: dict = {
        "x_angle":        "mean",
        "z_angle":        "mean",
        "measured_depth": "max",
    }
    if "survey_test_tag" in survey.columns:
        agg["survey_test_tag"] = "first"

    return survey.groupby("hole_id", as_index=False).agg(agg)


def main() -> None:
    print(f"读取 Excel：{EXCEL_PATH}")
    xls = pd.ExcelFile(EXCEL_PATH)

    # 1. 采样信息表（主表）
    sample = load_sheet(xls, "采样信息表", SAMPLE_RENAME)
    print(f"  采样信息表：{len(sample)} 行 × {len(sample.columns)} 列")

    # 2. 钻孔位置表（孔级，merge by hole_id）
    collar = load_sheet(xls, "钻孔位置表", COLLAR_RENAME)
    print(f"  钻孔位置表：{len(collar)} 行 × {len(collar.columns)} 列")

    # 3. 钻孔形态表（聚合为孔级）
    survey_raw = load_sheet(xls, "钻孔形态表", SURVEY_RENAME)
    survey = build_survey_summary(survey_raw)
    print(f"  钻孔形态表（聚合后）：{len(survey)} 行 × {len(survey.columns)} 列")

    # 4. 岩性表（孔段级，merge by hole_id + from_depth + to_depth）
    lith = load_sheet(xls, "岩性", LITH_RENAME)
    print(f"  岩性表：{len(lith)} 行 × {len(lith.columns)} 列")

    # ── 合并 ─────────────────────────────────────────────────────────────────

    # step-1: 采样 LEFT JOIN 位置（孔级）
    merged = sample.merge(collar, on="hole_id", how="left")

    # step-2: 合并 LEFT JOIN 形态（孔级聚合）
    merged = merged.merge(survey, on="hole_id", how="left")

    # step-3: 合并 LEFT JOIN 岩性（孔段级，需 from_depth/to_depth 同时匹配）
    # 先将 from_depth/to_depth 转为 float 以避免类型不匹配
    for col in ["from_depth", "to_depth"]:
        merged[col] = pd.to_numeric(merged[col], errors="coerce")
        lith[col]   = pd.to_numeric(lith[col],   errors="coerce")

    merged = merged.merge(
        lith,
        on=["hole_id", "from_depth", "to_depth"],
        how="left",
    )

    print(f"\n合并结果：{len(merged)} 行 × {len(merged.columns)} 列")
    print("列名列表：")
    for c in merged.columns:
        print(f"  {c}")

    # ── 输出 ─────────────────────────────────────────────────────────────────
    merged.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")
    print(f"\n已保存：{OUTPUT_PATH}")


if __name__ == "__main__":
    main()
