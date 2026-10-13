import type { RouteRecordRaw } from "vue-router";

export const adminRoutes: RouteRecordRaw = {
  path: "/admin",
  component: () => import("./layouts/AdminLayout.vue"),
  meta: { requiresAdmin: true },
  children: [
    {
      path: "",
      redirect: "/admin/dashboard",
    },
    {
      path: "dashboard",
      name: "AdminDashboard",
      component: () => import("./views/AdminDashboardView.vue"),
      meta: { title: "运维概览" },
    },
    {
      path: "users",
      name: "AdminUsers",
      component: () => import("./views/AdminUsersView.vue"),
      meta: { title: "用户管理", permission: "admin.user.read" },
    },
    {
      path: "roles",
      name: "AdminRoles",
      component: () => import("./views/AdminRolesView.vue"),
      meta: { title: "角色权限", permission: "admin.role.read" },
    },
    {
      path: "agents",
      name: "AdminAgents",
      component: () => import("./views/AdminAgentsView.vue"),
      meta: { title: "Agent 管理", permission: "admin.agent.read" },
    },
    {
      path: "project-agents",
      name: "AdminProjectAgents",
      component: () => import("./views/AdminProjectAgentsView.vue"),
      meta: { title: "项目 Agent", permission: "admin.project_agent.enable" },
    },
    {
      path: "audit-logs",
      name: "AdminAuditLogs",
      component: () => import("./views/AdminAuditLogView.vue"),
      meta: { title: "审计日志", permission: "admin.audit.read" },
    },
    {
      path: "knowledge",
      name: "AdminKnowledge",
      component: () => import("./views/AdminKnowledgeView.vue"),
      meta: { title: "知识库治理", requiresSuperAdmin: true },
    },
    {
      path: "settings",
      name: "AdminSettings",
      component: () => import("./views/AdminSettingsView.vue"),
      meta: { title: "系统信息" },
    },
    {
      path: "forbidden",
      name: "AdminForbidden",
      component: () => import("./views/AdminForbiddenView.vue"),
      meta: { title: "无权限", skipPermissionCheck: true },
    },
  ],
};
