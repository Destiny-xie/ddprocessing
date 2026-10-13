"""
summarize_qc_results — 质控检测结果分级统计 Operator

对 11 项质控检测结果进行分级统计，生成 QualityIssueSummary。
纯内存计算，不涉及任何 IO。

Input:
    results: dict[str, list[QualityIssue]] — 各检测项名称到 QualityIssue 列表的映射

Output:
    QualityIssueSummary — 分级统计摘要（total/fatal/high/medium/low）

依赖: pandas
"""

from app.ddprocessing.schemas.quality import QualityIssue, QualityIssueSummary


def summarize_qc_results(results: dict[str, list[QualityIssue]]) -> QualityIssueSummary:
    """对各检测项结果进行分级统计，生成汇总报告。

    Args:
        results: {rule_name: [QualityIssue, ...]} 的映射

    Returns:
        QualityIssueSummary — 分级统计摘要

    Raises:
        ValueError: 当 results 为空时
    """
    if not results:
        return QualityIssueSummary(
            total_issues=0,
            fatal_count=0,
            high_count=0,
            medium_count=0,
            low_count=0,
        )

    fatal_count = 0
    high_count = 0
    medium_count = 0
    low_count = 0

    for rule_name, issues in results.items():
        for issue in issues:
            level = issue.level.value if hasattr(issue.level, "value") else issue.level
            if level == "fatal":
                fatal_count += 1
            elif level == "high":
                high_count += 1
            elif level == "medium":
                medium_count += 1
            elif level == "low":
                low_count += 1

    total = fatal_count + high_count + medium_count + low_count

    return QualityIssueSummary(
        total_issues=total,
        fatal_count=fatal_count,
        high_count=high_count,
        medium_count=medium_count,
        low_count=low_count,
    )
