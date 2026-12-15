"""
阶段2 Step2.2 — 数据质控规则算子

本文件实现八条质控检测规则，每条规则独立为一个函数，均返回 list[QualityIssue]：
1. detect_sample_length_mismatch  — 样长与计算值不一致（SAMPLE_LENGTH_001）
2. detect_depth_overlap           — 相邻段深度重叠（INTERVAL_CONTINUITY_001）
3. detect_depth_gap               — 相邻段深度间隙（INTERVAL_CONTINUITY_001）
4. detect_invalid_depth_order     — 起始深度 >= 终止深度（逻辑硬错误）
5. detect_core_gt_sample          — 岩矿心长大于样长（CORE_LENGTH_001）
6. detect_coord_anomaly           — 孔位坐标量级异常（COLLAR_COORD_001）
7. detect_angle_out_of_range      — X轴夹角超出 [0,180]（SURVEY_XANGLE_001）
8. detect_length_inconsistency    — 三表孔长不一致（LENGTH_CONSISTENCY_001）

所有函数均为纯函数：输入 DataFrame，输出 QualityIssue 列表。
调用前需先执行 preprocessing.standardize_depth_types 和 compute_sample_length。
"""

import pandas as pd

from app.ddprocessing.schemas.quality import (
    QualityIssue,
    QualityIssueLevel,
    QualityIssueType,
)


class ContractError(ValueError):
    """A structured QC operator received an invalid input contract."""

    error_code = "QC_OPERATOR_INPUT_INVALID"


def detect_sample_length_mismatch(df: pd.DataFrame, tolerance_m: float = 0.01) -> list[QualityIssue]:
    """检测样长与深度区间计算值不一致的行（SAMPLE_LENGTH_001）。

    依赖 preprocessing.compute_sample_length 生成的 sample_length_flag 列。
    标记为 "deviation" 的行 → QualityIssue(level=low, machine_fixable=True)。

    这是八条规则中唯一 machine_fixable=True 的——样长可以自动修正为 to_depth - from_depth。
    """
    if "sample_length_flag" not in df.columns:
        return []

    deviation = df[df["sample_length_flag"] == "deviation"]
    if deviation.empty:
        return []

    issues: list[QualityIssue] = []
    for _, row in deviation.iterrows():
        if pd.isna(row["from_depth"]) or pd.isna(row["to_depth"]):
            continue

        computed = float(row["to_depth"]) - float(row["from_depth"])
        issues.append(
            QualityIssue(
                rule_id="SAMPLE_LENGTH_001",
                hole_id=str(row["hole_id"]),
                from_depth=float(row["from_depth"]),
                to_depth=float(row["to_depth"]),
                issue_type=QualityIssueType.sample_length_mismatch,
                level=QualityIssueLevel.low,
                detail=(f"{row['from_depth']}-{row['to_depth']}m 样长填 {row['sample_length']}，应为 {computed:.2f}"),
                suggested_action="自动修复样长，将 sample_length 替换为 computed_sample_length，并记录修复前后值",
                machine_fixable=True,
            )
        )
    return issues


# detect_depth_overlap 和 detect_depth_gap 已迁移到 delta 版：
# 使用 calc_adjacent_interval_delta + detect_depth_overlap_from_delta / detect_depth_gap_from_delta


def detect_invalid_depth_order(df: pd.DataFrame) -> list[QualityIssue]:
    """检测起始深度 >= 终止深度的逻辑硬错误。

    这是数据层面的硬伤（from >= to），不是误差问题。
    严重程度为 fatal——该孔/该流程应终止，等待人工修正源数据。
    """
    df_valid = df.dropna(subset=["from_depth", "to_depth"])
    invalid = df_valid[df_valid["from_depth"].astype(float) >= df_valid["to_depth"].astype(float)]

    issues: list[QualityIssue] = []
    for _, row in invalid.iterrows():
        issues.append(
            QualityIssue(
                rule_id="INVALID_DEPTH_ORDER",
                hole_id=str(row["hole_id"]),
                from_depth=float(row["from_depth"]),
                to_depth=float(row["to_depth"]),
                issue_type=QualityIssueType.invalid_depth_order,
                level=QualityIssueLevel.fatal,
                detail=(f"起始深度 {row['from_depth']} >= 终止深度 {row['to_depth']}，数据逻辑硬错误，该孔数据不可用"),
                suggested_action="终止该孔处理，需返回原始编录数据核查修正",
                machine_fixable=False,
            )
        )
    return issues


