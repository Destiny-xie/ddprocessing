<template>
  <div v-loading="loading" class="admin-page">
    <AdminPageToolbar title="系统信息" description="当前登录账号与权限范围" />

    <el-card shadow="never" class="admin-page__card-block">
      <template #header>服务状态</template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="Portal 模块">
          {{ portalHealthStatus ?? "检测中…" }}
        </el-descriptions-item>
        <el-descriptions-item label="Admin 模块">
          {{ adminHealthStatus ?? "检测中…" }}
        </el-descriptions-item>
        <el-descriptions-item label="API 前缀">
          {{ apiPrefix }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card shadow="never" class="admin-page__card-block">
      <template #header>账号信息</template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="账号">{{ userStore.userInfo?.username }}</el-descriptions-item>
        <el-descriptions-item label="显示名">{{ userStore.displayName }}</el-descriptions-item>
        <el-descriptions-item label="角色">
          {{ userStore.userInfo?.roles.join("、") || "-" }}
        </el-descriptions-item>
        <el-descriptions-item label="后台权限数">
          {{ adminPermissions.length }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card shadow="never" class="admin-page__card-block">
      <template #header>后台权限列表</template>
      <div class="admin-page__tags">
        <el-tag v-for="item in adminPermissions" :key="item" size="small">{{ item }}</el-tag>
        <span v-if="!adminPermissions.length" class="admin-page__empty">暂无 admin.* 权限</span>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
/** Portal / Admin 健康检查 + 当前账号 admin.* 权限列表 */
import { computed, onMounted, ref } from "vue";
import AdminPageToolbar from "../components/AdminPageToolbar.vue";
import { fetchAdminHealthApi } from "../api/health";
import { fetchPortalHealthApi } from "@/api/health";
import { useUserStore } from "@/stores/user";

const userStore = useUserStore();
const loading = ref(false);
const portalHealthStatus = ref<string | null>(null);
const adminHealthStatus = ref<string | null>(null);
const apiPrefix = import.meta.env.VITE_APP_BASE_API || "/api/v1";

const adminPermissions = computed(
  () => userStore.userInfo?.permissions.filter((item) => item.startsWith("admin.")) ?? []
);

async function loadHealth() {
  loading.value = true;
  const [portal, admin] = await Promise.allSettled([fetchPortalHealthApi(), fetchAdminHealthApi()]);
  portalHealthStatus.value = portal.status === "fulfilled" ? portal.value.status : "不可用";
  adminHealthStatus.value = admin.status === "fulfilled" ? (admin.value.status ?? "ok") : "不可用";
  loading.value = false;
}

onMounted(loadHealth);
</script>

<style scoped lang="scss">
@use "../styles/shared";
</style>
