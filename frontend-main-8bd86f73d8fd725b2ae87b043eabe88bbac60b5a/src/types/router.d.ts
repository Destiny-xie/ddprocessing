import "vue-router";

declare module "vue-router" {
  interface RouteMeta {
    /** 页面标题 */
    title?: string;
    /** 是否需要登录，默认 true */
    requiresAuth?: boolean;
    /** 管理后台布局（需 admin 权限） */
    requiresAdmin?: boolean;
    /** 仅 super_admin 可访问 */
    requiresSuperAdmin?: boolean;
    /** 细粒度权限码 */
    permission?: string;
    /** 跳过 permission 校验（如无权限页） */
    skipPermissionCheck?: boolean;
  }
}
