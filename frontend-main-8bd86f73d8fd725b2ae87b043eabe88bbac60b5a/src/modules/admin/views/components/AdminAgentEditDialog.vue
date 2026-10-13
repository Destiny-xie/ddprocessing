<template>
  <el-dialog
    v-model="visible"
    class="admin-dialog"
    title="编辑 Agent"
    width="480px"
    destroy-on-close
  >
    <el-form class="admin-form" :model="form" label-position="top" hide-required-asterisk>
      <el-form-item label="名称">
        <el-input v-model="form.name" placeholder="Agent 名称" clearable />
      </el-form-item>
      <el-form-item label="描述">
        <el-input v-model="form.description" type="textarea" :rows="2" placeholder="选填" />
      </el-form-item>
      <el-form-item label="排序">
        <el-input-number v-model="form.sort_order" :min="0" />
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="form.status" class="admin-page__w-full">
          <el-option label="active" value="active" />
          <el-option label="archived" value="archived" />
        </el-select>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { reactive, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { updateAdminAgentApi } from "../../api/agent";
import type { AdminAgent } from "../../types";

const props = defineProps<{
  agent: AdminAgent | null;
}>();

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{ success: [] }>();

const submitting = ref(false);
const form = reactive({
  id: "",
  name: "",
  description: "",
  status: "active",
  sort_order: 0,
});

watch(visible, (open) => {
  if (!open || !props.agent) return;
  form.id = props.agent.id;
  form.name = props.agent.name;
  form.description = props.agent.description ?? "";
  form.status = props.agent.status;
  form.sort_order = props.agent.sort_order;
});

async function handleSubmit() {
  submitting.value = true;
  try {
    await updateAdminAgentApi({
      id: form.id,
      name: form.name,
      description: form.description || null,
      status: form.status,
      sort_order: form.sort_order,
    });
    ElMessage.success("Agent 已更新");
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
