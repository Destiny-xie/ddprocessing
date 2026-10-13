<template>
  <div class="portal-module-shell">
    <header class="portal-module-shell__header">
      <div class="portal-module-shell__brand">
        <img :src="`${baseUrl}logo.png`" alt="" class="portal-module-shell__logo" />
        <div class="portal-module-shell__brand-text">
          <span class="portal-module-shell__title">{{ title }}</span>
          <span class="portal-module-shell__subtitle">{{ subtitle }}</span>
        </div>
      </div>

      <nav class="portal-module-shell__nav">
        <router-link
          v-for="item in navItems"
          :key="item.name"
          :to="{ name: item.name }"
          class="portal-module-shell__nav-item"
          active-class=""
          exact-active-class="portal-module-shell__nav-item--active"
        >
          {{ item.label }}
        </router-link>
      </nav>

      <div class="portal-module-shell__right">
        <el-button text @click="goWorkbench">
          <el-icon class="portal-module-shell__back-icon"><ArrowLeft /></el-icon>
          返回工作台
        </el-button>
        <el-dropdown trigger="click">
          <button class="portal-module-shell__user" type="button">
            <el-avatar :size="28" class="portal-module-shell__avatar">{{ avatarText }}</el-avatar>
            <span class="portal-module-shell__username">{{ displayName }}</span>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click="handleLogout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </header>

    <main class="portal-module-shell__main">
      <slot />
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { useRouter } from "vue-router";
import { ArrowLeft } from "@element-plus/icons-vue";
import { useProjectStore } from "@/stores/project";
import { useUserStore } from "@/stores/user";

export interface PortalModuleNavItem {
  name: string;
  label: string;
}

defineProps<{
  title: string;
  subtitle: string;
  navItems: readonly PortalModuleNavItem[];
}>();

const baseUrl = import.meta.env.BASE_URL;
const router = useRouter();
const userStore = useUserStore();
const projectStore = useProjectStore();

const displayName = computed(() => userStore.displayName || "用户");
const avatarText = computed(() => displayName.value.slice(0, 1));

function goWorkbench() {
  router.push({ name: "ConversationHome" });
}

async function handleLogout() {
  projectStore.reset();
  await userStore.logout();
  router.push({ name: "Login" });
}
</script>

<style scoped lang="scss">
.portal-module-shell {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100vh;
  overflow: hidden;
  background: var(--bg-page);
}

.portal-module-shell__header {
  display: flex;
  flex-shrink: 0;
  gap: 24px;
  align-items: center;
  height: var(--header-height);
  padding: 0 20px;
  background: var(--surface-bg);
  border-bottom: 1px solid var(--border-default);
}

.portal-module-shell__brand {
  display: flex;
  flex-shrink: 0;
  gap: 10px;
  align-items: center;
}

.portal-module-shell__logo {
  width: 28px;
  height: 28px;
  object-fit: contain;
}

.portal-module-shell__brand-text {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.portal-module-shell__title {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.2;
  color: var(--text-primary);
}

.portal-module-shell__subtitle {
  font-size: 11px;
  line-height: 1.2;
  color: var(--text-tertiary);
}

.portal-module-shell__nav {
  display: flex;
  flex: 1;
  gap: 4px;
  justify-content: center;
  min-width: 0;
}

.portal-module-shell__nav-item {
  padding: 6px 14px;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
  text-decoration: none;
  border-radius: var(--radius-md);
  transition:
    color var(--transition-fast),
    background var(--transition-fast);

  &:hover {
    color: var(--text-primary);
    background: var(--bg-subtle);
  }

  &--active {
    color: var(--color-primary);
    background: var(--color-primary-bg);
  }
}

.portal-module-shell__right {
  display: flex;
  flex-shrink: 0;
  gap: 8px;
  align-items: center;
}

.portal-module-shell__back-icon {
  margin-right: 4px;
}

.portal-module-shell__user {
  display: inline-flex;
  gap: 8px;
  align-items: center;
  padding: 4px 8px 4px 4px;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-md);

  &:hover {
    background: var(--bg-subtle);
  }
}

.portal-module-shell__avatar {
  font-size: 12px;
  color: var(--text-inverse);
  background: var(--color-primary);
}

.portal-module-shell__username {
  max-width: 96px;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 13px;
  color: var(--text-primary);
  white-space: nowrap;
}

.portal-module-shell__main {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}
</style>
