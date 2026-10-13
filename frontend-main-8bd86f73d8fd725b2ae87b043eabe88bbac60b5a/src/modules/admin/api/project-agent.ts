/**
 * Admin 项目 Agent 启停 API
 *
 * @see backend/frontend-integration-guide.md §12.4
 * @see OpenAPI /api/v1/admin/project-agent/*
 */
import type { AdminProjectAgent, EnableProjectAgentPayload } from "../types";
import { request } from "@/utils/request";

export function enableProjectAgentApi(payload: EnableProjectAgentPayload) {
  return request<AdminProjectAgent>("/admin/project-agent/enable", {
    method: "POST",
    body: payload,
  });
}

export function disableProjectAgentApi(projectAgentId: string) {
  return request<AdminProjectAgent>("/admin/project-agent/disable", {
    method: "POST",
    body: { project_agent_id: projectAgentId },
  });
}
