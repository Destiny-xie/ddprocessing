"""Tests for summarize_qc_results and split_dataframe operators."""

import pandas as pd
import pytest

from app.ddprocessing.operators.split_dataframe import split_dataframe
from app.ddprocessing.operators.summarize_qc_results import summarize_qc_results
from app.ddprocessing.schemas.quality import QualityIssue, QualityIssueLevel, QualityIssueType


class TestSummarizeQcResults:
    """Test summarize_qc_results operator."""

    def test_empty_results(self):
        """空结果返回全零 summary."""
        summary = summarize_qc_results({})
        assert summary.total_issues == 0
        assert summary.fatal_count == 0
        assert summary.high_count == 0
        assert summary.medium_count == 0
        assert summary.low_count == 0

    def test_single_level(self):
        """单级异常计数."""
        results = {
            "check_sample_length": [
                QualityIssue(
                    rule_id="SAMPLE_LENGTH_001",
                    hole_id="ZK001",
                    from_depth=10.0,
                    to_depth=12.5,
                    issue_type=QualityIssueType.sample_length_mismatch,
                    level=QualityIssueLevel.low,
                    detail="样长 2.60 应为 2.50",
                    suggested_action="自动修复",
                    machine_fixable=True,
                ),
            ],
        }
        summary = summarize_qc_results(results)
        assert summary.total_issues == 1
        assert summary.low_count == 1
        assert summary.fatal_count == 0
        assert summary.high_count == 0
        assert summary.medium_count == 0

    def test_mixed_levels(self):
        """多级混合计数."""
        results = {
            "check_invalid_depth_order": [
                QualityIssue(
                    rule_id="INVALID_DEPTH_ORDER",
                    hole_id="ZK001",
                    from_depth=5.0,
                    to_depth=4.5,
                    issue_type=QualityIssueType.invalid_depth_order,
                    level=QualityIssueLevel.fatal,
                    detail="起始深度 >= 终止深度",
                    suggested_action="终止该孔处理",
                    machine_fixable=False,
                ),
            ],
            "check_depth_overlap": [
                QualityIssue(
                    rule_id="INTERVAL_CONTINUITY_001",
                    hole_id="ZK002",
                    from_depth=20.0,
                    to_depth=22.0,
                    issue_type=QualityIssueType.depth_overlap,
                    level=QualityIssueLevel.medium,
                    detail="重叠 0.20m",
                    suggested_action="需人工确认",
                    machine_fixable=True,
                ),
                QualityIssue(
                    rule_id="INTERVAL_CONTINUITY_001",
                    hole_id="ZK003",
                    from_depth=30.0,
                    to_depth=32.0,
                    issue_type=QualityIssueType.depth_overlap,
                    level=QualityIssueLevel.low,
                    detail="重叠 0.01m",
                    suggested_action="可自动修复",
                    machine_fixable=True,
                ),
            ],
            "check_core_gt_sample": [
                QualityIssue(
                    rule_id="CORE_LENGTH_001",
                    hole_id="ZK004",
                    from_depth=25.0,
                    to_depth=30.0,
                    issue_type=QualityIssueType.core_gt_sample,
                    level=QualityIssueLevel.high,
                    detail="岩心长 5.8 > 样长 5.0",
                    suggested_action="需人工核对",
                    machine_fixable=False,
                ),
            ],
        }
        summary = summarize_qc_results(results)
        assert summary.total_issues == 4
        assert summary.fatal_count == 1
        assert summary.high_count == 1
        assert summary.medium_count == 1
        assert summary.low_count == 1


class TestSplitDataframe:
    """Test split_dataframe operator."""

    def test_basic_split(self):
        """基本拆分功能."""
        df = pd.DataFrame(
            {
                "row_id": ["r1", "r2", "r3", "r4"],
                "hole_id": ["ZK001", "ZK001", "ZK002", "ZK002"],
                "value": [1, 2, 3, 4],
            }
        )
        clean, quarantine = split_dataframe(df, ["r1", "r3"])
        assert len(clean) == 2
        assert len(quarantine) == 2
        assert list(clean["row_id"]) == ["r2", "r4"]
        assert list(quarantine["row_id"]) == ["r1", "r3"]

    def test_empty_row_ids(self):
        """空 row_ids 返回全部在 clean."""
        df = pd.DataFrame(
            {
                "row_id": ["r1", "r2"],
                "hole_id": ["ZK001", "ZK001"],
            }
        )
        clean, quarantine = split_dataframe(df, [])
        assert len(clean) == 2
        assert len(quarantine) == 0

    def test_no_match_row_ids(self):
        """不匹配的 row_ids 不隔离任何行."""
        df = pd.DataFrame(
            {
                "row_id": ["r1", "r2"],
                "hole_id": ["ZK001", "ZK001"],
            }
        )
        clean, quarantine = split_dataframe(df, ["r3", "r4"])
        assert len(clean) == 2
        assert len(quarantine) == 0

    def test_missing_row_id_column(self):
        """缺少 row_id 列时抛出 ValueError."""
        df = pd.DataFrame({"hole_id": ["ZK001"]})
        with pytest.raises(ValueError, match="missing row_id"):
            split_dataframe(df, ["r1"])

    def test_input_not_mutated(self):
        """输入 DataFrame 不被修改."""
        df = pd.DataFrame(
            {
                "row_id": ["r1", "r2", "r3"],
                "hole_id": ["ZK001", "ZK001", "ZK001"],
            }
        )
        original = df.copy()
        split_dataframe(df, ["r1"])
        pd.testing.assert_frame_equal(df, original)
