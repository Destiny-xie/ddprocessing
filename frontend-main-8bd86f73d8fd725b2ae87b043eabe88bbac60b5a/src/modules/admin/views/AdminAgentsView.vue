<template>
  <AdminListPage
    ref="listPageRef"
    paginated
    title="Agent 管理"
    description="平台 Agent 创建与 DeerFlow 绑定"
    :query-key="adminKeys.agents()"
    :fetcher="fetchAgents"
  >
    <template #actions>
      <el-button
        v-if="hasPermission('admin.agent.create')"
        type="primary"
        @click="createVisible = true"
      >
        新建 Agent
      </el-button>
      <el-button
        v-if="hasPermission('admin.agent.sync_deerflow')"
        :loading="submitting"
        @click="handleSync"
      >
        同步 DeerFlow
      </el-button>
      <el-button v-if="hasPermission('admin.agent.reload_config')" @click="handleReloadConfig">
        重载配置
      </el-button>
    </template>

    <template v-if="agentStatus" #filters>
      <div class="admin-agents__status">
        <span>Agent {{ agentStatus.active_agents }}/{{ agentStatus.total_agents }} 启用</span>
        <span>链接 {{ agentStatus.active_links }}</span>
        <span v-if="agentStatus.active_agents_missing_primary" class="is-warn">
          缺主链接 {{ agentStatus.active_agents_missing_primary }}
        </span>
        <span v-if="agentStatus.invalid_active_links" class="is-warn">
          无效链接 {{ agentStatus.invalid_active_links }}
        </span>
      </div>
    </template>

    <template #default="{ data, tableHeight }">
      <el-table :data="data" :height="tableHeight" stripe>
        <el-table-column prop="name" label="名称" min-width="140" />
        <el-table-column prop="code" label="编码" min-width="140" />
        <el-table-column prop="runtime_provider" label="运行时" width="110" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag
              :type="row.status === 'active' ? 'success' : 'info'"
              size="small"
              effect="light"
            >
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="sort_order" label="排序" width="70" />
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="hasPermission('admin.agent.read')"
              link
              type="primary"
              @click="openDetailDialog(row)"
            >
              详情
            </el-button>
            <el-button
              v-if="hasPermission('admin.agent.update')"
              link
              type="primary"
              @click="openEditDialog(row)"
            >
              编辑
            </el-button>
            <el-button
              v-if="hasPermission('admin.agent.link_deerflow')"
              link
              type="primary"
              @click="openLinkDialog(row)"
            >
              绑定
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </template>
  </AdminListPage>

  <AdminAgentCreateDialog v-model="createVisible" @success="refreshList" />
  <AdminAgentEditDialog v-model="editVisible" :agent="currentAgent" @success="refreshList" />
  <AdminAgentDetailDialog v-model="detailVisible" :agent="currentAgent" />
  <AdminAgentLinkDialog v-model="linkVisible" :agent="currentAgent" @success="refreshList" />
</template>

<script setup lang="ts">
/** 平台 Agent 与 DeerFlow 绑定/同步，对接 §12.3 */
import { onMounted, ref, useTemplateRef } from "vue";
import { ElMessage } from "element-plus";
import AdminListPage from "../components/AdminListPage.vue";
import AdminAgentCreateDialog from "./components/AdminAgentCreateDialog.vue";
import AdminAgentDetailDialog from "./components/AdminAgentDetailDialog.vue";
import AdminAgentEditDialog from "./components/AdminAgentEditDialog.vue";
import AdminAgentLinkDialog from "./components/AdminAgentLinkDialog.vue";
import {
  fetchAdminAgentListApi,
  fetchAdminAgentStatusApi,
  reloadDeerFlowConfigApi,
  syncDeerFlowAgentsApi,
} from "../api/agent";
import { usePermission } from "@/composables/usePermission";
import { adminKeys } from "@/query/keys";
import type { AdminAgent, AdminAgentStatus, AdminListFetchParams } from "../types";

const { hasPermission } = usePermission();

const listPageRef = useTemplateRef("listPageRef");
const submitting = ref(false);
const currentAgent = ref<AdminAgent | null>(null);
const agentStatus = ref<AdminAgentStatus | null>(null);

const createVisible = ref(false);
const editVisible = ref(false);
const detailVisible = ref(false);
const linkVisible = ref(false);

async function loadStatus() {
  if (!hasPermission("admin.agent.read")) return;
  agentStatus.value = await fetchAdminAgentStatusApi();
}

function fetchAgents({ pageNumber, pageSize }: AdminListFetchParams) {
  return fetchAdminAgentListApi({ pageNumber, pageSize });
}

async function refreshList() {
  await Promise.all([listPageRef.value?.refresh(), loadStatus()]);
}

onMounted(loadStatus);

function openDetailDialog(row: AdminAgent) {
  currentAgent.value = row;
  detailVisible.value = true;
}

function openEditDialog(row: AdminAgent) {
  currentAgent.value = row;
  editVisible.value = true;
}

function openLinkDialog(row: AdminAgent) {
  currentAgent.value = row;
  linkVisible.value = true;
}

async function handleSync() {
  submitting.value = true;
  try {
    const result = await syncDeerFlowAgentsApi();
    ElMessage.success(
      `同步完成：新建 ${result.created}，更新 ${result.updated}，关联 ${result.linked}`
    );
    await refreshList();
  } finally {
    submitting.value = false;
  }
}

async function handleReloadConfig() {
  submitting.value = true;
  try {
    const result = await reloadDeerFlowConfigApi();
    ElMessage.success(result.status === "ok" ? "配置已重载" : `配置重载：${result.status}`);
    await loadStatus();
  } finally {
    submitting.value = false;
  }
}
</script>

<style scoped lang="scss">
.admin-agents__status {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 20px;
  font-size: 13px;
  color: var(--text-secondary);

  .is-warn {
    font-weight: 600;
    color: var(--el-color-warning);
  }
}
</style>
