<template>
  <el-dialog
    v-model="visible"
    class="admin-dialog"
    title="启用 Agent"
    width="480px"
    destroy-on-close
  >
    <el-form
      v-loading="loadingAgents"
      class="admin-form"
      :model="form"
      label-position="top"
      hide-required-asterisk
    >
      <el-form-item label="Agent">
        <el-select
          v-model="form.agent_id"
          class="admin-page__w-full"
          filterable
          placeholder="选择平台 Agent"
        >
          <el-option
            v-for="item in agents"
            :key="item.id"
            :label="`${item.name} (${item.code})`"
            :value="item.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="显示名">
        <el-input v-model="form.name" placeholder="可选，默认使用平台 Agent 名称" clearable />
      </el-form-item>
      <el-form-item label="描述">
        <el-input v-model="form.description" type="textarea" :rows="2" placeholder="选填" />
      </el-form-item>
      <el-form-item label="排序">
        <el-input-number v-model="form.sort_order" :min="0" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">启用</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { reactive, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { fetchAdminAgentListApi } from "../../api/agent";
import { enableProjectAgentApi } from "../../api/project-agent";
import type { AdminAgent } from "../../types";

const props = defineProps<{
  projectId: string;
}>();

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{ success: [] }>();

const submitting = ref(false);
const loadingAgents = ref(false);
const agents = ref<AdminAgent[]>([]);
const form = reactive({
  project_id: "",
  agent_id: "",
  name: "",
  description: "",
  sort_order: 0,
});

watch(visible, async (open) => {
  if (!open) return;
  form.project_id = props.projectId;
  form.agent_id = "";
  form.name = "";
  form.description = "";
  form.sort_order = 0;
  loadingAgents.value = true;
  try {
    const result = await fetchAdminAgentListApi({ pageNumber: 1, pageSize: 100 });
    agents.value = result.infoLists;
  } finally {
    loadingAgents.value = false;
  }
});

watch(
  () => form.agent_id,
  (agentId) => {
    const agent = agents.value.find((item) => item.id === agentId);
    if (agent && !form.name) {
      form.name = agent.name;
    }
  }
);

async function handleSubmit() {
  if (!form.agent_id) {
    ElMessage.warning("请选择 Agent");
    return;
  }

  submitting.value = true;
  try {
    await enableProjectAgentApi({
      project_id: form.project_id,
      agent_id: form.agent_id,
      name: form.name || null,
      description: form.description || null,
      sort_order: form.sort_order,
    });
    ElMessage.success("Agent 已启用");
    visible.value = false;
    emit("success");
  } finally {
    submitting.value = false;
  }
}
</script>

<style scoped lang="scss">
@use "../../styles/shared";
</style>
