<template>
  <el-drawer :model-value="visible" title="处理历史" size="420px" @close="emit('close')">
    <div v-loading="loading" class="workbench-history">
      <div v-if="!items.length && !loading" class="workbench-history__empty">暂无历史结果</div>
      <button
        v-for="item in items"
        :key="item.id"
        type="button"
        class="workbench-history__item"
        @click="emit('select', item.id)"
      >
        <div class="workbench-history__item-head">
          <strong>{{ item.title }}</strong>
          <el-tag size="small">{{ item.result_type }}</el-tag>
        </div>
        <div class="workbench-history__item-meta">
          <span>{{ item.status }}</span>
          <span>{{ formatDateTime(item.created_at) }}</span>
        </div>
      </button>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
/** 工作台历史抽屉：list 摘要 + 点击用 result_id 拉完整页 */
import dayjs from "dayjs";
import type { WorkbenchResultSummary } from "@/types/workbench";

defineProps<{
  visible: boolean;
  loading?: boolean;
  items: WorkbenchResultSummary[];
}>();

const emit = defineEmits<{
  close: [];
  select: [resultId: string];
}>();

function formatDateTime(value: string) {
  return dayjs(value).format("YYYY-MM-DD HH:mm");
}
</script>

<style scoped lang="scss">
.workbench-history {
  min-height: 120px;
}

.workbench-history__empty {
  padding: 48px 16px;
  font-size: 13px;
  color: var(--text-tertiary);
  text-align: center;
  background: var(--bg-muted);
  border: 1px dashed var(--border-default);
  border-radius: var(--radius-md);
}

.workbench-history__item {
  display: block;
  width: 100%;
  padding: 12px 14px;
  margin-bottom: 8px;
  text-align: left;
  cursor: pointer;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  transition:
    border-color var(--transition-fast),
    background var(--transition-fast),
    box-shadow var(--transition-fast);

  &:hover {
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);
    box-shadow: var(--surface-shadow-sm);
  }
}

.workbench-history__item-head {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;

  strong {
    font-size: 13px;
    color: var(--text-primary);
  }
}

.workbench-history__item-meta {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: var(--text-tertiary);
}
</style>
