"""DeerFlow binding for selected structured drillhole QC rules."""

from langchain_core.tools import tool

from app.ddprocessing.tools.single_quality_check.adapter import check_selected
from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime


@tool
def run_single_quality_check(
    rule_ids: list[str],
    dataset_id: str | None = None,
    tolerance_m: float = 0.01,
    runtime: Runtime = None,
) -> dict:
    """只执行指定的质控规则，返回异常明细、规则状态及来源表。

    可选规则为 sample_length、depth_overlap、depth_gap、invalid_depth_order、
    core_gt_sample、coord_anomaly、angle_out_of_range、length_inconsistency、
    coord_nulls 和 coord_outliers。

    Args:
        rule_ids: 要执行的规则 ID，例如 ["coord_nulls", "angle_out_of_range"]。
        dataset_id: 已登记数据集 ID，省略时使用当前会话的数据集。
        tolerance_m: 有效的非负容差，单位米，仅用于长度及区间规则。
    """
    selected = resolve_dataset_id(dataset_id, runtime) if dataset_id != "" else ""
    return check_selected(rule_ids, selected, tolerance_m)
