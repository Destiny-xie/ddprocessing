/**
 * 后台管理类型 — 对齐 OpenAPI `/api/v1/admin/*` schemas
 *
 * @see http://14.103.219.40:20001/docs
 * @see backend/frontend-integration-guide.md §12
 */

/** UserRead */
export interface AdminUser {
  id: string;
  username: string;
  display_name: string;
  email: string | null;
  phone: string | null;
  status: string;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
}

/** RoleRead */
export interface AdminRole {
  id: string;
  code: string;
  name: string;
  platform: string;
  role_scope: string;
  description: string | null;
  status: string;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

/** PermissionRead */
export interface AdminPermission {
  id: string;
  code: string;
  name: string;
  platform: string;
  module: string;
  action: string;
  resource_type: string | null;
  description: string | null;
  status: string;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

/** AgentRead */
export interface AdminAgent {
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

/** AgentDeerflowLinkRead */
export interface AdminAgentDeerFlowLink {
  id: string;
  agent_id: string;
  deerflow_agent_name: string | null;
  deerflow_agent_kind: string;
  link_role: string;
  is_default: boolean;
  sort_order: number;
  status: string;
  created_at: string;
  updated_at: string;
}

/** AgentDetailResponse */
export interface AdminAgentDetail {
  agent: AdminAgent;
  deerflow_links: AdminAgentDeerFlowLink[];
}

/** AgentStatusResponse */
export interface AdminAgentStatus {
  total_agents: number;
  active_agents: number;
  active_agents_missing_primary: number;
  active_links: number;
  invalid_active_links: number;
}

/** DeerFlowAgentResourceRead */
export interface DeerFlowAgentOption {
  kind: string;
  name: string | null;
  display_name: string;
  description: string | null;
  model: string | null;
}

/** AgentSyncResponse */
export interface AdminAgentSyncResult {
  created: number;
  updated: number;
  linked: number;
  resources: DeerFlowAgentOption[];
}

/** AgentReloadConfigResponse */
export interface AdminAgentReloadConfigResult {
  status: string;
}

/** ProjectAgentRead */
export interface AdminProjectAgent {
  id: string;
  project_id: string;
  agent_id: string;
  name: string | null;
  description: string | null;
  status: string;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

/** AuditLogRead */
export interface AdminAuditLog {
  id: string;
  actor_id: string | null;
  actor_username: string | null;
  platform: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  result: string;
  ip_address: string | null;
  user_agent: string | null;
  request_id: string | null;
  detail: Record<string, unknown> | null;
  error_code: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

/** 后台 list 接口统一分页响应 */
export interface AdminListResponse<T> {
  infoLists: T[];
  totalNumber: string;
  pageNumber: number;
  pageSize: number;
}

/** UserGrantRolesResponse */
export interface AdminUserGrantRolesResult {
  user_id: string;
  role_codes: string[];
}

/** RoleGrantPermissionsResponse */
export interface AdminRoleGrantPermissionsResult {
  role_id: string;
  permission_codes: string[];
}

/** UserCreateRequest */
export interface CreateAdminUserPayload {
  username: string;
  password: string;
  display_name: string;
  email?: string | null;
  phone?: string | null;
  status?: string;
  role_codes?: string[];
}

/** UserUpdateRequest */
export interface UpdateAdminUserPayload {
  id: string;
  display_name?: string | null;
  email?: string | null;
  phone?: string | null;
  status?: string | null;
}

/** RoleCreateRequest */
export interface CreateAdminRolePayload {
  code: string;
  name: string;
  platform: string;
  role_scope?: string;
  description?: string | null;
  status?: string;
  sort_order?: number;
}

/** RoleUpdateRequest */
export interface UpdateAdminRolePayload {
  id: string;
  name?: string | null;
  platform?: string | null;
  role_scope?: string | null;
  description?: string | null;
  status?: string | null;
  sort_order?: number | null;
}

/** AgentCreateRequest */
export interface CreateAdminAgentPayload {
  name: string;
  code: string;
  description?: string | null;
  runtime_provider?: string;
  status?: string;
  sort_order?: number;
}

/** AgentUpdateRequest */
export interface UpdateAdminAgentPayload {
  id: string;
  name?: string | null;
  code?: string | null;
  description?: string | null;
  runtime_provider?: string | null;
  status?: string | null;
  sort_order?: number | null;
}

/** AgentLinkDeerflowRequest */
export interface LinkDeerFlowAgentPayload {
  agent_id: string;
  deerflow_agent_kind: string;
  deerflow_agent_name?: string | null;
  link_role?: string;
  is_default?: boolean;
  sort_order?: number;
  status?: string;
}

/** ProjectAgentEnableRequest */
export interface EnableProjectAgentPayload {
  project_id: string;
  agent_id: string;
  name?: string | null;
  description?: string | null;
  sort_order?: number;
}

export interface AdminPageQuery {
  pageNumber?: number;
  pageSize?: number;
}

export interface AdminUserListQuery extends AdminPageQuery {
  status?: string;
}

export interface AdminRoleListQuery extends AdminPageQuery {}

export interface AdminPermissionListQuery extends AdminPageQuery {
  platform?: string;
  status?: string;
}

export interface AdminAgentListQuery extends AdminPageQuery {
  status?: string;
}

export interface AdminAuditLogQuery extends AdminPageQuery {
  actor_id?: string;
  action?: string;
  resource_type?: string;
  result?: string;
}

export interface AdminListFetchParams {
  pageNumber: number;
  pageSize: number;
}

export type AdminListFetcher<T> = (params: AdminListFetchParams) => Promise<AdminListResponse<T>>;

export function wrapAdminListResponse<T>(
  infoLists: T[],
  pageNumber = 1,
  pageSize = infoLists.length || 20
): AdminListResponse<T> {
  return {
    infoLists,
    totalNumber: String(infoLists.length),
    pageNumber,
    pageSize,
  };
}

export function parseAdminListTotal(response: AdminListResponse<unknown>): number {
  return Number(response.totalNumber);
}
