/**
 * 用户长期记忆相关类型
 *
 * @see backend/user-memory-frontend-integration.md
 */

export type MemoryScope = "user" | "project";

/** frontend=前端编辑 / explicit=对话明确要求 / automatic=后台自动 / migration=旧数据迁移 */
export type MemorySourceType = "frontend" | "explicit" | "automatic" | "migration";

export interface UserMemoryDocument {
  exists: boolean;
  id: string | null;
  scope: MemoryScope | string;
  project_id: string | null;
  content: string;
  version: number;
  token_count: number;
  source_type: MemorySourceType | string | null;
  source_message_id: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface UserMemoryDeleteResult {
  deleted: boolean;
  scope: MemoryScope | string;
  project_id?: string | null;
}

export interface UserProjectMemoryListItem {
  project_id: string;
  project_name: string;
  project_code: string;
  project_status: string;
  has_memory: boolean;
  memory_id: string | null;
  memory_preview: string | null;
  memory_version: number;
  memory_updated_at: string | null;
}

export interface UserMemoryRevision {
  id: string;
  version: number;
  content: string;
  token_count: number;
  source_type: MemorySourceType | string;
  change_summary: string | null;
  created_at: string;
  created_by: string | null;
}

export interface UserMemoryRevisionListResponse {
  infoLists: UserMemoryRevision[];
  totalNumber: string;
}

export interface UpdateGlobalMemoryPayload {
  content: string;
  expected_version: number;
}

export interface UpdateProjectMemoryPayload {
  project_id: string;
  content: string;
  expected_version: number;
}

export interface DeleteMemoryPayload {
  expected_version: number;
}

export interface DeleteProjectMemoryPayload {
  project_id: string;
  expected_version: number;
}

export interface RestoreGlobalMemoryPayload {
  version: number;
  expected_version: number;
}

export interface RestoreProjectMemoryPayload {
  project_id: string;
  version: number;
  expected_version: number;
}

export interface CompactMemoryPayload {
  expected_version: number;
}

export interface CompactProjectMemoryPayload {
  project_id: string;
  expected_version: number;
}
