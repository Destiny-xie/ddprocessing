/**
 * 后台 RBAC 权限判断
 *
 * - super_admin：拥有全部权限
 * - hasAdminAccess：任一 admin.* 权限即可进入 /admin 布局
 * - hasPermission：单页 meta.permission 细粒度校验
 */
import { computed } from "vue";
import { useUserStore } from "@/stores/user";

export function usePermission() {
  const userStore = useUserStore();

  const isSuperAdmin = computed(() => userStore.userInfo?.roles?.includes("super_admin") ?? false);

  /** 是否可进入管理后台（与业务平台共用登录态） */
  const hasAdminAccess = computed(() => {
    if (isSuperAdmin.value) return true;
    return userStore.userInfo?.permissions?.some((item) => item.startsWith("admin.")) ?? false;
  });

  function hasPermission(code: string) {
    if (isSuperAdmin.value) return true;
    return userStore.userInfo?.permissions?.includes(code) ?? false;
  }

  function hasAnyPermission(codes: string[]) {
    return codes.some((code) => hasPermission(code));
  }

  return {
    isSuperAdmin,
    hasAdminAccess,
    hasPermission,
    hasAnyPermission,
  };
}
