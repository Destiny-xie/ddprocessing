/**
 * Agent Chat 请求/响应类型
 *
 * 与 portal/agent/chat 配套；确认消息需配合 HarnessConfirmationCard 渲染。
 */
import type { AgentConfirmation } from "@/types/confirmation";

/** GET /portal/agent/list — 全局活跃智能体 */
export interface PortalAgent {
  id: string;
  name: string;
  code: string;
  description: string | null;
  status: string;
  sort_order: number;
}

/** 当前前端使用的编排动作（项目创建已优先走 SSE confirmation） */
export type AgentChatAction = "project.create";

export interface AgentChatPayload {
  action: AgentChatAction;
  params?: Record<string, unknown>;
  conversation_id?: string;
  content?: string;
}

export interface AgentChatMessage {
  role: string;
  content: string;
  message_type?: string;
  messageType?: string;
  payload?: Record<string, unknown>;
}

export interface AgentChatResult {
  messages: AgentChatMessage[];
  confirmation?: AgentConfirmation;
}
