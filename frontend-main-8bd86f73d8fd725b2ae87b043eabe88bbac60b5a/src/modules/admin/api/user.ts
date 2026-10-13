/**
 * Admin 用户管理 API
 *
 * @see backend/frontend-integration-guide.md §12.1
 * @see OpenAPI /api/v1/admin/user/*
 */
import type {
  AdminListResponse,
  AdminUser,
  AdminUserGrantRolesResult,
  AdminUserListQuery,
  CreateAdminUserPayload,
  UpdateAdminUserPayload,
} from "../types";
import { request } from "@/utils/request";

export function fetchAdminUserListApi(query: AdminUserListQuery = {}) {
  return request<AdminListResponse<AdminUser>>("/admin/user/list", {
    method: "GET",
    params: query,
  });
}

export function createAdminUserApi(payload: CreateAdminUserPayload) {
  return request<AdminUser>("/admin/user/create", { method: "POST", body: payload });
}

export function updateAdminUserApi(payload: UpdateAdminUserPayload) {
  return request<AdminUser>("/admin/user/update", { method: "POST", body: payload });
}

export function disableAdminUserApi(userId: string) {
  return request<AdminUser>("/admin/user/disable", { method: "POST", body: { id: userId } });
}

export function grantAdminUserRolesApi(userId: string, roleCodes: string[]) {
  return request<AdminUserGrantRolesResult>("/admin/user/grant-roles", {
    method: "POST",
    body: { user_id: userId, role_codes: roleCodes },
  });
}
