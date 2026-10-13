<template>
  <AdminListPage
    paginated
    title="审计日志"
    description="查看关键操作记录"
    :query-key="adminKeys.auditLogs()"
    :fetcher="fetchLogs"
  >
    <template #actions="{ refresh }">
      <el-button @click="refresh">刷新</el-button>
    </template>

    <template #filters="{ search }">
      <el-form class="admin-filter-form" label-position="top" @submit.prevent="search">
        <el-form-item label="动作">
          <el-input v-model="filters.action" placeholder="如 auth.login" clearable />
        </el-form-item>
        <el-form-item label="操作者 ID">
          <el-input v-model="filters.actor_id" clearable />
        </el-form-item>
        <el-form-item label="资源类型">
          <el-input v-model="filters.resource_type" clearable />
        </el-form-item>
        <el-form-item label="结果">
          <el-select v-model="filters.result" clearable placeholder="全部" style="width: 120px">
            <el-option label="成功" value="success" />
            <el-option label="失败" value="failure" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" native-type="submit">查询</el-button>
        </el-form-item>
      </el-form>
    </template>

    <template #default="{ data, tableHeight }">
      <el-table :data="data" :height="tableHeight">
        <el-table-column label="时间" min-width="170">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="action" label="动作" min-width="160" show-overflow-tooltip />
        <el-table-column prop="actor_username" label="操作者" min-width="120" />
        <el-table-column prop="result" label="结果" width="100">
          <template #default="{ row }">
            <el-tag
              :type="row.result === 'success' ? 'success' : 'danger'"
              size="small"
              effect="light"
            >
              {{ row.result }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="resource_type" label="资源类型" width="110" />
        <el-table-column prop="resource_id" label="资源 ID" min-width="200" show-overflow-tooltip />
      </el-table>
    </template>
  </AdminListPage>
</template>

<script setup lang="ts">
/** 审计日志分页查询，对接 §12.5 */
import { reactive } from "vue";
import dayjs from "dayjs";
import AdminListPage from "../components/AdminListPage.vue";
import { fetchAdminAuditLogListApi } from "../api/audit";
import { adminKeys } from "@/query/keys";
import type { AdminListFetchParams } from "../types";

const filters = reactive({
  action: "",
  actor_id: "",
  resource_type: "",
  result: "",
});

function formatTime(value: string) {
  return dayjs(value).format("YYYY-MM-DD HH:mm:ss");
}

async function fetchLogs({ pageNumber, pageSize }: AdminListFetchParams) {
  return fetchAdminAuditLogListApi({
    pageNumber,
    pageSize,
    ...filters,
  });
}
</script>

<style scoped lang="scss">
@use "../styles/shared";
</style>
