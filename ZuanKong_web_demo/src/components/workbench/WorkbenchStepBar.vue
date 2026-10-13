<template>
  <section class="workbench-step-bar" aria-label="数据处理流程">
    <button type="button" class="workbench-step-bar__toggle" @click="expanded = !expanded">
      <span class="workbench-step-bar__toggle-label">处理流程</span>
      <el-icon
        class="workbench-step-bar__chevron"
        :class="{ 'workbench-step-bar__chevron--open': expanded }"
      >
        <ArrowDown />
      </el-icon>
    </button>

    <div v-show="expanded" class="workbench-step-bar__body">
      <nav class="workbench-step-bar__steps">
        <WorkbenchStepItem
          v-for="(step, index) in stepsWithStatus"
          :key="step.id"
          :label="step.label"
          :icon="step.icon"
          :status="step.status"
          :show-left-connector="index > 0"
          :show-right-connector="index < stepsWithStatus.length - 1"
          :left-connector-active="index > 0 && index <= effectiveReachedStep"
          :right-connector-active="index < effectiveReachedStep"
          :clickable="isStepClickable(step.id, index)"
          @click="handleStepClick(index, step.id)"
        />
      </nav>
      <!-- 子页标签 -->
      <div class="workbench-step-bar__sub-tabs">
        <span
          v-for="tab in subTabs"
          :key="tab.key"
          class="sub-tab"
          :class="{ 'sub-tab--active': activeTab === tab.key }"
          @click="handleSubTabClick(tab.key)"
        >
          <el-icon v-if="tab.icon" :size="14"><component :is="tab.icon" /></el-icon>
          {{ tab.label }}
        </span>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { ArrowDown } from "@element-plus/icons-vue";
import { useLocalStorage } from "@vueuse/core";
import type { Component } from "vue";
import WorkbenchStepItem from "./WorkbenchStepItem.vue";
import { WORKBENCH_STEPS } from "./constants";
import { isStepNavigable } from "./utils/stepResultType";
import type { WorkbenchStepDefinition, WorkbenchStepId, WorkbenchStepStatus } from "./types";

const props = withDefaults(
  defineProps<{
    currentStep?: number;
    reachedStep?: number;
    steps?: WorkbenchStepDefinition[];
    navigable?: boolean;
    /** 子页标签列表 */
    subTabs?: { key: string; label: string; icon?: Component }[];
    /** 当前激活的子页 */
    activeTab?: string;
  }>(),
  {
    currentStep: 0,
    steps: () => WORKBENCH_STEPS,
    navigable: false,
    subTabs: () => [],
    activeTab: "",
  }
);

const emit = defineEmits<{
  "step-click": [payload: { index: number; id: WorkbenchStepId }];
  "sub-tab-click": [key: string];
}>();

const expanded = useLocalStorage("workbench-step-bar-expanded", true);

const effectiveReachedStep = computed(() =>
  Math.max(props.reachedStep ?? props.currentStep, props.currentStep)
);

function resolveStatus(index: number): WorkbenchStepStatus {
  if (index === props.currentStep) return "current";
  if (index <= effectiveReachedStep.value) return "completed";
  return "pending";
}

const stepsWithStatus = computed(() =>
  props.steps.map((step, index) => ({
    ...step,
    status: resolveStatus(index),
  }))
);

function isStepClickable(id: WorkbenchStepId, index: number) {
  if (!props.navigable) return false;
  return isStepNavigable(id, "completed");
}

function handleStepClick(index: number, id: WorkbenchStepId) {
  if (!isStepClickable(id, index)) return;
  emit("step-click", { index, id });
}

function handleSubTabClick(key: string) {
  emit("sub-tab-click", key);
}
</script>

<style scoped lang="scss">
.workbench-step-bar {
  width: 100%;
  overflow: hidden;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
  box-shadow: var(--surface-shadow-sm);
}

.workbench-step-bar__toggle {
  display: flex;
  gap: 12px;
  align-items: center;
  width: 100%;
  padding: 8px 14px;
  font: inherit;
  color: var(--text-primary);
  cursor: pointer;
  background: transparent;
  border: none;
  transition: background var(--transition-fast);

  &:hover {
    background: var(--bg-subtle);
  }
}

.workbench-step-bar__toggle-label {
  flex: 1;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  text-align: left;
}

.workbench-step-bar__chevron {
  flex-shrink: 0;
  font-size: 14px;
  color: var(--text-tertiary);
  transition: transform var(--transition-fast);

  &--open {
    transform: rotate(180deg);
  }
}

.workbench-step-bar__body {
  border-top: 1px solid var(--border-default);
}

.workbench-step-bar__steps {
  display: flex;
  width: 100%;
  padding: 10px 14px 6px;
}

.workbench-step-bar__sub-tabs {
  display: flex;
  gap: 2px;
  padding: 0 14px 8px;
}

.sub-tab {
  display: inline-flex;
  gap: 5px;
  align-items: center;
  padding: 4px 12px;
  font-size: 11px;
  font-weight: 500;
  color: var(--text-secondary);
  cursor: pointer;
  border-radius: var(--radius-md) var(--radius-md) 0 0;
  transition: color var(--transition-fast), background var(--transition-fast);
  border: 1px solid transparent;
  border-bottom: none;

  &:hover {
    color: var(--text-primary);
    background: var(--bg-subtle);
  }

  &--active {
    color: var(--color-primary);
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);
  }
}
</style>