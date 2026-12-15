"""Load the source tables and execute the selected QC rules."""

from app.ddprocessing.tools.quality_check.adapter import run_checks
from app.ddprocessing.tools.runtime import ToolContext
from app.ddprocessing.tools.single_quality_check.core import validate_selected_rules


def check_selected(rule_ids: list[str], dataset_id: str | None, tolerance_m: float) -> dict:
    if error := validate_selected_rules(rule_ids, tolerance_m):
        return error

    run = run_checks(list(dict.fromkeys(rule_ids)), dataset_id, tolerance_m)
    return {
        **run.result_metadata(),
        "results": {key: [issue.model_dump(mode="json") for issue in issues] for key, issues in run.results.items()},
        "total_issues": sum(len(issues) for issues in run.results.values()) if run.results else None,
    }


def run(context: ToolContext, rule_ids: list[str], dataset_id: str | None = None, tolerance_m: float = 0.01) -> dict:
    with context.storage():
        return check_selected(rule_ids, context.resolve_dataset_id(dataset_id), tolerance_m)
