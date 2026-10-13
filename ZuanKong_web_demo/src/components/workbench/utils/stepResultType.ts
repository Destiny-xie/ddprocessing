import type { WorkbenchStepId, WorkbenchStepStatus } from "../types";

/**
 * 钻孔数据处理演示：所有已到达的步骤均可点击导航到对应页面。
 */
export function isStepNavigable(_stepId: WorkbenchStepId, status: WorkbenchStepStatus) {
  return status === "completed" || status === "current";
}

export function resolveStepResultType(_stepId: WorkbenchStepId) {
  return undefined;
}
