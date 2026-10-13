"""S5 多证据评分——四维证据分数回归测试。

回归点：`apply_lithology_weight` / `apply_alteration_weight` / `apply_description_weight`
之前只往 hit_evidence 塞命中记录、不写 *_score，导致 evidence 的
lithology/alteration/mineral_keywords 三个维度恒为 0（只有 grade_thickness 在起作用）。
修复后这三个维度应返回 [0,1] 的真实分数。
"""

import pathlib

import pandas as pd
import pytest
import yaml

from app.ddprocessing.operators.mineral_rules import (
    apply_alteration_weight,
    apply_description_weight,
    apply_lithology_weight,
    calc_grade_thickness,
    identify_by_grade,
    merge_continuous_intervals,
)
from app.ddprocessing.operators.preprocessing import normalize_au_grade, standardize_depth_types
from app.ddprocessing.tools.mineralization import score_mineralization_confidence_tool

FIXTURES_DIR = pathlib.Path(__file__).parent / "fixtures"
CSV_PATH = FIXTURES_DIR / "merged_test_data.csv"
CONFIG_DIR = pathlib.Path(__file__).parent.parent / "config" / "rules"
CFG = yaml.safe_load((CONFIG_DIR / "mineralization_v2.yaml").read_text("utf-8"))
WEIGHTS = CFG["weights"]


def _prep(df):
    return normalize_au_grade(standardize_depth_types(df))


def _build_evidence(iv, df):
    """与 score_mineralization_confidence_tool 相同的 evidence 构建。"""
    return {
        "grade_thickness": min(iv.get("grade_thickness", 0) / 10.0, 1.0),
        "lithology": iv.get("lithology_score", 0),
        "alteration": iv.get("alteration_score", 0),
        "mineral_keywords": iv.get("description_score", 0),
        "structure": 0.0,
    }


@pytest.fixture(scope="module")
def df_prepped() -> pd.DataFrame:
    return _prep(pd.read_csv(CSV_PATH, dtype=str))


@pytest.fixture(scope="module")
def scored_intervals(df_prepped):
    """跑完整评分流程，返回带 evidence 的区间列表。"""
    df = identify_by_grade(df_prepped, au_threshold=0.5)
    intervals = merge_continuous_intervals(df, waste_thickness_m=2.0)
    scored = []
    for iv in intervals:
        iv = calc_grade_thickness(iv, df_prepped)
        iv = apply_lithology_weight([iv], df_prepped)[0]
        iv = apply_alteration_weight([iv], df_prepped)[0]
        iv = apply_description_weight([iv], df_prepped)[0]
        scored.append(iv)
    return scored, df_prepped


class TestKeywordScoresPopulated:
    """三处 *_score 现在应写入真实值（不再是 0.0）。"""

    def test_scores_are_written_and_in_range(self, scored_intervals):
        intervals, _ = scored_intervals
        assert intervals, "fixture 应有矿化段"
        for iv in intervals:
            for key in ["lithology_score", "alteration_score", "description_score"]:
                assert key in iv, f"缺少 {key}"
                assert 0.0 <= iv[key] <= 1.0, f"{key}={iv[key]} 超出 [0,1]"

    def test_high_grade_interval_has_nonzero_lithology_and_alteration(self, scored_intervals):
        """ZKTEST009 50-60m 含"硅化碎裂岩""黄铁矿化"等 → 岩性/蚀变分数 > 0。"""
        intervals, _ = scored_intervals
        zk009 = [iv for iv in intervals if iv["hole_id"] == "ZKTEST009"]
        assert zk009, "应有 ZKTEST009 的段"
        iv = zk009[0]
        assert iv["lithology_score"] > 0, "岩性分数应为正"
        assert iv["alteration_score"] > 0, "蚀变分数应为正"

    def test_at_least_one_dimension_nonzero_per_interval(self, scored_intervals):
        """每个区间至少岩性或蚀变有一个非零证据维度。"""
        intervals, _ = scored_intervals
        for iv in intervals:
            evidence = _build_evidence(iv, pd.DataFrame())
            active = [k for k in ("lithology", "alteration", "mineral_keywords") if evidence[k] > 0]
            assert len(active) >= 1, f"{iv['hole_id']} {iv['from_depth']}-{iv['to_depth']}m 三个证据维度全为 0"