def detect_core_gt_sample(df: pd.DataFrame, tolerance_m: float = 0.01) -> list[QualityIssue]:
    """检测岩矿心长大于样长的情况（CORE_LENGTH_001）。

    岩心采取率理论上 ≤100%，core_length > sample_length 说明记录有误。
    严重程度为 high，不可自动修复——因为无法判断是岩心长写错了还是样长写错了。
    """
    df_valid = df.dropna(subset=["core_length", "sample_length"]).copy()
    df_valid["core_length"] = df_valid["core_length"].astype(float)
    df_valid["sample_length"] = df_valid["sample_length"].astype(float)

    exceed = df_valid[df_valid["core_length"] > df_valid["sample_length"] + tolerance_m]

    issues: list[QualityIssue] = []
    for _, row in exceed.iterrows():
        issues.append(
            QualityIssue(
                rule_id="CORE_LENGTH_001",
                hole_id=str(row["hole_id"]),
                from_depth=float(row["from_depth"]) if pd.notna(row.get("from_depth")) else None,
                to_depth=float(row["to_depth"]) if pd.notna(row.get("to_depth")) else None,
                issue_type=QualityIssueType.core_gt_sample,
                level=QualityIssueLevel.high,
                detail=(f"{row.get('from_depth', '?')}-{row.get('to_depth', '?')}m 岩矿心长 {row['core_length']} > 样长 {row['sample_length']}，超出 {float(row['core_length']) - float(row['sample_length']):.2f}m"),
                suggested_action="暂停，需人工核对原始记录，确定是岩心长还是样长填写有误",
                machine_fixable=False,
            )
        )
    return issues


def detect_coord_anomaly(df: pd.DataFrame) -> list[QualityIssue]:
    """检测孔位坐标量级异常（COLLAR_COORD_001）。

    按孔去重后，检查每孔的 X/Y/Z 坐标是否与整体中位数存在数量级差异。
    如 ZKTEST005 的 Y=624123.55 与其他孔 39624xxx 相差约两个数量级。

    注意：此规则在孔级执行（每孔只报一次），from_depth/to_depth 为 None。
    """
    if not all(c in df.columns for c in ["hole_id", "x", "y", "z"]):
        return []

    # 按 hole_id 取每孔第一条坐标记录（孔级数据各字段值相同）
    collars = df[["hole_id", "x", "y", "z"]].drop_duplicates(subset="hole_id").copy()
    for col in ["x", "y", "z"]:
        collars[col] = pd.to_numeric(collars[col], errors="coerce")
    collars = collars.dropna(subset=["x", "y", "z"])

    if collars.empty:
        return []

    issues: list[QualityIssue] = []
    for col, label in [("x", "X"), ("y", "Y"), ("z", "Z")]:
        median_val = collars[col].median()
        if median_val == 0:
            continue

        # 单孔值与中位数的比值 > 10 或 < 0.1 → 量级异常
        for _, row in collars.iterrows():
            ratio = abs(float(row[col]) / median_val)
            if ratio > 10.0 or ratio < 0.1:
                issues.append(
                    QualityIssue(
                        rule_id="COLLAR_COORD_001",
                        hole_id=str(row["hole_id"]),
                        from_depth=None,
                        to_depth=None,
                        issue_type=QualityIssueType.coord_anomaly,
                        level=QualityIssueLevel.high,
                        detail=(f"{label}坐标 {row[col]} 与全区中位数 {median_val:.0f} 量级不一致（比值 {ratio:.0f}:1），可能坐标系或投影带有误"),
                        suggested_action="暂停，需人工确认该孔坐标系、投影带和测量单位是否正确",
                        machine_fixable=False,
                    )
                )
    return issues


# detect_angle_out_of_range 已合并到 detect_survey_angle_ranges（增强版，支持 x_angle + z_angle）


