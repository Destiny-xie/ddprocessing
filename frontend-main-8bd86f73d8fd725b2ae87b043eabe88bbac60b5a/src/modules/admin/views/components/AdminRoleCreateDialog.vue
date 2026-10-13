<template>
  <el-dialog v-model="visible" class="admin-dialog" title="新建角色" width="420px" destroy-on-close>
    <el-form class="admin-form" :model="form" label-position="top" hide-required-asterisk>
      <el-form-item label="编码">
        <el-input v-model="form.code" placeholder="如 admin_operator" clearable />
      </el-form-item>
      <el-form-item label="名称">
        <el-input v-model="form.name" placeholder="角色名称" clearable />
      </el-form-item>
      <el-form-item label="平台">
        <el-select v-model="form.platform" class="admin-page__w-full">
          <el-option label="admin" value="admin" />
          <el-option label="portal" value="portal" />
        </el-select>
      </el-form-item>
      <el-form-item label="范围">
        <el-select v-model="form.role_scope" class="admin-page__w-full">
          <el-option label="system" value="system" />
          <el-option label="project" value="project" />
        </el-select>
      </el-form-item>
      <el-form-item label="描述">
        <el-input v-model="form.description" type="textarea" :rows="2" placeholder="选填" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">创建</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { reactive, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { createAdminRoleApi } from "../../api/role";

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{ success: [] }>();

const submitting = ref(false);
const form = reactive({
  code: "",
  name: "",
  platform: "admin",
  role_scope: "system",
  description: "",
  status: "active",
  sort_order: 0,
});

watch(visible, (open) => {
  if (!open) return;
  form.code = "";
  form.name = "";
  form.platform = "admin";
  form.role_scope = "system";
  form.description = "";
  form.status = "active";
  form.sort_order = 0;
});

async function handleSubmit() {
  if (!form.code || !form.name || !form.platform) {
    ElMessage.warning("请填写编码、名称和平台");
    return;
  }

  submitting.value = true;
  try {
    await createAdminRoleApi({
      code: form.code,
      name: form.name,
      platform: form.platform,
      role_scope: form.role_scope,
      description: form.description || null,
      status: form.status,
      sort_order: form.sort_order,
    });
    ElMessage.success("角色已创建");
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
