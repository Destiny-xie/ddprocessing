"""Validate the single QC request against the shared rule contract."""

import math

from app.ddprocessing.tools.quality_check.core import RULES


def validate_selected_rules(rule_ids: list[str], tolerance_m: float) -> dict | None:
    unknown = [rule_id for rule_id in rule_ids if rule_id not in RULES]
    if not rule_ids or unknown:
        return {
            "status": "failed",
            "error_code": "QC_INVALID_RULE_IDS",
            "error": f"未知规则 ID: {unknown}" if unknown else "请指定至少一条质控规则。",
            "available_rules": list(RULES),
        }
    if not math.isfinite(tolerance_m) or tolerance_m < 0:
        return {"status": "failed", "error_code": "QC_INVALID_TOLERANCE", "error": "容差必须是非负有限数值。"}
    return None
