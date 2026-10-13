/**
 * Admin Agent 与 DeerFlow 关联 API
 *
 * @see backend/frontend-integration-guide.md §12.3
 * @see OpenAPI /api/v1/admin/agent/*
 */
import type {
  AdminAgent,
  AdminAgentDeerFlowLink,
  AdminAgentDetail,
  AdminAgentListQuery,
  AdminAgentReloadConfigResult,
  AdminAgentStatus,
  AdminAgentSyncResult,
  AdminListResponse,
  AdminPageQuery,
  CreateAdminAgentPayload,
  DeerFlowAgentOption,
  LinkDeerFlowAgentPayload,
  UpdateAdminAgentPayload,
} from "../types";
import { request } from "@/utils/request";

export function fetchAdminAgentListApi(query: AdminAgentListQuery = {}) {
  return request<AdminListResponse<AdminAgent>>("/admin/agent/list", {
    method: "GET",
    params: query,
  });
}

export function fetchAdminAgentDetailApi(agentId: string) {
  return request<AdminAgentDetail>("/admin/agent/detail", {
    method: "GET",
    params: { agent_id: agentId },
  });
}

export function fetchAdminAgentStatusApi() {
  return request<AdminAgentStatus>("/admin/agent/status", { method: "GET" });
}

export function fetchDeerFlowAgentListApi(query: AdminPageQuery = {}) {
  return request<AdminListResponse<DeerFlowAgentOption>>("/admin/agent/deerflow-list", {
    method: "GET",
    params: query,
  });
}

export function createAdminAgentApi(payload: CreateAdminAgentPayload) {
  return request<AdminAgent>("/admin/agent/create", { method: "POST", body: payload });
}

export function updateAdminAgentApi(payload: UpdateAdminAgentPayload) {
  return request<AdminAgent>("/admin/agent/update", { method: "POST", body: payload });
}

export function linkDeerFlowAgentApi(payload: LinkDeerFlowAgentPayload) {
  return request<AdminAgentDeerFlowLink>("/admin/agent/link-deerflow", {
    method: "POST",
    body: payload,
  });
}

/** 全局同步 DeerFlow Agent 资源，无请求体 */
export function syncDeerFlowAgentsApi() {
  return request<AdminAgentSyncResult>("/admin/agent/sync-deerflow", { method: "POST" });
}

export function reloadDeerFlowConfigApi() {
  return request<AdminAgentReloadConfigResult>("/admin/agent/reload-config", { method: "POST" });
}
