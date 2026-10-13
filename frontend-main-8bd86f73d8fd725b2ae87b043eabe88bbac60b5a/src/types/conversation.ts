import type { Project } from "@/types/project";
import {
  isToolResultPlaceholder,
  isUserFacingClarificationTool,
  normalizeToolName,
  type ToolPayload,
} from "@/types/tool";
import type { AgentPhase } from "@/types/conversationSse";

export type { AgentPhase };

/** 会话永久绑定的专业 Agent（handoff completed 后写入） */
export interface BoundProfessionalAgent {
  id: string;
  name: string;
  code: string;
  description: string | null;
  runtime_provider: string;
  status: string;
  sort_order: number;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Conversation {
  id: string;
  owner_user_id: string;
  project_id: string | null;
  deerflow_thread_id: string | null;
  conversation_type: string;
  active_agent_id: string | null;
  title: string | null;
  status: string;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
  /** 已绑定专业 Agent id；未绑定为 null */
  bound_professional_agent_id?: string | null;
  /** 已绑定专业 Agent 详情；未绑定为 null */
  bound_professional_agent?: BoundProfessionalAgent | null;
}

export interface ConversationMessage {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  message_type?: string;
  messageType?: string;
  payload?: Record<string, unknown> | null;
  seq: number;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationRun {
  id: string;
  conversation_id: string;
  project_agent_id: string;
  agent_id: string;
  deerflow_agent_name: string | null;
  deerflow_run_id: string | null;
  status: string;
  input_message_id: string | null;
  started_at: string | null;
  finished_at: string | null;
  error_message: string | null;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  total_tokens: number | null;
  created_at: string;
  updated_at: string;
}

export interface ConversationTokenUsage {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  run_count: number;
}

export interface ConversationDetail {
  conversation: Conversation;
  messages: ConversationMessage[];
  runs: ConversationRun[];
  token_usage?: ConversationTokenUsage;
}

export interface CreateConversationPayload {
  project_id?: string | null;
  title?: string;
}

/**
 * GET /portal/conversation/recommended-questions 单条推荐。
 * conversation_id 可选：不传时用于主界面落地页推荐。
 */
export interface RecommendedQuestion {
  id: string;
  label: string;
  prompt: string;
}

/**
 * 推荐追问阶段。以下阶段返回空 questions 属于正常情况，前端直接隐藏即可：
 * awaiting_confirmation / awaiting_processing / awaiting_upload
 */
export type RecommendedQuestionsStage =
  | "awaiting_confirmation"
  | "awaiting_processing"
  | "awaiting_upload"
  | string;

/** GET /portal/conversation/recommended-questions 响应 data */
export interface ConversationRecommendedQuestions {
  stage: RecommendedQuestionsStage;
  questions: RecommendedQuestion[];
}

/** GET /portal/conversation/project-tree 中单个项目节点 */
export interface ProjectConversationTreeNode {
  project: Project;
  conversations: Conversation[];
  conversation_count: number;
}

/** GET /portal/conversation/project-tree 响应 */
export interface ProjectConversationTree {
  projects: ProjectConversationTreeNode[];
  unassigned_conversations: Conversation[];
  project_count: number;
  conversation_count: number;
}

/** 助手消息片段：执行步骤用 stepId 聚合，phase 区分执行区与最终区 */
export type AgentMessageSegment =
  | { kind: "text"; text: string }
  | { kind: "thinking"; text: string; stepId: string; phase: AgentPhase }
  | { kind: "tool"; tool: ToolPayload; stepId: string; phase: AgentPhase };

export type AgentSegmentMeta = {
  stepId: string;
  phase: AgentPhase;
};

/** 智能体面板消息（含确认卡、工具步骤等扩展字段） */
export interface AgentMessage {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  messageType?: string;
  payload?: Record<string, unknown>;
  streaming?: boolean;
  /** 消息创建时间（ISO），用于气泡旁时间展示 */
  createdAt?: string;
  /** 按 phase / stepId 分区后的片段 */
  segments?: AgentMessageSegment[];
}

export function syncAgentMessageContent(msg: AgentMessage) {
  if (!msg.segments?.length) return;
  msg.content = msg.segments
    .filter(
      (segment): segment is Extract<AgentMessageSegment, { kind: "text" }> =>
        segment.kind === "text"
    )
    .map((segment) => segment.text)
    .join("");
}

export function stripToolResultPlaceholders(msg: AgentMessage) {
  if (!msg.segments?.length) return;
  msg.segments = msg.segments.filter(
    (segment) => segment.kind !== "text" || !isToolResultPlaceholder(segment.text.trim())
  );
  syncAgentMessageContent(msg);
}

/** 最终思考 / 正文区域起点（用于把新执行步骤插到其前） */
function findFinalRegionStart(segments: AgentMessageSegment[]): number {
  return segments.findIndex(
    (segment) =>
      segment.kind === "text" || (segment.kind === "thinking" && segment.phase === "final")
  );
}

function isSameExecutionStep(segment: AgentMessageSegment, stepId: string): boolean {
  return (
    (segment.kind === "thinking" || segment.kind === "tool") &&
    segment.phase === "execution" &&
    segment.stepId === stepId
  );
}

export function appendAgentThinkingSegment(
  msg: AgentMessage,
  content: string,
  meta: AgentSegmentMeta
) {
  if (!content) return;
  if (!msg.segments) msg.segments = [];

  if (meta.phase === "final") {
    const idx = msg.segments.findIndex(
      (segment) => segment.kind === "thinking" && segment.phase === "final"
    );
    if (idx !== -1) {
      const existing = msg.segments[idx];
      if (existing.kind === "thinking") {
        msg.segments = [
          ...msg.segments.slice(0, idx),
          { ...existing, text: existing.text + content },
          ...msg.segments.slice(idx + 1),
        ];
      }
      return;
    }

    const segment: AgentMessageSegment = {
      kind: "thinking",
      text: content,
      stepId: meta.stepId,
      phase: "final",
    };
    const textIdx = msg.segments.findIndex((item) => item.kind === "text");
    if (textIdx === -1) {
      msg.segments = [...msg.segments, segment];
    } else {
      msg.segments = [...msg.segments.slice(0, textIdx), segment, ...msg.segments.slice(textIdx)];
    }
    return;
  }

  const stepEntries = msg.segments
    .map((segment, index) => ({ segment, index }))
    .filter(({ segment }) => isSameExecutionStep(segment, meta.stepId));

  if (stepEntries.length) {
    const last = stepEntries[stepEntries.length - 1];
    if (last.segment.kind === "thinking") {
      const existing = msg.segments[last.index];
      if (existing.kind === "thinking") {
        msg.segments = [
          ...msg.segments.slice(0, last.index),
          { ...existing, text: existing.text + content },
          ...msg.segments.slice(last.index + 1),
        ];
      }
      return;
    }

    const insertAt = last.index + 1;
    msg.segments = [
      ...msg.segments.slice(0, insertAt),
      {
        kind: "thinking",
        text: content,
        stepId: meta.stepId,
        phase: "execution",
      },
      ...msg.segments.slice(insertAt),
    ];
    return;
  }

  const segment: AgentMessageSegment = {
    kind: "thinking",
    text: content,
    stepId: meta.stepId,
    phase: "execution",
  };
  const finalStart = findFinalRegionStart(msg.segments);
  if (finalStart === -1) {
    msg.segments = [...msg.segments, segment];
  } else {
    msg.segments = [
      ...msg.segments.slice(0, finalStart),
      segment,
      ...msg.segments.slice(finalStart),
    ];
  }
}

export function appendAgentTextSegment(msg: AgentMessage, delta: string) {
  if (!delta) return;
  if (!msg.segments) msg.segments = [];
  const last = msg.segments[msg.segments.length - 1];
  if (last?.kind === "text") {
    msg.segments = [...msg.segments.slice(0, -1), { kind: "text", text: last.text + delta }];
  } else {
    msg.segments = [...msg.segments, { kind: "text", text: delta }];
  }
  syncAgentMessageContent(msg);
  stripToolResultPlaceholders(msg);
}

export function setAgentTextSegmentContent(msg: AgentMessage, content: string) {
  if (isToolResultPlaceholder(content.trim())) return;
  if (!msg.segments?.length) {
    msg.segments = [{ kind: "text", text: content }];
    msg.content = content;
    return;
  }
  const hasTool = msg.segments.some((segment) => segment.kind === "tool");
  if (!hasTool) {
    msg.segments = [{ kind: "text", text: content }];
  } else {
    const last = msg.segments[msg.segments.length - 1];
    if (last?.kind === "text") {
      msg.segments = [...msg.segments.slice(0, -1), { kind: "text", text: content }];
    } else {
      msg.segments = [...msg.segments, { kind: "text", text: content }];
    }
  }
  msg.content = content;
}

export function appendAgentToolSegment(
  msg: AgentMessage,
  tool: ToolPayload,
  meta?: AgentSegmentMeta
) {
  if (!msg.segments) msg.segments = [];

  if (tool.toolCallId) {
    const existingIndex = msg.segments.findIndex(
      (segment) => segment.kind === "tool" && segment.tool.toolCallId === tool.toolCallId
    );
    if (existingIndex !== -1) {
      const existing = msg.segments[existingIndex];
      if (existing.kind === "tool") {
        const nextName = normalizeToolName(tool.name) || existing.tool.name;
        msg.segments = [
          ...msg.segments.slice(0, existingIndex),
          {
            kind: "tool",
            stepId: meta?.stepId ?? existing.stepId,
            phase: meta?.phase ?? existing.phase,
            tool: {
              ...existing.tool,
              ...tool,
              name: nextName || "unknown_tool",
              arguments: tool.arguments ?? existing.tool.arguments,
            },
          },
          ...msg.segments.slice(existingIndex + 1),
        ];
      }
      return;
    }
  }

  const stepId = meta?.stepId ?? "";
  const phase = meta?.phase ?? "execution";
  const segment: AgentMessageSegment = {
    kind: "tool",
    stepId,
    phase,
    tool: {
      ...tool,
      name: normalizeToolName(tool.name) || tool.name || "unknown_tool",
    },
  };

  if (phase === "execution" && stepId) {
    const stepEntries = msg.segments
      .map((item, index) => ({ item, index }))
      .filter(({ item }) => isSameExecutionStep(item, stepId));

    if (stepEntries.length) {
      const insertAt = stepEntries[stepEntries.length - 1].index + 1;
      msg.segments = [...msg.segments.slice(0, insertAt), segment, ...msg.segments.slice(insertAt)];
      return;
    }

    const finalStart = findFinalRegionStart(msg.segments);
    if (finalStart === -1) {
      msg.segments = [...msg.segments, segment];
    } else {
      msg.segments = [
        ...msg.segments.slice(0, finalStart),
        segment,
        ...msg.segments.slice(finalStart),
      ];
    }
    return;
  }

  msg.segments = [...msg.segments, segment];
}

export function applyAgentToolResult(msg: AgentMessage, tool: ToolPayload) {
  stripToolResultPlaceholders(msg);
  if (isUserFacingClarificationTool(tool.name)) {
    if (!tool.message) return;
    const preserved = (msg.segments ?? []).filter((segment) => segment.kind !== "text");
    msg.segments = [...preserved, { kind: "text", text: tool.message }];
    syncAgentMessageContent(msg);
    return;
  }
  appendAgentToolSegment(msg, tool);
}

function appendHistoryTextSegment(msg: AgentMessage, text: string) {
  if (!msg.segments) msg.segments = [];
  msg.segments.push({ kind: "text", text });
}

function readPayloadPhase(payload?: Record<string, unknown> | null): AgentPhase | null {
  if (payload?.phase === "execution" || payload?.phase === "final") return payload.phase;
  return null;
}

function readPayloadStepId(payload?: Record<string, unknown> | null): string {
  return typeof payload?.step_id === "string" ? payload.step_id : "";
}

function readStreamMessageId(payload?: Record<string, unknown> | null): string | null {
  return typeof payload?.stream_message_id === "string" ? payload.stream_message_id : null;
}

/** 判断 payload 是否含助手扩展内容 */
function isV2Payload(payload?: Record<string, unknown> | null): boolean {
  return !!(
    payload?.reasoning_content ||
    Array.isArray(payload?.tool_calls) ||
    payload?.phase ||
    payload?.step_id ||
    payload?.stream_message_id
  );
}

/** 按 phase / step_id 写入历史片段（与实时流 reducer 同构） */
function appendHistoryAssistantSegments(group: AgentMessage, msg: AgentMessage) {
  const payload = msg.payload;
  const phase = readPayloadPhase(payload);
  const stepId = readPayloadStepId(payload);

  if (phase === "execution") {
    if (payload?.reasoning_content) {
      appendAgentThinkingSegment(group, String(payload.reasoning_content), {
        stepId,
        phase: "execution",
      });
    }
    const toolCalls = payload?.tool_calls as
      | Array<{
          id: string;
          name: string;
          args?: Record<string, unknown>;
        }>
      | undefined;
    for (const tc of toolCalls ?? []) {
      appendAgentToolSegment(
        group,
        {
          toolCallId: tc.id,
          name: normalizeToolName(tc.name) || "unknown_tool",
          status: "completed",
          message: "",
          arguments: tc.args,
        },
        { stepId, phase: "execution" }
      );
    }
    return;
  }

  if (phase === "final") {
    if (payload?.reasoning_content) {
      appendAgentThinkingSegment(group, String(payload.reasoning_content), {
        stepId,
        phase: "final",
      });
    }
    const text = msg.content.trim();
    if (text) appendHistoryTextSegment(group, msg.content);
    return;
  }

  const text = msg.content.trim();
  if (text) appendHistoryTextSegment(group, msg.content);
}

/** 将 detail 接口中独立的 role=tool 消息合并进 assistant 气泡，与 SSE 流式展示一致 */
export function normalizeAgentMessages(messages: AgentMessage[]): AgentMessage[] {
  const result: AgentMessage[] = [];
  let group: AgentMessage | null = null;
  let groupStreamId: string | null = null;

  const flushGroup = () => {
    if (!group?.segments?.length) {
      group = null;
      groupStreamId = null;
      return;
    }
    syncAgentMessageContent(group);
    result.push(group);
    group = null;
    groupStreamId = null;
  };

  const ensureGroup = (streamId: string | null, fallbackId: string, createdAt?: string) => {
    const nextStreamId = streamId ?? fallbackId;
    if (group && groupStreamId === nextStreamId) return group;
    flushGroup();
    group = {
      id: nextStreamId,
      role: "assistant",
      content: "",
      createdAt,
      segments: [],
    };
    groupStreamId = nextStreamId;
    return group;
  };

  for (const msg of messages) {
    if (msg.streaming || msg.segments?.length) {
      flushGroup();
      result.push(msg);
      continue;
    }

    if (msg.role === "user") {
      flushGroup();
      result.push(msg);
      continue;
    }

    if (msg.messageType === "confirm") {
      flushGroup();
      result.push(msg);
      continue;
    }

    if (msg.role === "tool") {
      const streamId = readStreamMessageId(msg.payload);
      const current = ensureGroup(streamId, msg.id, msg.createdAt);
      const toolResult = msg.payload?.tool_result as Record<string, unknown> | undefined;
      if (toolResult?.tool_call_id) {
        appendAgentToolSegment(
          current,
          {
            toolCallId: String(toolResult.tool_call_id),
            name:
              normalizeToolName(toolResult.name != null ? String(toolResult.name) : "") ||
              "unknown_tool",
            status: String(toolResult.status ?? "completed"),
            message: String(toolResult.content ?? toolResult.message ?? toolResult.summary ?? ""),
          },
          {
            stepId: readPayloadStepId(msg.payload),
            phase: readPayloadPhase(msg.payload) ?? "execution",
          }
        );
      }
      continue;
    }

    const text = msg.content.trim();
    if (!text && !isV2Payload(msg.payload)) continue;

    const streamId = readStreamMessageId(msg.payload);
    const current = ensureGroup(streamId, msg.id, msg.createdAt);
    if (!current.messageType && msg.messageType) current.messageType = msg.messageType;
    if (!current.payload && msg.payload) current.payload = msg.payload;
    if (!current.createdAt && msg.createdAt) current.createdAt = msg.createdAt;

    appendHistoryAssistantSegments(current, msg);
  }

  flushGroup();
  return result;
}
