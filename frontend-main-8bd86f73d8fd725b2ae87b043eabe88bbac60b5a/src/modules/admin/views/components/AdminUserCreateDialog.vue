<template>
  <el-dialog v-model="visible" class="admin-dialog" title="新建用户" width="480px" destroy-on-close>
    <el-form
      ref="formRef"
      class="admin-form"
      :model="form"
      :rules="rules"
      label-position="top"
      hide-required-asterisk
    >
      <el-form-item label="账号" prop="username">
        <el-input v-model="form.username" placeholder="账号" clearable />
      </el-form-item>
      <el-form-item label="密码" prop="password">
        <el-input v-model="form.password" type="password" show-password placeholder="密码" />
      </el-form-item>
      <el-form-item label="显示名" prop="display_name">
        <el-input v-model="form.display_name" placeholder="显示名" clearable />
      </el-form-item>
      <el-form-item label="邮箱">
        <el-input v-model="form.email" placeholder="选填" clearable />
      </el-form-item>
      <el-form-item label="手机">
        <el-input v-model="form.phone" placeholder="选填" clearable />
      </el-form-item>
      <el-form-item label="角色">
        <el-select
          v-model="form.role_codes"
          multiple
          class="admin-page__w-full"
          placeholder="选择角色"
        >
          <el-option v-for="role in roles" :key="role.code" :label="role.name" :value="role.code" />
        </el-select>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">创建</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { reactive, ref, useTemplateRef, watch } from "vue";
import { ElMessage, type FormInstance, type FormRules } from "element-plus";
import { createAdminUserApi } from "../../api/user";
import type { AdminRole } from "../../types";

defineProps<{
  roles: AdminRole[];
}>();

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{ success: [] }>();

const formRef = useTemplateRef<FormInstance>("formRef");
const submitting = ref(false);

const form = reactive({
  username: "",
  password: "",
  display_name: "",
  email: "",
  phone: "",
  status: "active",
  role_codes: [] as string[],
});

const rules: FormRules = {
  username: [{ required: true, message: "请输入账号", trigger: "blur" }],
  password: [{ required: true, message: "请输入密码", trigger: "blur" }],
  display_name: [{ required: true, message: "请输入显示名", trigger: "blur" }],
};

watch(visible, (open) => {
  if (!open) return;
  Object.assign(form, {
    username: "",
    password: "",
    display_name: "",
    email: "",
    phone: "",
    status: "active",
    role_codes: [],
  });
});

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false);
  if (!valid) return;

  submitting.value = true;
  try {
    await createAdminUserApi({
      username: form.username,
      password: form.password,
      display_name: form.display_name,
      email: form.email || null,
      phone: form.phone || null,
      status: form.status,
      role_codes: form.role_codes,
    });
    ElMessage.success("用户已创建");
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
