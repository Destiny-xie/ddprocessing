<template>
  <header class="platform-header">
    <div class="platform-header__left" />

    <div class="platform-header__right">
      <el-dropdown trigger="click">
        <button class="platform-header__user" type="button">
          <el-avatar :size="30" class="platform-header__avatar">
            {{ avatarText }}
          </el-avatar>
          <span class="platform-header__username">{{ displayName }}</span>
          <el-icon class="platform-header__chevron"><ArrowDown /></el-icon>
        </button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item @click="handleLogout">退出登录</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>

      <router-link
        v-if="hasAdminAccess"
        to="/admin"
        class="platform-header__settings"
        aria-label="管理后台"
      >
        <el-icon><Setting /></el-icon>
      </router-link>
    </div>
  </header>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { useRouter } from "vue-router";
import { ArrowDown, Setting } from "@element-plus/icons-vue";
import { usePermission } from "@/composables/usePermission";
import { useProjectStore } from "@/stores/project";
import { useUserStore } from "@/stores/user";

const userStore = useUserStore();
const projectStore = useProjectStore();
const router = useRouter();
const { hasAdminAccess } = usePermission();

const displayName = computed(() => userStore.displayName || "用户");
const avatarText = computed(() => displayName.value.slice(0, 1));

async function handleLogout() {
  projectStore.reset();
  await userStore.logout();
  router.replace("/login");
}
</script>

<style scoped lang="scss">
.platform-header {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: space-between;
  height: var(--header-height);
  padding: 0 24px;
  background: var(--header-bg);
  border-bottom: 1px solid var(--header-border);
}

.platform-header__left {
  display: flex;
  gap: 8px;
  align-items: center;
  min-width: 0;
}

.platform-header__right {
  display: flex;
  gap: 8px;
  align-items: center;
}

.platform-header__user {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 4px 8px 4px 4px;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-full);
  transition: background var(--transition-fast);

  &:hover {
    background: var(--bg-subtle);
  }
}

.platform-header__avatar {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-inverse);
  background: var(--color-primary);
}

.platform-header__username {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
}

.platform-header__chevron {
  font-size: 12px;
  color: var(--text-tertiary);
}

.platform-header__settings {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  font-size: 16px;
  color: var(--text-tertiary);
  text-decoration: none;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  transition:
    color var(--transition-fast),
    background var(--transition-fast);

  &:hover {
    color: var(--text-secondary);
    background: var(--bg-subtle);
  }
}
</style>