def detect_length_inconsistency(df: pd.DataFrame, tolerance_m: float = 0.05) -> list[QualityIssue]:
    """检测采样表、位置表、形态表三表孔长一致性（LENGTH_CONSISTENCY_001）。

    按孔聚合后比较三个深度值：
    - D1: 采样表最大 to_depth（采样覆盖深度）
    - D2: 位置表 total_depth（设计/终孔深度）
    - D3: 形态表 measured_depth（测斜最大深度）

    分级：
    - 差异 <= tolerance_m：low，三表基本一致
    - 差异 > tolerance_m：medium，需人工确认以哪个为准

    注意：当前版本所有不一致均报出（含微小差异）。
    如需忽略容忍范围内的差异，可取消下方 "[容忍跳过]" 注释段的注释。
    """
    if not all(c in df.columns for c in ["from_depth", "to_depth"]):
        return []

    df_copy = df.copy()
    df_copy["from_depth"] = pd.to_numeric(df_copy["from_depth"], errors="coerce")
    df_copy["to_depth"] = pd.to_numeric(df_copy["to_depth"], errors="coerce")

    # ── 按孔聚合三个指标值 ──
    # D1: 采样表最大终止深度
    d1 = df_copy.groupby("hole_id")["to_depth"].max()
    d1.name = "d1_sample_max_depth"

    # D2: 位置表总长（孔级，取 first）
    if "total_depth" in df_copy.columns:
        d2 = df_copy.groupby("hole_id")["total_depth"].first()
        d2 = pd.to_numeric(d2, errors="coerce")
        d2.name = "d2_collar_total_depth"
    else:
        d2 = pd.Series(dtype=float)

    # D3: 形态表最大测量深度（聚合值，取 first）
    if "measured_depth" in df_copy.columns:
        d3 = df_copy.groupby("hole_id")["measured_depth"].first()
        d3 = pd.to_numeric(d3, errors="coerce")
        d3.name = "d3_survey_measured_depth"
    else:
        d3 = pd.Series(dtype=float)

    merged = pd.concat([d1, d2, d3], axis=1).dropna(how="all")
    return _compare_hole_lengths(merged, tolerance_m)


def _compare_hole_lengths(merged: pd.DataFrame, tolerance_m: float) -> list[QualityIssue]:
    issues: list[QualityIssue] = []
    for hole_id, row in merged.iterrows():
        vals = {
            "D1_采样表最大深度": row.get("d1_sample_max_depth"),
            "D2_位置表总长": row.get("d2_collar_total_depth"),
            "D3_形态表最大深度": row.get("d3_survey_measured_depth"),
        }
        # 剔除 NaN，只比较有值的指标
        valid = {k: v for k, v in vals.items() if pd.notna(v)}
        if len(valid) < 2:
            continue

        # 两两比较，取最大差异
        keys = list(valid.keys())
        max_diff = 0.0
        detail_parts: list[str] = []
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                diff = abs(valid[keys[i]] - valid[keys[j]])
                if diff > max_diff:
                    max_diff = diff
                detail_parts.append(f"{keys[i]}={valid[keys[i]]:.1f}m, {keys[j]}={valid[keys[j]]:.1f}m")

        # 差异为 0 表示完全一致，不是不一致，直接跳过
        if max_diff <= 0:
            continue

        # [容忍跳过] 如需忽略容忍范围内的微小差异，取消以下注释：
        # if max_diff <= tolerance_m:
        #     continue

        # 分级：<=tolerance 为 low，>tolerance 为 medium
        if max_diff <= tolerance_m:
            level = QualityIssueLevel.low
        else:
            level = QualityIssueLevel.medium

        issues.append(
            QualityIssue(
                rule_id="LENGTH_CONSISTENCY_001",
                hole_id=str(hole_id),
                from_depth=None,
                to_depth=None,
                issue_type=QualityIssueType.length_inconsistent,
                level=level,
                detail=(f"三表孔长不一致，最大差异 {max_diff:.2f}m。" + "；".join(detail_parts)),
                suggested_action=("三表基本一致，差异在容忍范围内" if level == QualityIssueLevel.low else "生成 D1/D2/D3 对比列表，需人工确认以哪个为准"),
                machine_fixable=False,
            )
        )
    return issues


# ── v2.0 A3 新增：相邻区间差分、坐标缺失/离群、测斜角 ──────────────────────────


