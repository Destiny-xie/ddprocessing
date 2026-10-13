<template>
  <div class="admin-page">
    <section class="admin-page__hero">
      <span class="admin-page__hero-badge">运维控制台</span>
      <h2>欢迎回来，{{ displayName }}</h2>
      <p>后台与业务平台共用账号体系，但入口和权限独立控制。选择下方模块开始管理。</p>
    </section>

    <div v-if="cards.length" class="admin-page__grid">
      <router-link v-for="card in cards" :key="card.path" :to="card.path" class="admin-page__card">
        <span class="admin-page__card-icon">
          <el-icon><component :is="card.icon" /></el-icon>
        </span>
        <div>
          <h3>{{ card.title }}</h3>
          <p>{{ card.desc }}</p>
        </div>
      </router-link>
    </div>

    <section v-else class="admin-page__empty-panel">
      <el-icon class="admin-page__empty-icon"><Lock /></el-icon>
      <p>当前账号暂无可用管理模块，请联系超级管理员分配权限。</p>
    </section>
  </div>
</template>

<script setup lang="ts">
/** 运维概览：按当前用户权限展示可进入的子模块卡片 */
import { computed } from "vue";
import { Collection, Cpu, Document, Link, Lock, User, UserFilled } from "@element-plus/icons-vue";
import { usePermission } from "@/composables/usePermission";
import { useUserStore } from "@/stores/user";

const { hasPermission, isSuperAdmin } = usePermission();
const userStore = useUserStore();

const displayName = computed(() => userStore.displayName || "管理员");

const allCards = [
  {
    path: "/admin/users",
    title: "用户管理",
    desc: "创建账号、禁用用户、分配角色",
    icon: User,
    permission: "admin.user.read" as string | null,
    superAdminOnly: false,
  },
  {
    path: "/admin/roles",
    title: "角色权限",
    desc: "查看角色并授予权限",
    icon: UserFilled,
    permission: "admin.role.read" as string | null,
    superAdminOnly: false,
  },
  {
    path: "/admin/agents",
    title: "Agent 管理",
    desc: "平台 Agent 与 DeerFlow 绑定",
    icon: Cpu,
    permission: "admin.agent.read" as string | null,
    superAdminOnly: false,
  },
  {
    path: "/admin/project-agents",
    title: "项目 Agent",
    desc: "为项目启用或停用 Agent",
    icon: Link,
    permission: "admin.project_agent.enable" as string | null,
    superAdminOnly: false,
  },
  {
    path: "/admin/knowledge",
    title: "知识库治理",
    desc: "全局指标、扫描与全局资料发布",
    icon: Collection,
    permission: null as string | null,
    superAdminOnly: true,
  },
  {
    path: "/admin/audit-logs",
    title: "审计日志",
    desc: "查看后台操作记录",
    icon: Document,
    permission: "admin.audit.read" as string | null,
    superAdminOnly: false,
  },
];

const cards = computed(() =>
  allCards.filter((card) => {
    if (card.superAdminOnly && !isSuperAdmin.value) return false;
    return !card.permission || hasPermission(card.permission);
  })
);
</script>

<style scoped lang="scss">
@use "../styles/shared";

.admin-page__empty-panel {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: center;
  justify-content: center;
  padding: 48px 24px;
  text-align: center;
  background: var(--admin-panel-bg);
  border: 1px dashed var(--admin-panel-border);
  border-radius: var(--admin-panel-radius);

  p {
    max-width: 360px;
    margin: 0;
    font-size: 13px;
    line-height: 1.6;
    color: var(--text-secondary);
  }
}

.admin-page__empty-icon {
  font-size: 28px;
  color: var(--color-primary);
  opacity: 0.55;
}
</style>
