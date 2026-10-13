"""merge_continuous_intervals 合并算法测试（累计夹石控制）。

回归点：文档称"累计夹石超过阈值时断开"，实现必须累加连续非候选段厚度，
而非仅看单个非候选段。两个 1.5m 夹石段在阈值 2.0 时应断开（累计 3m > 2m）。
"""

import pandas as pd
import pytest

from app.ddprocessing.operators.mineral_rules import merge_continuous_intervals


def _df(rows: list[tuple[str, float, float, float]]) -> pd.DataFrame:
    """构造含 is_candidate 标记的最小 DataFrame。

    rows: (hole_id, from_depth, to_depth, au_grade_numeric)
    """
    df = pd.DataFrame(
        rows,
        columns=["hole_id", "from_depth", "to_depth", "au_grade_numeric"],
    )
    df["sample_length"] = df["to_depth"] - df["from_depth"]
    df["is_candidate"] = df["au_grade_numeric"] >= 0.5
    return df


class TestCumulativeWasteControl:
    def test_two_waste_rows_each_under_threshold_but_cumulative_over_breaks(self):
        """两个 1.5m 夹石段（累计 3m），阈值 2.0m → 应断开为两段。

        结构：候选 1m → 夹石 1.5m → 夹石 1.5m → 候选 1m
        旧实现：每个夹石 1.5 <= 2 分别穿越 → 合并为一段（错）
        新实现：累计 1.5+1.5=3 > 2 → 断开为两段（对）

        断开语义：第一段含阈值内穿越的首段夹石（终点 2.5m），
        超阈值的那段夹石不穿越，第二段从下一个候选（4.0m）起。
        """
        df = _df(
            [
                ("ZK1", 0.0, 1.0, 0.8),  # 候选
                ("ZK1", 1.0, 2.5, 0.2),  # 夹石 1.5m（累计 1.5，穿越）
                ("ZK1", 2.5, 4.0, 0.2),  # 夹石 1.5m（累计 3.0 > 2，断开）
                ("ZK1", 4.0, 5.0, 0.9),  # 候选
            ]
        )
        intervals = merge_continuous_intervals(df, waste_thickness_m=2.0)
        assert len(intervals) == 2, f"累计夹石 3m > 2m 应断开为两段，实际 {len(intervals)} 段"
        assert intervals[0]["from_depth"] == 0.0
        assert intervals[0]["to_depth"] == 2.5  # 含穿越的第一段夹石
        assert intervals[1]["from_depth"] == 4.0
        assert intervals[1]["to_depth"] == 5.0

    def test_cumulative_waste_under_threshold_merges(self):
        """两个 1m 夹石段（累计 2m），阈值 2.0m → 应合并为一段。"""
        df = _df(
            [
                ("ZK1", 0.0, 1.0, 0.8),  # 候选
                ("ZK1", 1.0, 2.0, 0.2),  # 夹石 1m
                ("ZK1", 2.0, 3.0, 0.2),  # 夹石 1m（累计 2m，恰好等于阈值）
                ("ZK1", 3.0, 4.0, 0.9),  # 候选
            ]
        )
        intervals = merge_continuous_intervals(df, waste_thickness_m=2.0)
        assert len(intervals) == 1
        assert intervals[0]["from_depth"] == 0.0
        assert intervals[0]["to_depth"] == 4.0

    def test_single_waste_over_threshold_breaks(self):
        """单个夹石段 3m > 2m → 断开。"""
        df = _df(
            [
                ("ZK1", 0.0, 1.0, 0.8),
                ("ZK1", 1.0, 4.0, 0.2),  # 夹石 3m
                ("ZK1", 4.0, 5.0, 0.9),
            ]
        )
        intervals = merge_continuous_intervals(df, waste_thickness_m=2.0)
        assert len(intervals) == 2

    def test_reset_cumulative_waste_after_candidate(self):
        """候选行后累计夹石应重置：夹石1.5+候选+夹石1.5 各不叠加。

        结构：候选 → 夹石1.5 → 候选 → 夹石1.5 → 候选
        累计夹石在两段候选之间分别计算，均 ≤2m → 合并为一段。
        """
        df = _df(
            [
                ("ZK1", 0.0, 1.0, 0.8),
                ("ZK1", 1.0, 2.5, 0.2),  # 夹石 1.5m（累计 1.5）
                ("ZK1", 2.5, 3.0, 0.7),  # 候选 → 重置累计
                ("ZK1", 3.0, 4.5, 0.2),  # 夹石 1.5m（累计 1.5）
                ("ZK1", 4.5, 5.5, 0.9),
            ]
        )
        intervals = merge_continuous_intervals(df, waste_thickness_m=2.0)
        assert len(intervals) == 1
        assert intervals[0]["from_depth"] == 0.0
        assert intervals[0]["to_depth"] == 5.5


class TestBasicMerge:
    def test_all_candidates_merge_into_one(self):
        df = _df(
            [
                ("ZK1", 0.0, 1.0, 0.8),
                ("ZK1", 1.0, 2.0, 0.9),
                ("ZK1", 2.0, 3.0, 0.6),
            ]
        )
        intervals = merge_continuous_intervals(df, waste_thickness_m=2.0)
        assert len(intervals) == 1
        assert intervals[0]["thickness_m"] == pytest.approx(3.0)

    def test_no_candidates_returns_empty(self):
        df = _df(
            [
                ("ZK1", 0.0, 1.0, 0.2),
                ("ZK1", 1.0, 2.0, 0.1),
            ]
        )
        assert merge_continuous_intervals(df, waste_thickness_m=2.0) == []

    def test_separate_holes_independent(self):
        df = _df(
            [
                ("ZK1", 0.0, 1.0, 0.8),
                ("ZK2", 0.0, 1.0, 0.9),
            ]
        )
        intervals = merge_continuous_intervals(df, waste_thickness_m=2.0)
        assert len(intervals) == 2
        assert {iv["hole_id"] for iv in intervals} == {"ZK1", "ZK2"}
