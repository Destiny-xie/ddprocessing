<template>
  <div
    class="workbench-step-item"
    :class="{
      'workbench-step-item--completed': status === 'completed',
      'workbench-step-item--current': status === 'current',
      'workbench-step-item--pending': status === 'pending',
      'workbench-step-item--clickable': clickable,
    }"
    @click="handleClick"
  >
    <div class="workbench-step-item__track">
      <WorkbenchStepConnector :active="leftConnectorActive" :hidden="!showLeftConnector" />

      <div class="workbench-step-item__content">
        <span
          class="workbench-step-item__node"
          :aria-current="status === 'current' ? 'step' : undefined"
        >
          <el-icon v-if="status === 'completed'" class="workbench-step-item__icon">
            <Check />
          </el-icon>
          <el-icon v-else class="workbench-step-item__icon">
            <component :is="icon" />
          </el-icon>
        </span>

        <span class="workbench-step-item__label">{{ label }}</span>
      </div>

      <WorkbenchStepConnector :active="rightConnectorActive" :hidden="!showRightConnector" />
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Component } from "vue";
import { Check } from "@element-plus/icons-vue";
import WorkbenchStepConnector from "./WorkbenchStepConnector.vue";
import type { WorkbenchStepStatus } from "../types";

const props = withDefaults(
  defineProps<{
    label: string;
    icon: Component;
    status: WorkbenchStepStatus;
    showLeftConnector?: boolean;
    showRightConnector?: boolean;
    leftConnectorActive?: boolean;
    rightConnectorActive?: boolean;
    clickable?: boolean;
  }>(),
  {
    showLeftConnector: false,
    showRightConnector: false,
    leftConnectorActive: false,
    rightConnectorActive: false,
    clickable: false,
  }
);

const emit = defineEmits<{
  click: [];
}>();

function handleClick() {
  if (!props.clickable) return;
  emit("click");
}
</script>

<style scoped lang="scss">
.workbench-step-item {
  flex: 1;
  min-width: 0;
}

.workbench-step-item__track {
  display: flex;
  align-items: flex-start;
  width: 100%;

  :deep(.workbench-step-connector) {
    margin-top: 19px;
  }

  :deep(.workbench-step-connector:first-child:not(.workbench-step-connector--hidden)) {
    margin-right: -20px;
  }

  :deep(.workbench-step-connector:last-child:not(.workbench-step-connector--hidden)) {
    margin-left: -20px;
  }
}

.workbench-step-item__content {
  display: flex;
  flex: 0 1 auto;
  flex-direction: column;
  align-items: center;
  min-width: 40px;
  max-width: 100%;
}

.workbench-step-item__node {
  position: relative;
  z-index: 1;
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  background: var(--surface-bg);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-full);
  transition:
    background var(--transition-base),
    border-color var(--transition-base),
    box-shadow var(--transition-base);

  .workbench-step-item--clickable:hover & {
    border-color: var(--color-primary-border);
    box-shadow: var(--surface-shadow-sm);
  }

  .workbench-step-item--completed & {
    background: var(--color-success);
    border-color: var(--color-success);
  }

  .workbench-step-item--current & {
    background: var(--color-primary);
    border-color: var(--color-primary);
    box-shadow: 0 0 0 4px var(--color-primary-bg);
    animation: workbench-step-pulse 2s ease-in-out infinite;
  }
}

.workbench-step-item__icon {
  font-size: 18px;
  color: var(--text-secondary);

  .workbench-step-item--completed &,
  .workbench-step-item--current & {
    color: var(--text-inverse);
  }
}

.workbench-step-item__label {
  box-sizing: border-box;
  display: -webkit-box;
  width: max-content;
  max-width: 100%;
  min-height: calc(1.4em * 2);
  padding: 8px 4px 0;
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  font-size: 12px;
  line-height: 1.4;
  color: var(--text-primary);
  text-align: center;
  word-break: normal;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  transition:
    color var(--transition-fast),
    background var(--transition-fast),
    border-color var(--transition-fast);
  -webkit-box-orient: vertical;

  .workbench-step-item--clickable & {
    cursor: pointer;
  }

  .workbench-step-item--clickable:hover & {
    color: var(--color-primary);
    background: var(--bg-subtle);
    border-color: var(--color-primary-border);
  }

  .workbench-step-item--current & {
    font-weight: 600;
    color: var(--color-primary);
  }
}

@keyframes workbench-step-pulse {
  0%,
  100% {
    box-shadow: 0 0 0 4px var(--color-primary-bg);
  }

  50% {
    box-shadow: 0 0 0 6px var(--color-primary-border);
  }
}
</style>
