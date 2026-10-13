<template>
  <header class="admin-header">
    <div class="admin-header__left">
      <h1 class="admin-header__title">{{ title }}</h1>
    </div>
    <div class="admin-header__right">
      <el-dropdown trigger="click">
        <button class="admin-header__user" type="button">
          <span class="admin-header__avatar">{{ avatarLetter }}</span>
          <div class="admin-header__user-info">
            <span class="admin-header__user-name">{{ displayName }}</span>
            <span class="admin-header__user-role">管理员</span>
          </div>
          <el-icon class="admin-header__chevron"><ArrowDown /></el-icon>
        </button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item @click="handleLogout">退出登录</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
  </header>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ArrowDown } from "@element-plus/icons-vue";
import { useUserStore } from "@/stores/user";

const route = useRoute();
const router = useRouter();
const userStore = useUserStore();

const title = computed(() => (route.meta.title as string) || "管理后台");
const displayName = computed(() => userStore.displayName || "管理员");
const avatarLetter = computed(() => displayName.value.charAt(0).toUpperCase());

async function handleLogout() {
  await userStore.logout();
  router.replace("/admin/login");
}
</script>

<style scoped lang="scss">
.admin-header {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: space-between;
  height: var(--admin-header-height);
  padding: 0 20px;
  background: var(--admin-header-bg);
  border-bottom: 1px solid var(--admin-header-border);
  backdrop-filter: blur(12px);
}

.admin-header__title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: -0.01em;
}

.admin-header__right {
  display: flex;
  gap: 12px;
  align-items: center;
}

.admin-header__user {
  display: flex;
  gap: 10px;
  align-items: center;
  padding: 4px 12px 4px 4px;
  cursor: pointer;
  background: var(--bg-muted);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-full);
  transition: background var(--transition-fast);

  &:hover {
    background: var(--bg-subtle);
  }
}

.admin-header__avatar {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  font-size: 12px;
  font-weight: 700;
  color: var(--text-inverse);
  background: var(--color-primary);
  border-radius: 50%;
}

.admin-header__user-info {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.admin-header__user-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.admin-header__user-role {
  font-size: 11px;
  color: var(--text-tertiary);
}

.admin-header__chevron {
  font-size: 12px;
  color: var(--text-tertiary);
}
</style>
