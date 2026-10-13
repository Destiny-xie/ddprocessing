<template>
  <div class="admin-forbidden">
    <div class="admin-forbidden__card">
      <div class="admin-forbidden__icon">
        <el-icon><WarningFilled /></el-icon>
      </div>
      <h2>无访问权限</h2>
      <p>当前账号没有该后台模块的权限，请联系管理员分配相应权限。</p>
      <div class="admin-forbidden__actions">
        <el-button type="primary" @click="router.push('/admin/dashboard')">返回概览</el-button>
        <el-button @click="router.push('/')">返回业务平台</el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { WarningFilled } from "@element-plus/icons-vue";
import { useRouter } from "vue-router";

const router = useRouter();
</script>

<style scoped lang="scss">
@use "../styles/theme";

.admin-forbidden {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 420px;
}

.admin-forbidden__card {
  max-width: 420px;
  padding: 40px 36px;
  text-align: center;
  background: var(--admin-panel-bg);
  border: 1px solid var(--admin-panel-border);
  border-radius: var(--admin-panel-radius);
  box-shadow: var(--admin-panel-shadow);

  h2 {
    margin: 0 0 10px;
    font-size: 20px;
    font-weight: 700;
    color: var(--text-primary);
  }

  p {
    margin: 0 0 24px;
    font-size: 13px;
    line-height: 1.6;
    color: var(--text-secondary);
  }
}

.admin-forbidden__icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 56px;
  height: 56px;
  margin: 0 auto 20px;
  font-size: 26px;
  color: var(--color-warning);
  background: var(--color-warning-bg);
  border-radius: 14px;
}

.admin-forbidden__actions {
  display: flex;
  gap: 10px;
  justify-content: center;
}
</style>
