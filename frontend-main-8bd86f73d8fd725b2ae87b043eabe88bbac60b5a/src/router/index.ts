import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";
import { usePermission } from "@/composables/usePermission";
import { useUserStore } from "@/stores/user";
import { adminRoutes } from "@/modules/admin/routes";

export const constantRoutes: RouteRecordRaw[] = [
  // —— 业务平台 ——
  {
    path: "/login",
    name: "Login",
    component: () => import("@/views/auth/LoginView.vue"),
    meta: { requiresAuth: false, title: "登录" },
  },
  {
    path: "/admin/login",
    name: "AdminLogin",
    component: () => import("@/modules/admin/views/AdminLoginView.vue"),
    meta: { requiresAuth: false, title: "后台登录" },
  },
  {
    path: "/",
    component: () => import("@/layouts/PlatformLayout.vue"),
    children: [
      {
        path: "",
        name: "ConversationHome",
        component: () => import("@/views/platform/ConversationHomeView.vue"),
        meta: { title: "会话工作台" },
      },
      {
        path: "artifacts",
        name: "ArtifactCenter",
        component: () => import("@/views/platform/ArtifactCenterView.vue"),
        meta: { title: "产物中心" },
      },
    ],
  },
  // —— 知识库：独立布局，与会话工作台隔离 ——
  {
    path: "/knowledge",
    component: () => import("@/layouts/KnowledgeLayout.vue"),
    children: [
      {
        path: "",
        name: "KnowledgeManage",
        component: () => import("@/views/platform/knowledge/KnowledgeManageView.vue"),
        meta: { title: "我的知识库" },
      },
      {
        path: "global",
        name: "KnowledgeGlobal",
        component: () => import("@/views/platform/knowledge/KnowledgeGlobalView.vue"),
        meta: { title: "全局资料" },
      },
      {
        path: "qa",
        name: "KnowledgeQa",
        component: () => import("@/views/platform/knowledge/KnowledgeQaView.vue"),
        meta: { title: "知识库问答" },
      },
    ],
  },
  // —— 记忆中心：独立布局 ——
  {
    path: "/memory",
    component: () => import("@/layouts/MemoryLayout.vue"),
    children: [
      {
        path: "",
        redirect: { name: "MemoryGlobal" },
      },
      {
        path: "global",
        name: "MemoryGlobal",
        component: () => import("@/views/platform/memory/MemoryGlobalView.vue"),
        meta: { title: "个人偏好" },
      },
      {
        path: "project",
        name: "MemoryProject",
        component: () => import("@/views/platform/memory/MemoryProjectView.vue"),
        meta: { title: "项目记忆" },
      },
    ],
  },
  {
    path: "/workbench/demo",
    name: "WorkbenchDemo",
    component: () => import("@/views/platform/workbench/WorkbenchDemoView.vue"),
    meta: { title: "Workbench 组件 Demo" },
  },
  // —— 管理后台：独立入口 /admin/login，与业务平台布局隔离 ——
  adminRoutes,
];

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: constantRoutes,
  scrollBehavior: () => ({ left: 0, top: 0 }),
});

router.beforeEach(async (to) => {
  const userStore = useUserStore();
  const needAuth = to.meta.requiresAuth !== false;
  const isAdminRoute = to.path.startsWith("/admin");
  const isAdminLogin = to.path === "/admin/login";

  if (userStore.isLoggedIn) {
    await userStore.initSession().catch(() => undefined);
  }

  if (isAdminLogin) {
    if (userStore.isLoggedIn) {
      const { hasAdminAccess } = usePermission();
      if (hasAdminAccess.value) {
        return { path: "/admin/dashboard" };
      }
    }
    return true;
  }

  if (needAuth && !userStore.isLoggedIn) {
    const loginPath = isAdminRoute ? "/admin/login" : "/login";
    return { path: loginPath, query: { redirect: to.fullPath } };
  }

  if (to.matched.some((record) => record.meta.requiresAdmin)) {
    const { hasAdminAccess, hasPermission, isSuperAdmin } = usePermission();
    if (!hasAdminAccess.value) {
      return { path: "/admin/forbidden" };
    }
    if (to.matched.some((record) => record.meta.requiresSuperAdmin) && !isSuperAdmin.value) {
      return { path: "/admin/forbidden" };
    }
    const permission = to.meta.permission as string | undefined;
    if (permission && !to.meta.skipPermissionCheck && !hasPermission(permission)) {
      return { path: "/admin/forbidden" };
    }
  }

  if (to.path === "/login" && userStore.isLoggedIn) {
    return { path: "/" };
  }

  return true;
});

export default router;
