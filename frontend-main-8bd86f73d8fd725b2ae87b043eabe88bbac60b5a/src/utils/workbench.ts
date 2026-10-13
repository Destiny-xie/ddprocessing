import type {
  WorkbenchLatestResult,
  WorkbenchPipelineStep,
  WorkbenchPipelineStepStatus,
  WorkbenchProgress,
} from "@/types/workbench";
import { resolveWorkbenchIcon } from "@/views/platform/workbench/utils/icons";
import type {
  WorkbenchIconKey,
  WorkbenchPageData,
  WorkbenchStepId,
} from "@/views/platform/workbench/types";

/** 后端返回的步骤 icon 为字符串 key */
interface ApiWorkbenchStep {
  id: string;
  label: string;
  icon: WorkbenchIconKey;
}

type ApiWorkbenchPageData = Omit<WorkbenchPageData, "steps"> & {
  steps?: ApiWorkbenchStep[];
};

function readNumber(value: unknown) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function readString(value: unknown) {
  return typeof value === "string" && value ? value : null;
}

function readPipelineStepStatus(value: unknown): WorkbenchPipelineStepStatus | null {
  if (value === "completed" || value === "in_progress" || value === "pending") {
    return value;
  }
  return null;
}

function mapPageStatusToPipelineStatus(value: unknown): WorkbenchPipelineStepStatus | null {
  if (value === "completed") return "completed";
  if (value === "current") return "in_progress";
  if (value === "pending") return "pending";
  return readPipelineStepStatus(value);
}

function readStepLabels(value: unknown): string[] {
  if (!Array.isArray(value)) return [];

  return value.flatMap((item) => {
    if (!item || typeof item !== "object") return [];
    const record = item as Record<string, unknown>;
    const label = readString(record.title) ?? readString(record.label);
    return label ? [label] : [];
  });
}

function readPipelineSteps(value: unknown): WorkbenchPipelineStep[] {
  if (!Array.isArray(value)) return [];

  return value.flatMap((item) => {
    if (!item || typeof item !== "object") return [];
    const record = item as Record<string, unknown>;
    const title = readString(record.title) ?? readString(record.label);
    const status = readPipelineStepStatus(record.status);
    if (!title || !status) return [];
    return [{ title, status }];
  });
}

function buildPipelineSteps(
  stepLabels: string[],
  currentStep: number,
  pageCompleted: boolean
): WorkbenchPipelineStep[] {
  return stepLabels.map((title, index) => {
    let stepStatus: WorkbenchPipelineStepStatus;
    if (index < currentStep) stepStatus = "completed";
    else if (index === currentStep) stepStatus = pageCompleted ? "completed" : "in_progress";
    else stepStatus = "pending";
    return { title, status: stepStatus };
  });
}

function resolveCurrentStepTitle(
  currentStep: number,
  options: {
    explicitTitle?: string | null;
    pageTag?: string;
    pageTitle?: string;
    stepLabels?: string[];
  }
): string | null {
  return (
    options.explicitTitle ??
    options.pageTag ??
    options.stepLabels?.[currentStep] ??
    options.pageTitle ??
    null
  );
}

function buildWorkbenchProgress(input: {
  currentStep: number;
  totalSteps: number;
  completedSteps?: number | null;
  currentStepTitle: string;
  status: WorkbenchPipelineStepStatus;
  steps?: WorkbenchPipelineStep[];
}): WorkbenchProgress {
  const pageCompleted = input.status === "completed";

  return {
    currentStep: input.currentStep,
    totalSteps: input.totalSteps,
    completedSteps: input.completedSteps ?? (pageCompleted ? input.totalSteps : input.currentStep),
    currentStepTitle: input.currentStepTitle,
    status: input.status,
    steps: input.steps ?? [],
  };
}

/** 从已归一化的页面数据提取顶部流水线进度 */
export function extractWorkbenchProgressFromPage(
  page: Pick<
    WorkbenchPageData,
    "steps" | "currentStep" | "totalSteps" | "status" | "pageTag" | "pageTitle"
  >
): WorkbenchProgress | null {
  const currentStep = page.currentStep;
  const totalSteps = page.totalSteps;
  if (currentStep === undefined || totalSteps === undefined) return null;

  const status = mapPageStatusToPipelineStatus(page.status) ?? "in_progress";
  const stepLabels = page.steps?.map((step) => step.label) ?? [];
  const currentStepTitle = resolveCurrentStepTitle(currentStep, {
    pageTag: page.pageTag,
    pageTitle: page.pageTitle,
    stepLabels,
  });
  if (!currentStepTitle) return null;

  return buildWorkbenchProgress({
    currentStep,
    totalSteps,
    currentStepTitle,
    status,
    steps: buildPipelineSteps(stepLabels, currentStep, status === "completed"),
  });
}

/** 从 latest / SSE payload 提取顶部流水线进度 */
export function extractWorkbenchProgress(data: Record<string, unknown>): WorkbenchProgress | null {
  const currentStep = readNumber(data.currentStep);
  const totalSteps = readNumber(data.totalSteps);
  if (currentStep === null || totalSteps === null) return null;

  const status = mapPageStatusToPipelineStatus(data.status) ?? "in_progress";
  const stepLabels = readStepLabels(data.steps);
  const currentStepTitle = resolveCurrentStepTitle(currentStep, {
    explicitTitle: readString(data.current_step_title ?? data.currentStepTitle),
    pageTag: readString(data.pageTag) ?? undefined,
    pageTitle: readString(data.pageTitle) ?? undefined,
    stepLabels,
  });
  if (!currentStepTitle) return null;

  const explicitSteps = readPipelineSteps(data.steps);

  return buildWorkbenchProgress({
    currentStep,
    totalSteps,
    completedSteps: readNumber(data.completed_steps ?? data.completedSteps),
    currentStepTitle,
    status,
    steps:
      explicitSteps.length > 0
        ? explicitSteps
        : buildPipelineSteps(stepLabels, currentStep, status === "completed"),
  });
}

function hasWorkbenchPageContent(data: Record<string, unknown>) {
  return Boolean(readString(data.pageTitle) && Array.isArray(data.blocks));
}

/**
 * 统一 latest / agent-state / SSE 的 workbench 载荷：
 * - `/workbench/latest`、SSE：页面字段在顶层（pageTitle / blocks）
 * - `/agent-state`：页面在 `page_data` 内，外层是 result 元数据
 */
function resolveWorkbenchPagePayload(data: Record<string, unknown>): Record<string, unknown> {
  const nested = data.page_data;
  if (nested && typeof nested === "object" && !Array.isArray(nested)) {
    return nested as Record<string, unknown>;
  }
  return data;
}

export function parseWorkbenchLatest(data: Record<string, unknown> | null): WorkbenchLatestResult {
  if (!data) {
    return { page: null, progress: null };
  }

  const pagePayload = resolveWorkbenchPagePayload(data);
  const progress = extractWorkbenchProgress(pagePayload) ?? extractWorkbenchProgress(data);
  const page = hasWorkbenchPageContent(pagePayload)
    ? normalizeWorkbenchPage(pagePayload as ApiWorkbenchPageData)
    : null;

  return { page, progress };
}

export function normalizeWorkbenchPage(data: ApiWorkbenchPageData): WorkbenchPageData {
  return {
    ...data,
    steps: data.steps?.map((step) => ({
      id: step.id as WorkbenchStepId,
      label: step.label,
      icon: resolveWorkbenchIcon(step.icon),
    })),
  };
}
