<template>
  <div
    class="agent-cot-step"
    :class="[`agent-cot-step--${status}`, { 'agent-cot-step--compact': compact }]"
  >
    <div class="agent-cot-step__rail">
      <div class="agent-cot-step__icon-wrap">
        <el-icon v-if="status === 'active'" class="agent-cot-step__icon agent-cot-step__icon--spin">
          <Loading />
        </el-icon>
        <el-icon v-else class="agent-cot-step__icon">
          <component :is="icon" />
        </el-icon>
      </div>
      <span v-if="showConnector" class="agent-cot-step__connector" />
    </div>

    <div class="agent-cot-step__content">
      <p class="agent-cot-step__label">{{ label }}</p>
      <p v-if="description" class="agent-cot-step__description">{{ description }}</p>
      <slot />
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Component } from "vue";
import { Loading } from "@element-plus/icons-vue";

withDefaults(
  defineProps<{
    icon: Component;
    label: string;
    description?: string;
    status?: "complete" | "active" | "pending";
    showConnector?: boolean;
    /** 无详情时收紧留白，避免只剩一列光秃图标 */
    compact?: boolean;
  }>(),
  {
    status: "complete",
    showConnector: true,
    compact: false,
  }
);
</script>

<style scoped lang="scss">
.agent-cot-step {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  width: 100%;
  min-width: 0;
}

.agent-cot-step__rail {
  display: flex;
  flex-shrink: 0;
  flex-direction: column;
  align-items: center;
  width: 22px;
}

.agent-cot-step__icon-wrap {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  background: var(--surface-bg);
  border: 1px solid var(--border-muted);
  border-radius: 999px;
}

.agent-cot-step__icon {
  font-size: 12px;
  color: var(--text-tertiary);
}

.agent-cot-step--active .agent-cot-step__icon-wrap {
  background: var(--color-primary-bg);
  border-color: var(--color-primary-border);
}

.agent-cot-step--active .agent-cot-step__icon {
  color: var(--color-primary);
}

.agent-cot-step__icon--spin {
  animation: spin 1s linear infinite;
}

.agent-cot-step__connector {
  flex: 1;
  width: 1px;
  min-height: 8px;
  margin: 4px 0;
  background: var(--border-muted);
}

.agent-cot-step__content {
  flex: 1 1 auto;
  min-width: 0;
  padding-bottom: 12px;
}

.agent-cot-step--compact .agent-cot-step__content {
  padding-bottom: 4px;
}

.agent-cot-step__label {
  margin: 0;
  font-size: 12px;
  font-weight: 500;
  line-height: 22px;
  color: var(--text-primary);
  overflow-wrap: break-word;
}

.agent-cot-step--active .agent-cot-step__label {
  color: var(--color-primary);
}

.agent-cot-step--pending .agent-cot-step__label {
  color: var(--text-tertiary);
}

.agent-cot-step__description {
  margin: 2px 0 0;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 11px;
  line-height: 1.45;
  color: var(--text-tertiary);
  white-space: nowrap;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
