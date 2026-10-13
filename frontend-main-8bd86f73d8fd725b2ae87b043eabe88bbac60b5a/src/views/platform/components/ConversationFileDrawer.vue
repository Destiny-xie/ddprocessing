<template>
  <el-drawer :model-value="visible" title="会话文件" size="420px" @close="emit('close')">
    <div v-loading="loading" class="task-files">
      <div v-if="!files.length && !loading" class="task-files__empty">暂无附件</div>
      <ul v-else class="task-files__list">
        <li v-for="file in files" :key="file.id" class="task-files__item">
          <div class="task-files__info">
            <span class="task-files__name">{{ file.original_name }}</span>
            <span class="task-files__meta">{{ file.file_scope }} · {{ file.status }}</span>
          </div>
          <div class="task-files__actions">
            <el-button link type="primary" @click="emit('download', file.id)">下载</el-button>
          </div>
        </li>
      </ul>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
/** 会话文件抽屉：/portal/file/list?conversation_id=，与左侧会话 upload/list（DeerFlow 桥接）不同 */
import type { StoredFile } from "@/types/file";

defineProps<{
  visible: boolean;
  loading?: boolean;
  files: StoredFile[];
}>();

const emit = defineEmits<{
  close: [];
  download: [fileId: string];
}>();
</script>

<style scoped lang="scss">
.task-files {
  min-height: 120px;
}

.task-files__empty {
  padding: 48px 16px;
  font-size: 13px;
  color: var(--text-tertiary);
  text-align: center;
  background: var(--bg-muted);
  border: 1px dashed var(--border-default);
  border-radius: var(--radius-md);
}

.task-files__list {
  padding: 0;
  margin: 0;
  list-style: none;
}

.task-files__item {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  margin-bottom: 8px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  transition:
    border-color var(--transition-fast),
    background var(--transition-fast);

  &:hover {
    background: var(--bg-subtle);
    border-color: var(--color-primary-border);
  }
}

.task-files__info {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.task-files__name {
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 13px;
  color: var(--text-primary);
  white-space: nowrap;
}

.task-files__meta {
  font-size: 12px;
  color: var(--text-tertiary);
}

.task-files__actions {
  display: flex;
  flex-shrink: 0;
  gap: 4px;
}
</style>
