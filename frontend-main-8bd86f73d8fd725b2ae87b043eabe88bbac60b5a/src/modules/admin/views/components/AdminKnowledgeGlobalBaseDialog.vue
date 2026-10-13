<template>
  <el-dialog
    :model-value="modelValue"
    title="新建全局知识库"
    width="400px"
    align-center
    destroy-on-close
    @update:model-value="emit('update:modelValue', $event)"
  >
    <el-form ref="formRef" :model="form" :rules="rules" label-position="top" hide-required-asterisk>
      <el-form-item label="名称" prop="name">
        <el-input v-model="form.name" maxlength="64" placeholder="例如：行业规范库" />
      </el-form-item>
      <el-form-item prop="description">
        <template #label>
          <span>
            描述
            <span class="form-label-optional">选填</span>
          </span>
        </template>
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="3"
          resize="none"
          maxlength="200"
          show-word-limit
          placeholder="简要说明知识库用途"
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:modelValue', false)">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">创建</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { reactive, ref, watch } from "vue";
import type { FormInstance, FormRules } from "element-plus";
import { ElMessage } from "element-plus";
import { createKnowledgeAdminGlobalBaseApi } from "../../api/knowledge";
import type { KnowledgeBase } from "@/types/knowledge";

const props = defineProps<{
  modelValue: boolean;
}>();

const emit = defineEmits<{
  "update:modelValue": [value: boolean];
  success: [kb: KnowledgeBase];
}>();

const formRef = ref<FormInstance>();
const submitting = ref(false);
const form = reactive({ name: "", description: "" });

const rules: FormRules = {
  name: [{ required: true, message: "请输入名称", trigger: "blur" }],
};

watch(
  () => props.modelValue,
  (visible) => {
    if (visible) {
      form.name = "";
      form.description = "";
    }
  }
);

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false);
  if (!valid) return;

  submitting.value = true;
  try {
    const kb = await createKnowledgeAdminGlobalBaseApi({
      name: form.name.trim(),
      description: form.description.trim() || undefined,
    });
    ElMessage.success("全局知识库已创建");
    emit("success", kb);
    emit("update:modelValue", false);
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "创建失败");
  } finally {
    submitting.value = false;
  }
}
</script>
