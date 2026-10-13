<template>
  <div class="composer-project-picker">
    <el-select
      :model-value="projectStore.currentProjectId"
      class="composer-project-picker__select"
      size="small"
      placeholder="无项目"
      :loading="projectStore.projectsLoading"
      clearable
      filterable
      @update:model-value="handleChange"
      @clear="handleChange('')"
    >
      <el-option label="无项目" value="">
        <span class="composer-project-picker__option">
          <el-icon><ChatDotRound /></el-icon>
          无项目
        </span>
      </el-option>
      <el-option
        v-for="item in projectStore.projects"
        :key="item.id"
        :label="item.name"
        :value="item.id"
      >
        <span class="composer-project-picker__option">
          <el-icon><Folder /></el-icon>
          {{ item.name }}
        </span>
      </el-option>
    </el-select>
    <span class="composer-project-picker__hint">
      {{ projectStore.currentProject ? "会话将归属此项目" : "独立会话，不归属项目" }}
    </span>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from "vue-router";
import { ChatDotRound, Folder } from "@element-plus/icons-vue";
import { useProjectStore } from "@/stores/project";

const projectStore = useProjectStore();
const router = useRouter();

/** 切换项目后进入该作用域的新会话草稿（不带走旧会话） */
async function handleChange(projectId: string | null | undefined) {
  const nextId = projectId ?? "";
  await projectStore.setCurrentProject(nextId);
  await router.push({ name: "ConversationHome", query: { draft: "1" } });
}
</script>

<style scoped lang="scss">
.composer-project-picker {
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 8px;
}

.composer-project-picker__select {
  width: auto;
  min-width: 140px;
  max-width: 240px;

  :deep(.el-select__wrapper) {
    min-height: 28px;
    padding: 2px 10px;
    background: var(--bg-subtle);
    border: 1px solid var(--border-default);
    border-radius: var(--radius-full);
    box-shadow: none !important;
  }

  :deep(.el-select__selected-item),
  :deep(.el-select__placeholder) {
    font-size: 12px;
    font-weight: 500;
    color: var(--text-secondary);
  }

  :deep(.el-select__caret) {
    font-size: 12px;
    color: var(--text-tertiary);
  }
}

.composer-project-picker__option {
  display: inline-flex;
  gap: 6px;
  align-items: center;
  font-size: 13px;

  .el-icon {
    font-size: 14px;
    color: var(--text-tertiary);
  }
}

.composer-project-picker__hint {
  font-size: 12px;
  color: var(--text-tertiary);
  white-space: nowrap;
}

@media (max-width: 640px) {
  .composer-project-picker__hint {
    display: none;
  }
}
</style>
