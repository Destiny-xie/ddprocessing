/**
 * 健康检查
 *
 * - /portal/health、/admin/health：各模块探活（走 /api/v1）
 *
 * @see backend/frontend-integration-guide.md §1.5
 */
import { request } from "@/utils/request";

export function fetchPortalHealthApi() {
  return request<{ status: string }>("/portal/health", { method: "GET" });
}
