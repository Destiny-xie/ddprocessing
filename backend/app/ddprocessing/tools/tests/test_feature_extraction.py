"""Tests for run_feature_scoring and run_lexicon_management tools."""

from app.ddprocessing.tools.run_feature_scoring import run_feature_scoring
from app.ddprocessing.tools.run_lexicon_management import run_lexicon_management


class TestRunFeatureScoring:
    """Test feature scoring tool."""

    def test_invalid_action(self):
        """无效 action 返回错误信息."""
        result = run_feature_scoring.func(action="invalid")
        assert "error" in result

    def test_lithology_scoring(self):
        """岩性评分返回命中统计."""
        result = run_feature_scoring.func(action="lithology")
        assert "hit_count" in result
        assert "total_rows" in result
        assert "hit_ratio" in result

    def test_alteration_scoring(self):
        """蚀变评分返回命中统计."""
        result = run_feature_scoring.func(action="alteration")
        assert "hit_count" in result
        assert "total_rows" in result

    def test_prospectivity_scoring(self):
        """成矿有利度返回 Top N."""
        result = run_feature_scoring.func(action="prospectivity", top_n=5)
        assert "top_n" in result
        assert "results" in result

    def test_strength_analysis(self):
        """特征强度返回各阈值分布."""
        result = run_feature_scoring.func(action="strength")
        assert "thresholds" in result
        assert "results" in result

    def test_wallrock_analysis(self):
        """围岩分析返回矿化段统计."""
        result = run_feature_scoring.func(action="wallrock")
        assert "interval_count" in result
        assert "results" in result


class TestRunLexiconManagement:
    """Test lexicon management tool."""

    def test_invalid_action(self):
        """无效 action 返回错误."""
        result = run_lexicon_management.func(action="invalid", dataset_id=None, domains=None, runtime=None, tool_call_id="t")
        assert "无效 action" in str(result) or "error" in str(result)

    def test_scan_action(self):
        """扫描未登记词."""
        result = run_lexicon_management.func(action="scan", dataset_id=None, domains=None, runtime=None, tool_call_id="t")
        assert "total_geo_tokens" in result.update["messages"][0].content
        assert "unmapped_by_domain" in result.update["messages"][0].content

    def test_keywords_action(self):
        """提取指标关键词."""
        result = run_lexicon_management.func(action="keywords", dataset_id=None, domains=None, runtime=None, tool_call_id="t")
        assert "indicators" in result.update["messages"][0].content

    def test_apply_action_deprecated(self):
        """词典映射替换 apply 已废弃，返回引导使用 run_terminology_normalization."""
        result = run_lexicon_management.func(action="apply", dataset_id=None, domains=None, runtime=None, tool_call_id="t")
        assert "已废弃" in result.update["messages"][0].content
        assert "run_terminology_normalization" in result.update["messages"][0].content
