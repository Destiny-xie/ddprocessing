/**
 * Admin 角色与权限 API
 *
 * @see backend/frontend-integration-guide.md §12.2
 * @see OpenAPI /api/v1/admin/role/*、/admin/permission/*
 */
import type {
  AdminListResponse,
  AdminPermission,
  AdminPermissionListQuery,
  AdminRole,
  AdminRoleGrantPermissionsResult,
  AdminRoleListQuery,
  CreateAdminRolePayload,
  UpdateAdminRolePayload,
} from "../types";
import { request } from "@/utils/request";

export function fetchAdminRoleListApi(query: AdminRoleListQuery = {}) {
  return request<AdminListResponse<AdminRole>>("/admin/role/list", {
    method: "GET",
    params: query,
  });
}

export function fetchAdminPermissionListApi(query: AdminPermissionListQuery = {}) {
  return request<AdminListResponse<AdminPermission>>("/admin/permission/list", {
    method: "GET",
    params: query,
  });
}

export function createAdminRoleApi(payload: CreateAdminRolePayload) {
  return request<AdminRole>("/admin/role/create", { method: "POST", body: payload });
}

export function updateAdminRoleApi(payload: UpdateAdminRolePayload) {
  return request<AdminRole>("/admin/role/update", { method: "POST", body: payload });
}

export function grantAdminRolePermissionsApi(roleCode: string, permissionCodes: string[]) {
  return request<AdminRoleGrantPermissionsResult>("/admin/role/grant-permissions", {
    method: "POST",
    body: { role_code: roleCode, permission_codes: permissionCodes },
  });
}
