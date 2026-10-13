<template>
  <aside class="admin-sidebar">
    <div class="admin-sidebar__brand">
      <img :src="`${baseUrl}logo.png`" alt="" class="admin-sidebar__logo" />
      <div class="admin-sidebar__brand-text">
        <strong>管理后台</strong>
        <span>内部运维入口</span>
      </div>
    </div>

    <nav class="admin-sidebar__nav">
      <div class="admin-sidebar__section">
        <span class="admin-sidebar__section-label">工作台</span>
        <router-link
          v-for="item in workbenchItems"
          :key="item.path"
          :to="item.path"
          class="admin-sidebar__link"
          active-class="admin-sidebar__link--active"
        >
          <span class="admin-sidebar__link-icon">
            <el-icon><component :is="item.icon" /></el-icon>
          </span>
          <span>{{ item.label }}</span>
        </router-link>
      </div>

      <div v-if="managementItems.length" class="admin-sidebar__section">
        <span class="admin-sidebar__section-label">管理</span>
        <router-link
          v-for="item in managementItems"
          :key="item.path"
          :to="item.path"
          class="admin-sidebar__link"
          active-class="admin-sidebar__link--active"
        >
          <span class="admin-sidebar__link-icon">
            <el-icon><component :is="item.icon" /></el-icon>
          </span>
          <span>{{ item.label }}</span>
        </router-link>
      </div>

      <div v-if="systemItems.length" class="admin-sidebar__section">
        <span class="admin-sidebar__section-label">系统</span>
        <router-link
          v-for="item in systemItems"
          :key="item.path"
          :to="item.path"
          class="admin-sidebar__link"
          active-class="admin-sidebar__link--active"
        >
          <span class="admin-sidebar__link-icon">
            <el-icon><component :is="item.icon" /></el-icon>
          </span>
          <span>{{ item.label }}</span>
        </router-link>
      </div>
    </nav>

    <div class="admin-sidebar__footer">
      <router-link to="/" class="admin-sidebar__back">
        <el-icon><Back /></el-icon>
        返回业务平台
      </router-link>
    </div>
  </aside>
</template>

<script setup lang="ts">
/**
 * 后台侧栏：permission 为 null 表示登录即可见（概览、系统信息）。
 * super_admin 在 usePermission 中放行全部菜单。
 */
import { computed } from "vue";
import {
  Back,
  Collection,
  Cpu,
  Document,
  Grid,
  Link,
  Setting,
  User,
  UserFilled,
} from "@element-plus/icons-vue";
import { usePermission } from "@/composables/usePermission";

const baseUrl = import.meta.env.BASE_URL;
const { hasPermission, isSuperAdmin } = usePermission();

type NavItem = {
  path: string;
  label: string;
  icon: typeof Grid;
  permission: string | null;
  /** 仅超管可见 */
  superAdminOnly?: boolean;
  group: "workbench" | "management" | "system";
};

const navItems: NavItem[] = [
  { path: "/admin/dashboard", label: "概览", icon: Grid, permission: null, group: "workbench" },
  {
    path: "/admin/users",
    label: "用户管理",
    icon: User,
    permission: "admin.user.read",
    group: "management",
  },
  {
    path: "/admin/roles",
    label: "角色权限",
    icon: UserFilled,
    permission: "admin.role.read",
    group: "management",
  },
  {
    path: "/admin/agents",
    label: "Agent 管理",
    icon: Cpu,
    permission: "admin.agent.read",
    group: "management",
  },
  {
    path: "/admin/project-agents",
    label: "项目 Agent",
    icon: Link,
    permission: "admin.project_agent.enable",
    group: "management",
  },
  {
    path: "/admin/knowledge",
    label: "知识库治理",
    icon: Collection,
    permission: null,
    superAdminOnly: true,
    group: "management",
  },
  {
    path: "/admin/audit-logs",
    label: "审计日志",
    icon: Document,
    permission: "admin.audit.read",
    group: "system",
  },
  {
    path: "/admin/settings",
    label: "系统信息",
    icon: Setting,
    permission: null,
    group: "system",
  },
];

const visibleNavItems = computed(() =>
  navItems.filter((item) => {
    if (item.superAdminOnly && !isSuperAdmin.value) return false;
    return !item.permission || hasPermission(item.permission);
  })
);

const workbenchItems = computed(() =>
  visibleNavItems.value.filter((item) => item.group === "workbench")
);
const managementItems = computed(() =>
  visibleNavItems.value.filter((item) => item.group === "management")
);
const systemItems = computed(() => visibleNavItems.value.filter((item) => item.group === "system"));
</script>

<style scoped lang="scss">
.admin-sidebar {
  display: flex;
  flex-shrink: 0;
  flex-direction: column;
  width: var(--admin-sidebar-width);
  height: 100%;
  padding: 16px 12px;
  background: var(--admin-sidebar-bg);
  border-right: 1px solid var(--admin-sidebar-border);
}

.admin-sidebar__brand {
  display: flex;
  gap: 10px;
  align-items: center;
  padding: 2px 8px 18px;
}

.admin-sidebar__logo {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
}

.admin-sidebar__brand-text {
  strong {
    display: block;
    font-size: 14px;
    font-weight: 600;
    line-height: 1.3;
    color: var(--admin-sidebar-text-active);
  }

  span {
    font-size: 11px;
    color: var(--admin-sidebar-text-muted);
  }
}

.admin-sidebar__nav {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 20px;
  overflow-y: auto;
}

.admin-sidebar__section {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.admin-sidebar__section-label {
  padding: 0 10px 6px;
  font-size: 11px;
  font-weight: 600;
  color: var(--admin-sidebar-text-muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.admin-sidebar__link {
  display: flex;
  gap: 10px;
  align-items: center;
  padding: 8px 10px;
  font-size: 13px;
  font-weight: 500;
  color: var(--admin-sidebar-text);
  text-decoration: none;
  border-radius: var(--radius-md);
  transition:
    background var(--transition-fast),
    color var(--transition-fast);

  &:hover {
    color: var(--admin-sidebar-text-active);
    background: var(--admin-sidebar-hover);
  }

  &--active {
    font-weight: 600;
    color: var(--color-primary);
    background: var(--admin-sidebar-active);

    .admin-sidebar__link-icon {
      color: var(--color-primary);
      background: var(--color-primary-light);
    }
  }
}

.admin-sidebar__link-icon {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  font-size: 15px;
  color: var(--admin-sidebar-text-muted);
  border-radius: var(--radius-sm);
  transition:
    background var(--transition-fast),
    color var(--transition-fast);
}

.admin-sidebar__footer {
  padding-top: 16px;
  margin-top: 8px;
  border-top: 1px solid var(--admin-sidebar-border);
}

.admin-sidebar__back {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 9px 10px;
  font-size: 12px;
  font-weight: 500;
  color: var(--admin-sidebar-text-muted);
  text-decoration: none;
  border-radius: var(--radius-md);
  transition:
    background var(--transition-fast),
    color var(--transition-fast);

  &:hover {
    color: var(--color-primary);
    background: var(--admin-sidebar-hover);
  }
}
</style>
