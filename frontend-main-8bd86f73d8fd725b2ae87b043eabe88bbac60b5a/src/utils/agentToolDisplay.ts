import type { Component } from "vue";
import {
  DataAnalysis,
  Document,
  EditPen,
  Folder,
  Link,
  List,
  Monitor,
  Picture,
  QuestionFilled,
  Search,
  Setting,
  Tools,
} from "@element-plus/icons-vue";
import {
  formatToolName,
  normalizeToolName,
  normalizeToolStatusKind,
  type ToolPayload,
} from "@/types/tool";

export type ToolStepStatus = "complete" | "active" | "pending";
export type ToolDetailKind = "markdown" | "code" | "links" | "none";

export interface ToolLinkItem {
  title: string;
  url?: string;
}

export interface ToolDisplayView {
  icon: Component;
  label: string;
  description?: string;
  detail?: string;
  detailKind: ToolDetailKind;
  links?: ToolLinkItem[];
  stepStatus: ToolStepStatus;
}

const TOOL_ICONS: Record<string, Component> = {
  web_search: Search,
  image_search: Picture,
  web_fetch: Link,
  ls: Folder,
  read_file: Document,
  write_file: EditPen,
  str_replace: EditPen,
  bash: Monitor,
  ask_clarification: QuestionFilled,
  write_todos: List,
  data_inspection: DataAnalysis,
  quality_check: DataAnalysis,
  load_aeromagnetic_data: Setting,
  diurnal_correction: Setting,
  line_cleaning: Setting,
  grid_interpolation: Setting,
};

function tryParseJson(text: string): Record<string, unknown> | null {
  const trimmed = text.trim();
  if (!trimmed.startsWith("{") && !trimmed.startsWith("[")) return null;
  try {
    const parsed = JSON.parse(trimmed) as unknown;
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      return parsed as Record<string, unknown>;
    }
  } catch {
    return null;
  }
  return null;
}

function readString(record: Record<string, unknown>, key: string) {
  const value = record[key];
  return typeof value === "string" && value.trim() ? value.trim() : undefined;
}

/** 从 tool arguments / 结果里抽一行可读说明，避免把整段 JSON 塞进描述 */
function summarizeToolArgs(args?: Record<string, unknown>): string | undefined {
  if (!args) return undefined;
  for (const key of ["path", "query", "url", "command", "description", "file_name", "title"]) {
    const value = readString(args, key);
    if (value) return value;
  }
  return undefined;
}

function summarizeToolMessage(message: string): string | undefined {
  const trimmed = message.trim();
  if (!trimmed) return undefined;
  if (trimmed.startsWith("{") || trimmed.startsWith("[")) {
    const parsed = tryParseJson(trimmed);
    return summarizeToolArgs(parsed ?? undefined) ?? "已完成";
  }
  const firstLine = trimmed.split("\n")[0]?.trim();
  if (!firstLine) return undefined;
  return firstLine.length > 80 ? `${firstLine.slice(0, 80)}…` : firstLine;
}

/** 优先真实工具名；缺失时用入参/结果推断，避免只显示「工具调用」 */
function resolveToolLabel(payload: ToolPayload, parsed: Record<string, unknown> | null): string {
  const named = formatToolName(payload.name);
  if (named) return named;

  const fromArgs =
    summarizeToolArgs(payload.arguments) ?? (parsed ? summarizeToolArgs(parsed) : undefined);
  if (fromArgs) return fromArgs;

  const fromMessage = summarizeToolMessage(payload.message);
  if (fromMessage && fromMessage !== "已完成") return fromMessage;

  return "";
}

/** 无有效名称/说明的工具步骤不展示 */
export function isDisplayableToolPayload(payload: ToolPayload): boolean {
  return Boolean(resolveToolLabel(payload, tryParseJson(payload.message)));
}

function resolveToolDescription(
  payload: ToolPayload,
  parsed: Record<string, unknown> | null,
  label: string
): string | undefined {
  const fromArgs =
    summarizeToolArgs(payload.arguments) ?? (parsed ? summarizeToolArgs(parsed) : undefined);
  if (fromArgs && fromArgs !== label) return fromArgs;

  const fromMessage = summarizeToolMessage(payload.message);
  if (fromMessage && fromMessage !== label && fromMessage !== "已完成") return fromMessage;

  const kind = normalizeToolStatusKind(payload.status);
  if (kind === "running") return "执行中…";
  if (kind === "error") return "执行失败";
  if (payload.message.trim()) return "已完成";
  return undefined;
}

export function resolveToolStepStatus(
  status: string,
  isLast = false,
  streamActive = false
): ToolStepStatus {
  const kind = normalizeToolStatusKind(status);
  // 仅在流仍进行中时旋转；结束后即使 status 仍为 running 也不转
  if (kind === "running") return streamActive ? "active" : "complete";
  if (kind === "default" && isLast) return "pending";
  return "complete";
}

