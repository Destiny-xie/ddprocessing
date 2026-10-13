<template>
  <el-dialog
    :model-value="modelValue"
    :title="isEdit ? '编辑知识库' : '新建知识库'"
    width="400px"
    align-center
    destroy-on-close
    @update:model-value="emit('update:modelValue', $event)"
  >
    <el-form ref="formRef" :model="form" :rules="rules" label-position="top" hide-required-asterisk>
      <el-form-item label="名称" prop="name">
        <el-input v-model="form.name" maxlength="64" placeholder="例如：项目资料库" />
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
      <el-button type="primary" :loading="submitting" @click="handleSubmit">
        {{ isEdit ? "保存" : "创建" }}
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import type { FormInstance, FormRules } from "element-plus";
import { ElMessage } from "element-plus";
import { createKnowledgeBaseApi, updateKnowledgeBaseApi } from "@/api/knowledge";
import type { KnowledgeBase } from "@/types/knowledge";

const props = defineProps<{
  modelValue: boolean;
  /** 传入则进入编辑模式 */
  editing?: KnowledgeBase | null;
}>();

const emit = defineEmits<{
  "update:modelValue": [value: boolean];
  success: [kb: KnowledgeBase];
}>();

const formRef = ref<FormInstance>();
const submitting = ref(false);
const form = reactive({
  name: "",
  description: "",
});

const isEdit = computed(() => Boolean(props.editing?.id));

const rules: FormRules = {
  name: [{ required: true, message: "请输入知识库名称", trigger: "blur" }],
};

watch(
  () => props.modelValue,
  (visible) => {
    if (!visible) return;
    form.name = props.editing?.name ?? "";
    form.description = props.editing?.description ?? "";
  }
);

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false);
  if (!valid) return;

  submitting.value = true;
  try {
    const name = form.name.trim();
    const description = form.description.trim();
    const kb = isEdit.value
      ? await updateKnowledgeBaseApi({
          knowledge_base_id: props.editing!.id,
          name,
          description,
        })
      : await createKnowledgeBaseApi({
          name,
          description: description || undefined,
          scope: "personal",
        });
    ElMessage.success(isEdit.value ? "知识库已更新" : "知识库已创建");
    emit("success", kb);
    emit("update:modelValue", false);
  } catch (error) {
    ElMessage.error(
      error instanceof Error ? error.message : isEdit.value ? "保存失败" : "创建失败"
    );
  } finally {
    submitting.value = false;
  }
}
</script>
