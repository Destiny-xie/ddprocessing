/**
 * Portal 会话 API
 *
 * send-message-v2 成功时返回 SSE（text/event-stream），失败时返回 JSON envelope。
 * upload/list 为 DeerFlow 桥接后的会话内文件，与 file/list（会话附件）不同。
 */
import type { ConversationUploadFile } from "@/types/artifact";
import type {
  BoundProfessionalAgent,
  Conversation,
  ConversationDetail,
  ConversationRecommendedQuestions,
  CreateConversationPayload,
  ProjectConversationTree,
} from "@/types/conversation";
import type { SseV2WorkflowProgress } from "@/types/conversationSse";
import { ApiError, type ApiEnvelope, type PaginatedListResponse } from "@/types/api";
import { request, requestRaw } from "@/utils/request";

export interface SendMessagePayload {
  conversation_id: string;
  content: string;
  file_ids?: string[];
}

export interface AgentStateHandoff {
  id: string;
  status: string;
}

export interface AgentStateResponse {
  handoff?: AgentStateHandoff | null;
  /** 待确认卡列表，页面恢复时据此重建确认卡 */
  pending_confirmations?: Array<Record<string, unknown>> | null;
  workbench?: Record<string, unknown> | null;
  workflow_progress?: SseV2WorkflowProgress | null;
  /** 会话已绑定的专业 Agent；未绑定为 null */
  bound_professional_agent?: BoundProfessionalAgent | null;
  [key: string]: unknown;
}

/** 传入 projectId 时按项目筛选；省略时拉取独立会话（未归属项目） */
export async function fetchConversationListApi(projectId?: string | null) {
  const query = projectId ? `?project_id=${encodeURIComponent(projectId)}` : "";
  const data = await request<PaginatedListResponse<Conversation>>(
    `/portal/conversation/list${query}`,
    { method: "GET" }
  );
  return data.infoLists;
}

/** 侧栏项目树：可访问项目及其会话 + 未关联项目的独立会话 */
export function fetchConversationProjectTreeApi(params?: {
  project_status?: string;
  conversation_status?: string;
}) {
  return request<ProjectConversationTree>("/portal/conversation/project-tree", {
    method: "GET",
    params,
  });
}

export function fetchConversationDetailApi(conversationId: string) {
  return request<ConversationDetail>(
    `/portal/conversation/detail?conversation_id=${conversationId}`,
    { method: "GET" }
  );
}

export function createConversationApi(payload: CreateConversationPayload) {
  return request<Conversation>("/portal/conversation/create", {
    method: "POST",
    body: payload,
  });
}

export function deleteConversationApi(payload: { id: string }) {
  return request<null>("/portal/conversation/delete", {
    method: "POST",
    body: payload,
  });
}

export function renameConversationApi(payload: { id: string; title: string }) {
  return request<Conversation>("/portal/conversation/rename", {
    method: "POST",
    body: payload,
  });
}

/** 将独立会话归属到指定项目 */
export function assignConversationProjectApi(payload: { id: string; project_id: string }) {
  return request<Conversation>("/portal/conversation/assign-project", {
    method: "POST",
    body: payload,
  });
}

/** 中断会话当前处理（服务端停止 Agent / 工作流） */
export function stopConversationApi(payload: { conversation_id: string }) {
  return request<null>("/portal/conversation/stop", {
    method: "POST",
    body: payload,
  });
}

async function assertSseResponse(response: Response, errorMsg: string): Promise<Response> {
  const contentType = response.headers.get("content-type") ?? "";
  const requestId = response.headers.get("X-Request-ID") ?? undefined;

  // 失败时后端常返回 JSON envelope，而非 SSE
  if (contentType.includes("application/json")) {
    let envelope: ApiEnvelope<unknown>;
    try {
      envelope = (await response.json()) as ApiEnvelope<unknown>;
    } catch {
      throw new ApiError(errorMsg, response.status, requestId);
    }
    const message = envelope.message?.trim() || errorMsg;
    if (envelope.status === "error" || envelope.code !== 200 || !response.ok) {
      throw new ApiError(message, envelope.code || response.status, requestId);
    }
    throw new ApiError(message || "未知的响应格式", envelope.code || response.status, requestId);
  }

  if (!response.ok) {
    throw new ApiError(errorMsg, response.status, requestId);
  }

  if (!contentType.includes("text/event-stream")) {
    throw new ApiError("未知的响应格式", response.status, requestId);
  }

  return response;
}

/**
 * v2 发送消息并获取 SSE 流。
 * 使用 POST /portal/conversation/send-message-v2，协议版本 2。
 */
export async function sendMessageStreamV2Api(
  payload: SendMessagePayload,
  signal?: AbortSignal
): Promise<Response> {
  const response = await requestRaw("/portal/conversation/send-message-v2", {
    method: "POST",
    headers: { Accept: "text/event-stream" },
    body: payload,
    signal,
  });
  return assertSseResponse(response, "消息发送失败");
}

/**
 * 用户确认后恢复 handoff SSE 流。
 * 响应第一条事件为 workspace.open，后续为 Agent run 事件。
 */
export async function resumeHandoffApi(handoffId: string, signal?: AbortSignal): Promise<Response> {
  const response = await requestRaw(`/portal/conversation/handoff/${handoffId}/resume`, {
    method: "POST",
    headers: { Accept: "text/event-stream" },
    signal,
  });
  return assertSseResponse(response, "恢复会话失败");
}

/**
 * 进入历史会话后探测是否有执行中的流。
 * - 200 + text/event-stream：有执行中的流，继续消费（后端完整回放）
 * - 204：当前没有执行中的流，返回 null
 */
export async function fetchConversationStreamApi(
  conversationId: string,
  signal?: AbortSignal
): Promise<Response | null> {
  const response = await requestRaw("/portal/conversation/stream", {
    method: "GET",
    headers: { Accept: "text/event-stream" },
    params: { conversation_id: conversationId },
    signal,
  });

  if (response.status === 204) {
    return null;
  }

  return assertSseResponse(response, "恢复执行流失败");
}

/** 页面刷新后拉取当前确认卡 / handoff / 工作台状态 */
export function fetchAgentStateApi(conversationId: string) {
  return request<AgentStateResponse>(
    `/portal/conversation/agent-state?conversation_id=${conversationId}`,
    { method: "GET" }
  );
}

/** DeerFlow 侧已上传文件（会话上传桥接） */
export async function fetchConversationUploadListApi(conversationId: string) {
  const data = await request<{ files: ConversationUploadFile[]; count: number }>(
    `/portal/conversation/upload/list?conversation_id=${conversationId}`,
    { method: "GET" }
  );
  return data.files;
}

export function deleteConversationUploadApi(payload: {
  conversation_id: string;
  filename: string;
}) {
  return request<null>("/portal/conversation/upload/delete", {
    method: "POST",
    body: payload,
  });
}

/**
 * 拉取推荐问题。
 * - 传入 conversationId：会话内追问推荐
 * - 不传：主界面/落地页推荐（服务端按用户上下文生成）
 */
export function fetchRecommendedQuestionsApi(conversationId?: string | null, count = 3) {
  return request<ConversationRecommendedQuestions>("/portal/conversation/recommended-questions", {
    method: "GET",
    params: {
      conversation_id: conversationId || undefined,
      count,
    },
  });
}
