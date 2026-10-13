<template>
  <el-dialog v-model="visible" class="admin-dialog" title="编辑用户" width="480px" destroy-on-close>
    <el-form class="admin-form" :model="form" label-position="top" hide-required-asterisk>
      <el-form-item label="账号">
        <el-input :model-value="form.username" disabled />
      </el-form-item>
      <el-form-item label="显示名">
        <el-input v-model="form.display_name" placeholder="显示名" clearable />
      </el-form-item>
      <el-form-item label="邮箱">
        <el-input v-model="form.email" placeholder="选填" clearable />
      </el-form-item>
      <el-form-item label="手机">
        <el-input v-model="form.phone" placeholder="选填" clearable />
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
import { updateAdminUserApi } from "../../api/user";
import type { AdminUser } from "../../types";

const props = defineProps<{
  user: AdminUser | null;
}>();

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{ success: [] }>();

const submitting = ref(false);
const form = reactive({
  id: "",
  username: "",
  display_name: "",
  email: "",
  phone: "",
  status: "active",
});

watch(visible, (open) => {
  if (!open || !props.user) return;
  Object.assign(form, {
    id: props.user.id,
    username: props.user.username,
    display_name: props.user.display_name,
    email: props.user.email ?? "",
    phone: props.user.phone ?? "",
    status: props.user.status,
  });
});

async function handleSubmit() {
  submitting.value = true;
  try {
    await updateAdminUserApi({
      id: form.id,
      display_name: form.display_name,
      email: form.email || null,
      phone: form.phone || null,
      status: form.status,
    });
    ElMessage.success("用户已更新");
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
