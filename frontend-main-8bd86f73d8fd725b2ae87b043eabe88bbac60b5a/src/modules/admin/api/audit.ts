/**
 * Admin 审计日志 API
 *
 * @see backend/frontend-integration-guide.md §12.5
 * @see OpenAPI GET /api/v1/admin/audit-log/list
 */
import type { AdminAuditLog, AdminAuditLogQuery, AdminListResponse } from "../types";
import { request } from "@/utils/request";

export function fetchAdminAuditLogListApi(query: AdminAuditLogQuery = {}) {
  return request<AdminListResponse<AdminAuditLog>>("/admin/audit-log/list", {
    method: "GET",
    params: query,
  });
}
