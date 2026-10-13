/**
 * Admin 模块健康检查
 *
 * @see backend/frontend-integration-guide.md §1.5
 * @see OpenAPI GET /api/v1/admin/health
 */
import { request } from "@/utils/request";

export function fetchAdminHealthApi() {
  return request<Record<string, string>>("/admin/health", { method: "GET" });
}
