import type { WorkbenchStepId, WorkbenchStepStatus } from "../types";

/** 步骤 id → Workbench result_type，用于切换历史步骤结果 */
export const WORKBENCH_STEP_RESULT_TYPE: Partial<Record<WorkbenchStepId, string>> = {
  "health-check": "data_inspection",
  "diurnal-correction": "diurnal_correction",
  "line-cleaning": "line_clipping",
  "normal-field-correction": "igrf_correction",
  leveling: "leveling",
  "rtp-calc": "rtp_correction",
  "continuation-calc": "continuation",
  "map-compilation": "plotting",
  "reduction-extension": "rtp_correction",
};

export function resolveStepResultType(stepId: WorkbenchStepId) {
  return WORKBENCH_STEP_RESULT_TYPE[stepId];
}

export function isStepNavigable(stepId: WorkbenchStepId, status: WorkbenchStepStatus) {
  if (status === "pending") return false;
  return Boolean(resolveStepResultType(stepId));
}
