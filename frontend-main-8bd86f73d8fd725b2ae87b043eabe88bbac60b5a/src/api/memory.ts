/**
 * 用户长期记忆 API
 *
 * @see backend/user-memory-frontend-integration.md
 */
import type { PaginatedListResponse } from "@/types/api";
import type {
  CompactMemoryPayload,
  CompactProjectMemoryPayload,
  DeleteMemoryPayload,
  DeleteProjectMemoryPayload,
  RestoreGlobalMemoryPayload,
  RestoreProjectMemoryPayload,
  UpdateGlobalMemoryPayload,
  UpdateProjectMemoryPayload,
  UserMemoryDeleteResult,
  UserMemoryDocument,
  UserMemoryRevisionListResponse,
  UserProjectMemoryListItem,
} from "@/types/memory";
import { request } from "@/utils/request";

// ── 全局记忆 ────────────────────────────────────────────────

export function fetchGlobalMemoryApi() {
  return request<UserMemoryDocument>("/portal/memory/global", {
    method: "GET",
  });
}

export function updateGlobalMemoryApi(payload: UpdateGlobalMemoryPayload) {
  return request<UserMemoryDocument>("/portal/memory/global/update", {
    method: "POST",
    body: payload,
  });
}

export function deleteGlobalMemoryApi(payload: DeleteMemoryPayload) {
  return request<UserMemoryDeleteResult>("/portal/memory/global/delete", {
    method: "POST",
    body: payload,
  });
}

export function fetchGlobalMemoryRevisionsApi() {
  return request<UserMemoryRevisionListResponse>("/portal/memory/global/revisions", {
    method: "GET",
  });
}

export function restoreGlobalMemoryApi(payload: RestoreGlobalMemoryPayload) {
  return request<UserMemoryDocument>("/portal/memory/global/restore", {
    method: "POST",
    body: payload,
  });
}

export function compactGlobalMemoryApi(payload: CompactMemoryPayload) {
  return request<UserMemoryDocument>("/portal/memory/global/compact", {
    method: "POST",
    body: payload,
  });
}

// ── 项目记忆 ────────────────────────────────────────────────

export function fetchProjectMemoryListApi(params?: {
  pageNumber?: number;
  pageSize?: number;
  project_status?: string;
  keyword?: string;
}) {
  return request<PaginatedListResponse<UserProjectMemoryListItem>>("/portal/memory/project/list", {
    method: "GET",
    params,
  });
}

export function fetchProjectMemoryDetailApi(projectId: string) {
  return request<UserMemoryDocument>("/portal/memory/project/detail", {
    method: "GET",
    params: { project_id: projectId },
  });
}

export function updateProjectMemoryApi(payload: UpdateProjectMemoryPayload) {
  return request<UserMemoryDocument>("/portal/memory/project/update", {
    method: "POST",
    body: payload,
  });
}

export function deleteProjectMemoryApi(payload: DeleteProjectMemoryPayload) {
  return request<UserMemoryDeleteResult>("/portal/memory/project/delete", {
    method: "POST",
    body: payload,
  });
}

export function fetchProjectMemoryRevisionsApi(projectId: string) {
  return request<UserMemoryRevisionListResponse>("/portal/memory/project/revisions", {
    method: "GET",
    params: { project_id: projectId },
  });
}

export function restoreProjectMemoryApi(payload: RestoreProjectMemoryPayload) {
  return request<UserMemoryDocument>("/portal/memory/project/restore", {
    method: "POST",
    body: payload,
  });
}

export function compactProjectMemoryApi(payload: CompactProjectMemoryPayload) {
  return request<UserMemoryDocument>("/portal/memory/project/compact", {
    method: "POST",
    body: payload,
  });
}