def calc_adjacent_interval_delta(df: pd.DataFrame) -> pd.DataFrame:
    """统一计算相邻采样段的深度差分，供 overlap 和 gap 检测复用。

    按 hole_id 分组，按 from_depth 排序后，计算每段与前一段的边界关系：
    - delta = to_depth - next_from（当前段 to 与下一段 from 的差值）
    - delta > 0 表示重叠
    - delta < 0 表示间隙
    - delta == 0 表示恰好衔接

    返回带 delta 列的 DataFrame，包含 prev_hole_id, prev_from, prev_to 用于追踪。
    """
    df = df.dropna(subset=["from_depth", "to_depth"]).copy()
    df = df.sort_values(["hole_id", "from_depth"]).reset_index(drop=True)

    deltas = []
    for hole_id, group in df.groupby("hole_id"):
        group = group.reset_index(drop=True)
        for i in range(len(group)):
            row_data = {
                "hole_id": str(hole_id),
                "from_depth": float(group.loc[i, "from_depth"]),
                "to_depth": float(group.loc[i, "to_depth"]),
            }
            if i < len(group) - 1:
                next_from = float(group.loc[i + 1, "from_depth"])
                row_data["next_from"] = next_from
                row_data["delta"] = float(group.loc[i, "to_depth"]) - next_from
                row_data["next_from_depth"] = next_from
                row_data["next_to_depth"] = float(group.loc[i + 1, "to_depth"])
            else:
                row_data["next_from"] = None
                row_data["delta"] = None
            deltas.append(row_data)

    return pd.DataFrame(deltas)


def detect_depth_overlap_from_delta(delta_df: pd.DataFrame, tolerance_m: float = 0.01) -> list[QualityIssue]:
    """从 delta DataFrame 中检测深度重叠（delta > 0）。

    与 detect_depth_overlap 功能等价，但复用 calc_adjacent_interval_delta 的结果。
    """
    overlaps = delta_df[delta_df["delta"] > 0].copy()
    if overlaps.empty:
        return []

    issues = []
    for _, row in overlaps.iterrows():
        overlap = float(row["delta"])
        if overlap <= tolerance_m:
            level = QualityIssueLevel.low
        elif overlap > 1.0:
            level = QualityIssueLevel.high
        else:
            level = QualityIssueLevel.medium

        issues.append(
            QualityIssue(
                rule_id="INTERVAL_CONTINUITY_001",
                hole_id=str(row["hole_id"]),
                from_depth=float(row["from_depth"]),
                to_depth=float(row["to_depth"]),
                issue_type=QualityIssueType.depth_overlap,
                level=level,
                detail=(f"{row['from_depth']}-{row['to_depth']}m 与 {row['next_from_depth']}-{row['next_to_depth']}m 重叠 {overlap:.2f}m"),
                suggested_action=("低风险微小重叠，可自动等分调整边界" if level == QualityIssueLevel.low else "暂停，需人工确认是否调整边界或合并段"),
                machine_fixable=(level == QualityIssueLevel.low),
            )
        )
    return issues


def detect_depth_gap_from_delta(delta_df: pd.DataFrame, tolerance_m: float = 0.01) -> list[QualityIssue]:
    """从 delta DataFrame 中检测深度间隙（delta < 0）。

    与 detect_depth_gap 功能等价，但复用 calc_adjacent_interval_delta 的结果。
    """
    gaps = delta_df[delta_df["delta"] < 0].copy()
    if gaps.empty:
        return []

    issues = []
    for _, row in gaps.iterrows():
        gap = abs(float(row["delta"]))
        if gap <= tolerance_m:
            level = QualityIssueLevel.low
        else:
            level = QualityIssueLevel.medium

        issues.append(
            QualityIssue(
                rule_id="INTERVAL_CONTINUITY_001",
                hole_id=str(row["hole_id"]),
                from_depth=float(row["to_depth"]),
                to_depth=float(row["next_from_depth"]),
                issue_type=QualityIssueType.depth_gap,
                level=level,
                detail=(f"{row['to_depth']}m 至 {row['next_from_depth']}m 缺失 {gap:.2f}m" + ("（微小间隙）" if level == QualityIssueLevel.low else "，可能漏编录")),
                suggested_action=("低风险微小间隙，可自动闭合" if level == QualityIssueLevel.low else "暂停，需人工确认是否漏编录或补录缺失段"),
                machine_fixable=(level == QualityIssueLevel.low),
            )
        )
    return issues


