<template>
  <el-drawer
    :model-value="modelValue"
    title="历史版本"
    size="420px"
    destroy-on-close
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div v-loading="loading" class="memory-revisions">
      <div v-if="!revisions.length && !loading" class="memory-revisions__empty">暂无历史版本</div>
      <ul v-else class="memory-revisions__list">
        <li v-for="item in revisions" :key="item.id" class="memory-revisions__item">
          <div class="memory-revisions__head">
            <div class="memory-revisions__title">
              <span class="memory-revisions__version">v{{ item.version }}</span>
              <span class="memory-revisions__source">{{ sourceLabel(item.source_type) }}</span>
            </div>
            <el-button
              size="small"
              :loading="restoringVersion === item.version"
              :disabled="restoringVersion !== null || item.version === currentVersion"
              @click="emit('restore', item.version)"
            >
              {{ item.version === currentVersion ? "当前" : "恢复" }}
            </el-button>
          </div>
          <p class="memory-revisions__time">
            {{ formatTime(item.created_at) }}
          </p>
          <pre class="memory-revisions__preview">{{ item.content }}</pre>
        </li>
      </ul>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
import dayjs from "dayjs";
import type { UserMemoryRevision } from "@/types/memory";

withDefaults(
  defineProps<{
    modelValue: boolean;
    revisions: UserMemoryRevision[];
    loading?: boolean;
    restoringVersion?: number | null;
    currentVersion?: number;
  }>(),
  {
    loading: false,
    restoringVersion: null,
    currentVersion: 0,
  }
);

const emit = defineEmits<{
  "update:modelValue": [value: boolean];
  restore: [version: number];
}>();

const SOURCE_LABELS: Record<string, string> = {
  frontend: "前端编辑",
  explicit: "对话记住",
  automatic: "自动提取",
  migration: "数据迁移",
};

function sourceLabel(type: string) {
  return SOURCE_LABELS[type] ?? type;
}

function formatTime(value: string) {
  return dayjs(value).format("YYYY-MM-DD HH:mm");
}
</script>

<style scoped lang="scss">
.memory-revisions {
  min-height: 200px;
}

.memory-revisions__empty {
  padding: 48px 16px;
  font-size: 13px;
  color: var(--text-tertiary);
  text-align: center;
  background: var(--bg-muted);
  border: 1px dashed var(--border-default);
  border-radius: var(--radius-md);
}

.memory-revisions__list {
  padding: 0;
  margin: 0;
  list-style: none;
}

.memory-revisions__item {
  padding: 14px 0;
  border-bottom: 1px solid var(--border-default);

  &:last-child {
    border-bottom: none;
  }
}

.memory-revisions__head {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
}

.memory-revisions__title {
  display: flex;
  gap: 8px;
  align-items: center;
  min-width: 0;
}

.memory-revisions__version {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.memory-revisions__source {
  padding: 1px 8px;
  font-size: 12px;
  color: var(--text-secondary);
  background: var(--bg-subtle);
  border-radius: 999px;
}

.memory-revisions__time {
  margin: 6px 0 10px;
  font-size: 12px;
  color: var(--text-tertiary);
}

.memory-revisions__preview {
  max-height: 160px;
  padding: 10px 12px;
  margin: 0;
  overflow: auto;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 12px;
  line-height: 1.55;
  color: var(--text-secondary);
  overflow-wrap: anywhere;
  white-space: pre-wrap;
  background: var(--bg-subtle);
  border-radius: var(--radius-md);
}
</style>