function resolveWebSearch(
  payload: ToolPayload,
  parsed: Record<string, unknown> | null
): ToolDisplayView {
  const query = parsed ? readString(parsed, "query") : undefined;
  const links = Array.isArray(parsed?.results)
    ? (parsed.results
        .map((item) => {
          if (!item || typeof item !== "object") return null;
          const record = item as Record<string, unknown>;
          const title = readString(record, "title");
          if (!title) return null;
          const link: ToolLinkItem = {
            title,
            url: readString(record, "source_url") ?? readString(record, "url"),
          };
          return link;
        })
        .filter((item): item is ToolLinkItem => item !== null) as ToolLinkItem[])
    : undefined;

  return {
    icon: TOOL_ICONS.web_search,
    label: query ? `搜索：${query}` : "搜索相关信息",
    detailKind: links?.length ? "links" : payload.message ? "markdown" : "none",
    detail: links?.length ? undefined : payload.message,
    links,
    stepStatus: resolveToolStepStatus(payload.status),
  };
}

function resolvePathTool(
  payload: ToolPayload,
  parsed: Record<string, unknown> | null,
  fallbackLabel: string,
  icon: Component
): ToolDisplayView {
  const path = parsed ? readString(parsed, "path") : undefined;
  const description = parsed ? readString(parsed, "description") : undefined;
  const message = payload.message.trim();

  return {
    icon,
    label: description ?? fallbackLabel,
    description: path ?? (message && !message.startsWith("{") ? message.split("\n")[0] : undefined),
    detail:
      message && message !== path && message !== description
        ? message
        : parsed
          ? readString(parsed, "content")
          : undefined,
    detailKind: payload.name === "bash" ? "code" : "markdown",
    stepStatus: resolveToolStepStatus(payload.status),
  };
}

export function resolveToolDisplay(
  payload: ToolPayload,
  isLast = false,
  streamActive = false
): ToolDisplayView {
  const parsed = tryParseJson(payload.message);
  const toolName = normalizeToolName(payload.name);
  const icon = (toolName && TOOL_ICONS[toolName]) || Tools;
  const stepStatus = resolveToolStepStatus(payload.status, isLast, streamActive);

  if (toolName === "web_search") {
    return { ...resolveWebSearch(payload, parsed), stepStatus };
  }

  if (toolName === "web_fetch") {
    const url =
      (payload.arguments ? readString(payload.arguments, "url") : undefined) ??
      (parsed ? readString(parsed, "url") : undefined);
    return {
      icon,
      label: "获取网页内容",
      description: url,
      detail: payload.message && payload.message !== url ? payload.message : undefined,
      detailKind: payload.message ? "markdown" : "none",
      stepStatus,
    };
  }

  if (toolName === "ls") {
    return {
      ...resolvePathTool(payload, parsed, "列出目录", Folder),
      stepStatus,
    };
  }

  if (toolName === "read_file") {
    return {
      ...resolvePathTool(payload, parsed, "读取文件", Document),
      stepStatus,
    };
  }

  if (toolName === "write_file" || toolName === "str_replace") {
    return {
      ...resolvePathTool(payload, parsed, "写入文件", EditPen),
      stepStatus,
    };
  }

  if (toolName === "bash") {
    const command =
      (payload.arguments ? readString(payload.arguments, "command") : undefined) ??
      (parsed ? readString(parsed, "command") : undefined);
    const description =
      (payload.arguments ? readString(payload.arguments, "description") : undefined) ??
      (parsed ? readString(parsed, "description") : undefined);
    const message = payload.message.trim();

    return {
      icon: Monitor,
      label: description ?? "执行命令",
      description: command,
      detail: message && message !== command ? message : undefined,
      detailKind: "code",
      stepStatus,
    };
  }

  if (toolName === "ask_clarification") {
    return {
      icon: QuestionFilled,
      label: "意图确认",
      detail: payload.message,
      detailKind: payload.message ? "markdown" : "none",
      stepStatus,
    };
  }

  if (toolName === "write_todos") {
    return {
      icon: List,
      label: "更新待办",
      detail: payload.message,
      detailKind: payload.message ? "markdown" : "none",
      stepStatus,
    };
  }

  if (toolName === "present_files") {
    const message = payload.message.trim();
    return {
      icon: Document,
      label: "展示文件",
      description:
        message && message !== "Successfully presented files"
          ? summarizeToolMessage(message)
          : undefined,
      detailKind: "none",
      stepStatus,
    };
  }

  const message = payload.message.trim();
  const label = resolveToolLabel(payload, parsed);
  return {
    icon,
    label: label || "工具调用",
    description: resolveToolDescription(payload, parsed, label || "工具调用"),
    detail: message.includes("\n") && !message.trim().startsWith("{") ? message : undefined,
    detailKind: message.includes("\n") && !message.trim().startsWith("{") ? "markdown" : "none",
    stepStatus,
  };
}
