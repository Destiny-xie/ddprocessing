<template>
  <el-dialog
    v-model="visible"
    class="admin-dialog"
    title="绑定 DeerFlow Agent"
    width="520px"
    destroy-on-close
  >
    <el-form class="admin-form" :model="form" label-position="top" hide-required-asterisk>
      <el-form-item label="平台 Agent">
        <el-input :model-value="form.agent_name" disabled />
      </el-form-item>
      <el-form-item label="DeerFlow Agent">
        <el-select
          v-model="selectedKey"
          class="admin-page__w-full"
          filterable
          placeholder="选择 DeerFlow Agent"
        >
          <el-option
            v-for="item in deerflowAgents"
            :key="optionKey(item)"
            :label="optionLabel(item)"
            :value="optionKey(item)"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="角色">
        <el-select v-model="form.link_role" class="admin-page__w-full">
          <el-option label="primary" value="primary" />
          <el-option label="secondary" value="secondary" />
        </el-select>
      </el-form-item>
      <el-form-item label="默认">
        <el-switch v-model="form.is_default" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">绑定</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { reactive, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { fetchDeerFlowAgentListApi, linkDeerFlowAgentApi } from "../../api/agent";
import type { AdminAgent, DeerFlowAgentOption } from "../../types";

const props = defineProps<{
  agent: AdminAgent | null;
}>();

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{ success: [] }>();

const submitting = ref(false);
const deerflowAgents = ref<DeerFlowAgentOption[]>([]);
const selectedKey = ref("");

const form = reactive({
  agent_id: "",
  agent_name: "",
  link_role: "primary",
  is_default: true,
  sort_order: 0,
  status: "active",
});

function optionKey(item: DeerFlowAgentOption) {
  return `${item.kind}::${item.name ?? ""}`;
}

function optionLabel(item: DeerFlowAgentOption) {
  const name = item.display_name || item.name || "未命名";
  return `${name} (${item.kind})`;
}

watch(visible, async (open) => {
  if (!open || !props.agent) return;

  form.agent_id = props.agent.id;
  form.agent_name = props.agent.name;
  form.link_role = "primary";
  form.is_default = true;
  form.sort_order = 0;
  form.status = "active";
  selectedKey.value = "";
  const result = await fetchDeerFlowAgentListApi({ pageNumber: 1, pageSize: 100 });
  deerflowAgents.value = result.infoLists;
});

async function handleSubmit() {
  const selected = deerflowAgents.value.find((item) => optionKey(item) === selectedKey.value);
  if (!selected) {
    ElMessage.warning("请选择 Agent");
    return;
  }

  submitting.value = true;
  try {
    await linkDeerFlowAgentApi({
      agent_id: form.agent_id,
      deerflow_agent_kind: selected.kind,
      deerflow_agent_name: selected.name,
      link_role: form.link_role,
      is_default: form.is_default,
      sort_order: form.sort_order,
      status: form.status,
    });
    ElMessage.success("绑定成功");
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
