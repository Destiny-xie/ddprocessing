<template>
  <div class="admin-root admin-layout">
    <AdminSidebar />
    <div class="admin-layout__main">
      <AdminHeader />
      <main class="admin-layout__content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 管理后台布局：侧栏菜单按 permission 过滤，与 PlatformLayout 完全分离。
 */
import AdminHeader from "../components/AdminHeader.vue";
import AdminSidebar from "../components/AdminSidebar.vue";
</script>

<style scoped lang="scss">
@use "../styles/theme";

.admin-layout {
  display: flex;
  width: 100%;
  height: 100vh;
  overflow: hidden;
  background: var(--admin-content-bg);
}

.admin-layout__main {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}

.admin-layout__content {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  padding: 16px 20px 24px;
  overflow: hidden;
  background-color: var(--admin-content-bg);
  background-image: var(--admin-content-pattern);
  background-size: 24px 24px;

  :deep(.admin-page) {
    flex: 1;
    min-height: 0;
  }

  :deep(.admin-page:not(.admin-page--fill)) {
    overflow: auto;
  }

  :deep(.admin-page--fill) {
    overflow: hidden;
  }
}
</style>
