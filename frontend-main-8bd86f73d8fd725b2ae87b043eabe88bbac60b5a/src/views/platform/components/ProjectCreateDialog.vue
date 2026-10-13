<template>
  <el-dialog v-model="visible" title="创建项目" width="400px" align-center destroy-on-close>
    <el-form label-position="top" hide-required-asterisk>
      <el-form-item label="项目名称">
        <el-input
          v-model="name"
          :placeholder="`例如：东海${domainName}调查 2025`"
          clearable
          @keyup.enter="handleSubmit"
        />
      </el-form-item>
      <el-form-item>
        <template #label>
          <span>
            项目描述
            <span class="form-label-optional">选填</span>
          </span>
        </template>
        <el-input
          v-model="description"
          type="textarea"
          :rows="2"
          resize="none"
          placeholder="简要说明项目背景或处理范围"
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">创建</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { createProjectApi } from "@/api/project";
import { domainName } from "@/config/domain";
import type { Project } from "@/types/project";
import { ApiError } from "@/types/api";

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{
  success: [project: Project];
}>();

const name = ref("");
const description = ref("");
const submitting = ref(false);

watch(visible, (open) => {
  if (!open) return;
  name.value = "";
  description.value = "";
});

function buildProjectCode(projectName: string) {
  const slug = projectName
    .trim()
    .toLowerCase()
    .replace(/[^\w\u4e00-\u9fa5]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 32);
  return `${slug || "project"}-${Date.now().toString(36)}`;
}

async function handleSubmit() {
  const trimmedName = name.value.trim();
  if (!trimmedName) {
    ElMessage.warning("项目名称不能为空");
    return;
  }

  submitting.value = true;
  try {
    const project = await createProjectApi({
      name: trimmedName,
      code: buildProjectCode(trimmedName),
      description: description.value.trim() || null,
    });
    visible.value = false;
    emit("success", project);
  } catch (error) {
    const message = error instanceof ApiError ? error.message : "项目创建失败";
    ElMessage.error(message);
  } finally {
    submitting.value = false;
  }
}
</script>
