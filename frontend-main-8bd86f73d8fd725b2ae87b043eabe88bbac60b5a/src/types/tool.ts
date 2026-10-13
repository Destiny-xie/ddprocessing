/** SSE tool 事件 payload，对应 messageType=tool */
export interface ToolPayload {
  name: string;
  status: string;
  message: string;
  toolCallId?: string;
  /** tool.started 时的入参，用于展示步骤说明 */
  arguments?: Record<string, unknown>;
}

import { domainLabels } from "@/config/domain";

export const TOOL_NAME_LABELS: Record<string, string> = {
  load_aeromagnetic_data: domainLabels.loadData,
  diurnal_correction: "日变改正",
  data_inspection: "数据体检",
  quality_check: "质量检查",
  line_cleaning: "测线清洗",
  grid_interpolation: "网格插值",
  ask_clarification: "意图确认",
  present_files: "展示文件",
  web_search: "搜索",
  web_fetch: "获取网页",
  read_file: "读取文件",
  write_file: "写入文件",
  str_replace: "编辑文件",
  ls: "列出目录",
  bash: "执行命令",
  write_todos: "更新待办",
  unknown_tool: "工具调用",
};

/** 归一化工具名：去掉空串 / unknown 占位 / 常见前缀 */
export function normalizeToolName(name?: string | null): string {
  let trimmed = name?.trim() ?? "";
  if (!trimmed || trimmed === "unknown_tool") return "";
  // DeerFlow / OpenAI 风格：functions.xxx、tools.xxx、namespace/xxx
  trimmed = trimmed.replace(/^(?:functions|tools|tool)\./i, "");
  trimmed = trimmed.replace(/^[\w.-]+\//, "");
  return trimmed;
}

export function formatToolName(name: string) {
  const normalized = normalizeToolName(name);
  if (!normalized) return "";
  return TOOL_NAME_LABELS[normalized] ?? normalized.replace(/_/g, " ");
}

/** 面向用户的澄清类工具：展示 message 正文，不渲染工具卡 */
export function isUserFacingClarificationTool(name: string) {
  return name === "ask_clarification";
}

/** DeerFlow 工具结果占位文本，如 bash result、**ask_clarification result** */
export function isToolResultPlaceholder(text: string, toolName?: string) {
  const trimmed = text.trim();
  if (!trimmed) return false;
  if (toolName) {
    const spaced = toolName.replace(/_/g, " ");
    return (
      trimmed === `**${toolName} result**` ||
      trimmed === `**${spaced} result**` ||
      trimmed === `${toolName} result` ||
      trimmed === `${spaced} result`
    );
  }
  return /^\*?\*?[\w ]+ result\*?\*?$/.test(trimmed);
}

export const TOOL_STATUS_LABELS: Record<string, string> = {
  success: "完成",
  completed: "完成",
  running: "执行中",
  pending: "等待中",
  error: "失败",
  failed: "失败",
};

export type ToolStatusKind = "success" | "running" | "error" | "default";

export function normalizeToolStatusKind(status: string): ToolStatusKind {
  const normalized = status.toLowerCase();
  if (normalized === "success" || normalized === "completed") return "success";
  if (normalized === "error" || normalized === "failed") return "error";
  if (normalized === "running" || normalized === "pending") return "running";
  return "default";
}

export function formatToolStatusLabel(status: string) {
  return TOOL_STATUS_LABELS[status.toLowerCase()] ?? status;
}

function inferToolStatus(message: string, explicitStatus?: unknown) {
  if (explicitStatus) return String(explicitStatus);
  const trimmed = message.trim();
  if (!trimmed || trimmed === "(empty)") return "completed";
  if (/^error:/i.test(trimmed)) return "error";
  return "completed";
}

function parseStoredToolResult(payload: Record<string, unknown>): ToolPayload | null {
  const result = payload.tool_result as Record<string, unknown> | undefined;
  if (!result?.name && !result?.tool_call_id && !result?.toolCallId) return null;

  const message = String(result?.content ?? result?.message ?? result?.summary ?? "");
  const toolCallId = result?.tool_call_id
    ? String(result.tool_call_id)
    : result?.toolCallId
      ? String(result.toolCallId)
      : undefined;

  return {
    name: normalizeToolName(result?.name != null ? String(result.name) : "") || "unknown_tool",
    status: inferToolStatus(message, result?.status),
    message,
    toolCallId,
  };
}

export function parseToolPayload(payload?: Record<string, unknown>): ToolPayload | null {
  if (!payload) return null;

  if (payload.tool_result) {
    return parseStoredToolResult(payload);
  }

  const name = normalizeToolName(payload.name != null ? String(payload.name) : "");
  if (!name && !payload.toolCallId && !payload.tool_call_id) return null;

  const message = String(payload.message ?? payload.summary ?? payload.content ?? "");
  return {
    name: name || "unknown_tool",
    status: inferToolStatus(message, payload.status),
    message,
    toolCallId: payload.toolCallId
      ? String(payload.toolCallId)
      : payload.tool_call_id
        ? String(payload.tool_call_id)
        : undefined,
  };
}

export function buildToolPayload(data: {
  name?: string;
  status?: string;
  message?: string;
  summary?: string;
  tool_call_id?: string;
  arguments?: Record<string, unknown>;
}): ToolPayload {
  const payload: ToolPayload = {
    name: normalizeToolName(data.name) || "unknown_tool",
    status: data.status ?? "running",
    message: data.message ?? data.summary ?? "",
    toolCallId: data.tool_call_id,
  };
  if (data.arguments) payload.arguments = data.arguments;
  return payload;
}
