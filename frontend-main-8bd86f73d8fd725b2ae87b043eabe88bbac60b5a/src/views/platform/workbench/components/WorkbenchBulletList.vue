<template>
  <ul class="workbench-bullet-list" :class="`workbench-bullet-list--${variant}`">
    <li v-for="(item, index) in items" :key="index" class="workbench-bullet-list__item">
      <span v-if="variant === 'numbered'" class="workbench-bullet-list__index">
        {{ index + 1 }}
      </span>
      <span v-else class="workbench-bullet-list__icon">
        <el-icon><CircleCheckFilled /></el-icon>
      </span>
      <span class="workbench-bullet-list__text">{{ item }}</span>
    </li>
  </ul>
</template>

<script setup lang="ts">
import { CircleCheckFilled } from "@element-plus/icons-vue";
import type { WorkbenchBulletVariant } from "../types";

withDefaults(
  defineProps<{
    items: string[];
    variant?: WorkbenchBulletVariant;
  }>(),
  {
    variant: "info",
  }
);
</script>

<style scoped lang="scss">
.workbench-bullet-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 0;
  margin: 0;
  list-style: none;
}

.workbench-bullet-list__item {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 12px 14px;
  border-radius: var(--radius-md);
}

.workbench-bullet-list__icon {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  margin-top: 1px;
  font-size: 22px;
  color: var(--color-primary);
}

.workbench-bullet-list__text {
  font-size: 13px;
  line-height: 1.6;
  color: var(--text-secondary);
}

.workbench-bullet-list--info .workbench-bullet-list__item {
  background: var(--color-info-bg);
  border: 1px solid var(--color-info-border);
}

.workbench-bullet-list--primary .workbench-bullet-list__item {
  background: var(--color-primary-bg);
  border: 1px solid var(--color-primary-border);
}

.workbench-bullet-list--numbered .workbench-bullet-list__item {
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
}

.workbench-bullet-list__index {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  margin-top: 1px;
  font-size: 12px;
  font-weight: 600;
  color: var(--color-primary);
  background: var(--color-primary-bg);
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-full);
}
</style>
