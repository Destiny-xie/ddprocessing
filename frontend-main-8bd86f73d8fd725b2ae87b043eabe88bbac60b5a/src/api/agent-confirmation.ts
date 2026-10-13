/**
 * Agent 确认单 API
 *
 * 确认卡 payload.action：project.create | file.domain.confirm | data_inspection.confirm | algorithm.confirm
 * 用户点击确认/拒绝后调用本组接口，后端执行对应副作用。
 *
 * @see backend/frontend-integration-guide.md §6
 */
import type { AgentConfirmation, AgentConfirmationDecisionResult } from "@/types/confirmation";
import { request } from "@/utils/request";

export interface ConfirmationActionPayload {
  comment?: string;
}

export function fetchAgentConfirmationApi(confirmationId: string) {
  return request<AgentConfirmation>(`/portal/agent-confirmation/${confirmationId}`, {
    method: "GET",
  });
}

export function confirmAgentConfirmationApi(
  confirmationId: string,
  payload: ConfirmationActionPayload = {}
) {
  return request<AgentConfirmationDecisionResult>(
    `/portal/agent-confirmation/${confirmationId}/confirm`,
    {
      method: "POST",
      body: payload,
    }
  );
}

export function rejectAgentConfirmationApi(
  confirmationId: string,
  payload: ConfirmationActionPayload = {}
) {
  return request<AgentConfirmationDecisionResult>(
    `/portal/agent-confirmation/${confirmationId}/reject`,
    {
      method: "POST",
      body: payload,
    }
  );
}
