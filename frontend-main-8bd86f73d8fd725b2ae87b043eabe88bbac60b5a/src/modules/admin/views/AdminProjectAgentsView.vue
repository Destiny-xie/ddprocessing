<template>
  <AdminListPage
    ref="listPageRef"
    :immediate="false"
    title="项目 Agent"
    description="为项目启用或停用平台 Agent"
    :query-key="projectAgentsQueryKey"
    :fetcher="fetchProjectAgents"
  >
    <template #filters="{ refresh }">
      <el-select
        v-model="selectedProjectId"
        placeholder="选择项目"
        filterable
        class="admin-project-agents__select"
        @change="refresh"
      >
        <el-option v-for="item in projects" :key="item.id" :label="item.name" :value="item.id" />
      </el-select>
      <el-button
        v-if="hasPermission('admin.project_agent.enable') && selectedProjectId"
        type="primary"
        @click="enableVisible = true"
      >
        启用 Agent
      </el-button>
    </template>

    <template #default="{ data, tableHeight }">
      <el-table :data="data" :height="tableHeight" stripe>
        <el-table-column prop="name" label="名称" min-width="160" />
        <el-table-column prop="description" label="描述" min-width="160" show-overflow-tooltip />
        <el-table-column prop="agent_id" label="Agent ID" min-width="220" show-overflow-tooltip />
        <el-table-column prop="sort_order" label="排序" width="80" />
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
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="hasPermission('admin.project_agent.disable') && row.status === 'active'"
              link
              type="danger"
              @click="handleDisable(row)"
            >
              停用
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </template>
  </AdminListPage>

  <AdminProjectAgentEnableDialog
    v-model="enableVisible"
    :project-id="selectedProjectId"
    @success="refreshList"
  />
</template>

<script setup lang="ts">
/** 为指定项目启用/停用 Agent，对接 §12.4 */
import { onMounted, ref, useTemplateRef, computed } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import AdminListPage from "../components/AdminListPage.vue";
import AdminProjectAgentEnableDialog from "./components/AdminProjectAgentEnableDialog.vue";
import { disableProjectAgentApi } from "../api/project-agent";
import { wrapAdminListResponse } from "../types";
import { fetchProjectDetailApi, fetchProjectListApi } from "@/api/project";
import { usePermission } from "@/composables/usePermission";
import { adminKeys } from "@/query/keys";
import type { Project, ProjectAgent } from "@/types/project";

const { hasPermission } = usePermission();

const listPageRef = useTemplateRef("listPageRef");
const submitting = ref(false);
const projects = ref<Project[]>([]);
const selectedProjectId = ref("");
const enableVisible = ref(false);

const projectAgentsQueryKey = computed(() => adminKeys.projectAgents(selectedProjectId.value));

async function fetchProjectAgents() {
  if (!selectedProjectId.value) {
    return wrapAdminListResponse<ProjectAgent>([]);
  }
  const detail = await fetchProjectDetailApi(selectedProjectId.value);
  return wrapAdminListResponse(detail.agents);
}

async function refreshList() {
  await listPageRef.value?.refresh();
}

async function loadProjects() {
  projects.value = await fetchProjectListApi();
  if (!selectedProjectId.value && projects.value.length) {
    selectedProjectId.value = projects.value[0].id;
    await refreshList();
  }
}

async function handleDisable(row: ProjectAgent) {
  await ElMessageBox.confirm(`确定停用「${row.name}」？`, "确认停用", { type: "warning" });
  submitting.value = true;
  try {
    await disableProjectAgentApi(row.id);
    ElMessage.success("Agent 已停用");
    await refreshList();
  } finally {
    submitting.value = false;
  }
}

onMounted(loadProjects);
</script>

<style scoped lang="scss">
.admin-project-agents__select {
  width: 280px;
}
</style>
