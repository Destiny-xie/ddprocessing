<template>
  <el-dialog
    v-model="visible"
    class="admin-dialog"
    title="新建 Agent"
    width="480px"
    destroy-on-close
  >
    <el-form
      ref="formRef"
      class="admin-form"
      :model="form"
      :rules="rules"
      label-position="top"
      hide-required-asterisk
    >
      <el-form-item label="名称" prop="name">
        <el-input v-model="form.name" placeholder="Agent 名称" clearable />
      </el-form-item>
      <el-form-item label="编码" prop="code">
        <el-input v-model="form.code" placeholder="唯一编码" clearable />
      </el-form-item>
      <el-form-item label="描述">
        <el-input v-model="form.description" type="textarea" :rows="2" placeholder="选填" />
      </el-form-item>
      <el-form-item label="运行时">
        <el-input v-model="form.runtime_provider" placeholder="如 deerflow" clearable />
      </el-form-item>
      <el-form-item label="排序">
        <el-input-number v-model="form.sort_order" :min="0" />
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
import { createAdminAgentApi } from "../../api/agent";

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{ success: [] }>();

const formRef = useTemplateRef<FormInstance>("formRef");
const submitting = ref(false);

const form = reactive({
  name: "",
  code: "",
  description: "",
  runtime_provider: "deerflow",
  status: "active",
  sort_order: 0,
});

const rules: FormRules = {
  name: [{ required: true, message: "请输入名称", trigger: "blur" }],
  code: [{ required: true, message: "请输入编码", trigger: "blur" }],
};

watch(visible, (open) => {
  if (!open) return;
  Object.assign(form, {
    name: "",
    code: "",
    description: "",
    runtime_provider: "deerflow",
    status: "active",
    sort_order: 0,
  });
});

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false);
  if (!valid) return;

  submitting.value = true;
  try {
    await createAdminAgentApi({
      name: form.name,
      code: form.code,
      description: form.description || null,
      runtime_provider: form.runtime_provider,
      status: form.status,
      sort_order: form.sort_order,
    });
    ElMessage.success("Agent 已创建");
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
