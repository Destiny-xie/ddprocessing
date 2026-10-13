import type { WorkbenchPageData } from "@/views/platform/workbench/types";

/**
 * Workbench 结果列表项（/portal/workbench/list）
 *
 * 用于历史抽屉；点击后用 result_id 拉取完整 WorkbenchPageData。
 */
export interface WorkbenchResultSummary {
  id: string;
  result_type: string;
  title: string;
  status: string;
  created_at: string;
  updated_at: string;
}

/** /portal/workbench/latest 顶部流水线进度 */
export type WorkbenchPipelineStepStatus = "completed" | "in_progress" | "pending";

export interface WorkbenchPipelineStep {
  title: string;
  status: WorkbenchPipelineStepStatus;
}

export interface WorkbenchProgress {
  currentStep: number;
  totalSteps: number;
  completedSteps: number;
  currentStepTitle: string;
  status: WorkbenchPipelineStepStatus;
  steps: WorkbenchPipelineStep[];
}

export interface WorkbenchLatestResult {
  page: WorkbenchPageData | null;
  progress: WorkbenchProgress | null;
}

export const WORKBENCH_PIPELINE_STATUS_LABELS: Record<WorkbenchPipelineStepStatus, string> = {
  in_progress: "进行中",
  completed: "已完成",
  pending: "待处理",
};
