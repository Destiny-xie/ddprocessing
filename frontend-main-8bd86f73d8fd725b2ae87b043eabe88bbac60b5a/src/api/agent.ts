/**
 * Portal Agent API
 *
 * @see backend/frontend-integration-guide.md
 */
import type { AgentChatPayload, AgentChatResult, PortalAgent } from "@/types/agent";
import type { PaginatedListResponse } from "@/types/api";
import { request } from "@/utils/request";

/** POST /portal/agent/chat — action 为 project.create（兼容旧入口） */
export function portalAgentChatApi(payload: AgentChatPayload) {
  return request<AgentChatResult>("/portal/agent/chat", {
    method: "POST",
    body: payload,
  });
}

/** GET /portal/agent/list — 全局活跃智能体列表 */
export async function fetchPortalAgentListApi() {
  const data = await request<PaginatedListResponse<PortalAgent>>("/portal/agent/list", {
    method: "GET",
  });
  return data.infoLists;
}
