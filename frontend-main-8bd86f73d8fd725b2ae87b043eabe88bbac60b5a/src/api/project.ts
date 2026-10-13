/**
 * Portal 项目 API
 *
 * 项目列表供页头 / 侧栏使用。
 *
 * @see backend/frontend-integration-guide.md §5
 */
import type { PaginatedListResponse } from "@/types/api";
import type { Project, ProjectDetail } from "@/types/project";
import { request } from "@/utils/request";

export interface CreateProjectPayload {
  name: string;
  code: string;
  description?: string | null;
  status?: string;
  sort_order?: number;
}

export async function fetchProjectListApi() {
  const data = await request<PaginatedListResponse<Project>>("/portal/project/list", {
    method: "GET",
  });
  return data.infoLists;
}

export function fetchProjectDetailApi(projectId: string) {
  return request<ProjectDetail>(`/portal/project/detail?project_id=${projectId}`, {
    method: "GET",
  });
}

export function createProjectApi(payload: CreateProjectPayload) {
  return request<Project>("/portal/project/create", { method: "POST", body: payload });
}

export function updateProjectApi(payload: Partial<CreateProjectPayload> & { id: string }) {
  return request<Project>("/portal/project/update", { method: "POST", body: payload });
}