class TestEvidenceContributesToScore:
    """证据维度应真实影响 final_score（不再只是 grade_thickness）。"""

    def test_score_exceeds_grade_thickness_only(self, df_prepped):
        """至少一段 final_score 超过仅品位厚度能贡献的最大值 0.35。"""
        result = score_mineralization_confidence_tool.invoke({"dataset_id": None, "au_threshold": 0.5})
        assert len(result["intervals"]) > 0
        max_score = max(iv["final_score"] for iv in result["intervals"])
        assert max_score > 0.35, f"最高分 {max_score} 未超过 0.35，说明除 grade_thickness 外其他维度仍未贡献"

    def test_alteration_evidence_nonzero_in_tool_output(self, df_prepped):
        """工具输出的 score_breakdown.alteration 至少一段 > 0。"""
        result = score_mineralization_confidence_tool.invoke({"dataset_id": None, "au_threshold": 0.5})
        alteration_values = [iv["score_breakdown"]["alteration"] for iv in result["intervals"]]
        assert max(alteration_values) > 0, "alteration 维度在所有段上仍为 0"

    def test_confidence_reaches_medium_or_high(self, df_prepped):
        """修复后应出现 medium 甚至 high 置信度（修复前最高只能到 low）。"""
        result = score_mineralization_confidence_tool.invoke({"dataset_id": None, "au_threshold": 0.5})
        confs = {iv["confidence"] for iv in result["intervals"]}
        assert confs & {"medium", "high"}, f"置信度全为 {confs}，未出现 medium/high"

    def test_structure_dimension_stays_zero(self, df_prepped):
        """structure 为预留维度（数据无构造列），恒 0。"""
        result = score_mineralization_confidence_tool.invoke({"dataset_id": None, "au_threshold": 0.5})
        for iv in result["intervals"]:
            assert iv["score_breakdown"]["structure"] == 0.0


class TestKeywordEvidenceHelper:
    """_keyword_evidence 的边界行为。"""

    def test_no_keyword_hit_returns_zero(self):
        from app.ddprocessing.operators.mineral_rules import _keyword_evidence

        df = pd.DataFrame(
            {
                "hole_id": ["ZK1"],
                "from_depth": [0.0],
                "to_depth": [5.0],
                "lithology_description": ["无蚀变，普通变质泥岩"],
            }
        )
        score, hit = _keyword_evidence(
            {"hole_id": "ZK1", "from_depth": 0.0, "to_depth": 5.0},
            df,
            ["lithology_description"],
            ["黄铁矿化", "硅化"],
        )
        assert score == 0.0 and hit == []

    def test_keyword_hit_scores_positive(self):
        from app.ddprocessing.operators.mineral_rules import _keyword_evidence

        df = pd.DataFrame(
            {
                "hole_id": ["ZK1"] * 2,
                "from_depth": [0.0, 5.0],
                "to_depth": [5.0, 10.0],
                "lithology_description": ["黄铁矿化发育", "硅化强烈"],
            }
        )
        score, hit = _keyword_evidence(
            {"hole_id": "ZK1", "from_depth": 0.0, "to_depth": 10.0},
            df,
            ["lithology_description"],
            ["黄铁矿化", "硅化"],
        )
        assert score > 0
        assert set(hit) == {"黄铁矿化", "硅化"}

    def test_empty_interval_returns_zero(self):
        from app.ddprocessing.operators.mineral_rules import _keyword_evidence

        df = pd.DataFrame(
            {
                "hole_id": ["ZK1"],
                "from_depth": [0.0],
                "to_depth": [5.0],
                "lithology_description": ["黄铁矿化"],
            }
        )
        score, hit = _keyword_evidence(
            {"hole_id": "OTHER_HOLE", "from_depth": 0.0, "to_depth": 5.0},
            df,
            ["lithology_description"],
            ["黄铁矿化"],
        )
        assert score == 0.0 and hit == []