def detect_collar_coordinate_nulls(df: pd.DataFrame) -> list[QualityIssue]:
    """检测孔位坐标 X/Y/Z 缺失（COLLAR_COORD_002）。

    按 hole_id 去重后检查，每孔每个缺失坐标报一条。
    """
    if "hole_id" not in df.columns:
        return []

    coord_cols = [c for c in ["x", "y", "z"] if c in df.columns]
    if not coord_cols:
        return []

    collars = df[["hole_id"] + coord_cols].drop_duplicates(subset="hole_id").copy()

    issues = []
    for _, row in collars.iterrows():
        for col in coord_cols:
            if pd.isna(row[col]) or str(row[col]).strip() == "":
                issues.append(
                    QualityIssue(
                        rule_id="COLLAR_COORD_002",
                        hole_id=str(row["hole_id"]),
                        from_depth=None,
                        to_depth=None,
                        issue_type=QualityIssueType.coord_anomaly,
                        level=QualityIssueLevel.high,
                        detail=f"{col.upper()} 坐标缺失，空间分析和 3D 可视化功能受限",
                        suggested_action="补充该孔坐标数据，或标记为空间分析排除孔",
                        machine_fixable=False,
                    )
                )
    return issues


def detect_collar_coordinate_zscore_outliers(df: pd.DataFrame, z_threshold: float = 3.0) -> list[QualityIssue]:
    """检测孔级坐标 Z-score 离群（COLLAR_COORD_003）。

    按孔去重后，计算每孔坐标列的 Z-score。
    Z-score > z_threshold 的孔标记为离群。需要至少 3 个孔。
    """
    if "hole_id" not in df.columns:
        return []

    coord_cols = [c for c in ["x", "y", "z"] if c in df.columns]
    if not coord_cols:
        return []

    collars = df[["hole_id"] + coord_cols].drop_duplicates(subset="hole_id").copy()
    for col in coord_cols:
        collars[col] = pd.to_numeric(collars[col], errors="coerce")
    collars = collars.dropna(subset=coord_cols)

    if len(collars) < 3:
        return []

    issues = []
    for col in coord_cols:
        mean_val = collars[col].mean()
        std_val = collars[col].std()
        if std_val == 0:
            continue

        for _, row in collars.iterrows():
            z = abs((float(row[col]) - mean_val) / std_val)
            if z > z_threshold:
                issues.append(
                    QualityIssue(
                        rule_id="COLLAR_COORD_003",
                        hole_id=str(row["hole_id"]),
                        from_depth=None,
                        to_depth=None,
                        issue_type=QualityIssueType.coord_anomaly,
                        level=QualityIssueLevel.high,
                        detail=(f"{col.upper()} 坐标 {row[col]:.0f} Z-score={z:.1f}，超出 {z_threshold}σ 阈值（均值 {mean_val:.0f} ± {std_val:.0f}）"),
                        suggested_action="该孔坐标与其他孔差异显著，需人工确认坐标系和测量数据",
                        machine_fixable=False,
                    )
                )
    return issues


def detect_survey_angle_ranges(df: pd.DataFrame) -> list[QualityIssue]:
    """检测测斜角是否在合理物理范围内（SURVEY_XANGLE_002）。

    v1.0 detect_angle_out_of_range 的增强版：
    - x_angle: 理论范围 [0, 180]
    - z_angle: 理论范围 [-90, 90]（如字段存在）

    按孔去重检查，每孔每个异常角度报一条。
    """
    if "hole_id" not in df.columns:
        return []

    angle_checks = [
        ("x_angle", 0.0, 180.0),
    ]
    if "z_angle" in df.columns:
        angle_checks.append(("z_angle", -90.0, 90.0))

    collars = df[["hole_id"] + [a[0] for a in angle_checks]].drop_duplicates(subset="hole_id").copy()
    for col, _, _ in angle_checks:
        collars[col] = pd.to_numeric(collars[col], errors="coerce")

    issues = []
    for col, min_val, max_val in angle_checks:
        invalid = collars[collars[col].notna() & ((collars[col] < min_val) | (collars[col] > max_val))]
        for _, row in invalid.iterrows():
            issues.append(
                QualityIssue(
                    rule_id="SURVEY_XANGLE_002",
                    hole_id=str(row["hole_id"]),
                    from_depth=None,
                    to_depth=None,
                    issue_type=QualityIssueType.angle_out_of_range,
                    level=QualityIssueLevel.high,
                    detail=(f"{col} = {row[col]}°，超出 [{min_val}, {max_val}] 范围，孔轨迹数据不可靠"),
                    suggested_action="暂停，需人工核对测斜数据和孔轨迹计算",
                    machine_fixable=False,
                )
            )
    return issues
