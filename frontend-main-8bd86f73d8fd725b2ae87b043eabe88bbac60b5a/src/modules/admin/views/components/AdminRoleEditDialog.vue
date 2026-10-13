<template>
  <el-dialog v-model="visible" class="admin-dialog" title="编辑角色" width="420px" destroy-on-close>
    <el-form class="admin-form" :model="form" label-position="top" hide-required-asterisk>
      <el-form-item label="编码">
        <el-input :model-value="form.code" disabled />
      </el-form-item>
      <el-form-item label="名称">
        <el-input v-model="form.name" placeholder="角色名称" clearable />
      </el-form-item>
      <el-form-item label="描述">
        <el-input v-model="form.description" type="textarea" :rows="2" placeholder="选填" />
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="form.status" class="admin-page__w-full">
          <el-option label="active" value="active" />
          <el-option label="disabled" value="disabled" />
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
import { updateAdminRoleApi } from "../../api/role";
import type { AdminRole } from "../../types";

const props = defineProps<{
  role: AdminRole | null;
}>();

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{ success: [] }>();

const submitting = ref(false);
const form = reactive({
  id: "",
  code: "",
  name: "",
  description: "",
  status: "active",
});

watch(visible, (open) => {
  if (!open || !props.role) return;
  form.id = props.role.id;
  form.code = props.role.code;
  form.name = props.role.name;
  form.description = props.role.description ?? "";
  form.status = props.role.status;
});

async function handleSubmit() {
  submitting.value = true;
  try {
    await updateAdminRoleApi({
      id: form.id,
      name: form.name,
      description: form.description || null,
      status: form.status,
    });
    ElMessage.success("角色已更新");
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
