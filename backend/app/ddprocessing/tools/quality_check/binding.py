"""DeerFlow binding for a full structured drillhole QC report."""

from langchain_core.tools import tool

from app.ddprocessing.tools.quality_check.adapter import check_all
from app.ddprocessing.utils.dataset_utils import resolve_dataset_id
from deerflow.tools.types import Runtime


@tool
def run_quality_check(dataset_id: str | None = None, runtime: Runtime = None) -> dict:
    """对当前结构化钻孔数据集运行全部 10 项质控，返回分级报告及规则覆盖状态。

    Args:
        dataset_id: 已登记数据集 ID，省略时使用当前会话的数据集。
    """
    selected = resolve_dataset_id(dataset_id, runtime) if dataset_id != "" else ""
    return check_all(selected)
