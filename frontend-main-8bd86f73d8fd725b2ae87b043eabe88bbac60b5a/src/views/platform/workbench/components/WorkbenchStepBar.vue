<template>
  <section
    class="workbench-step-bar"
    :class="{ 'workbench-step-bar--collapsed': !expanded }"
    aria-label="数据处理流程"
  >
    <button type="button" class="workbench-step-bar__toggle" @click="expanded = !expanded">
      <span class="workbench-step-bar__toggle-label">处理流程</span>
      <el-icon
        class="workbench-step-bar__chevron"
        :class="{ 'workbench-step-bar__chevron--open': expanded }"
      >
        <ArrowDown />
      </el-icon>
    </button>

    <nav v-show="expanded" class="workbench-step-bar__body">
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
  </section>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { ArrowDown } from "@element-plus/icons-vue";
import { useLocalStorage } from "@vueuse/core";
import WorkbenchStepItem from "./WorkbenchStepItem.vue";
import { WORKBENCH_STEPS } from "../constants";
import { isStepNavigable } from "../utils/stepResultType";
import type { WorkbenchStepDefinition, WorkbenchStepId, WorkbenchStepStatus } from "../types";

const props = withDefaults(
  defineProps<{
    /** 当前正在查看的步骤（高亮） */
    currentStep?: number;
    /**
     * 流水线已到达的最远步骤（0-based）。
     * 回看历史步骤时仍按此判断 completed / 可点击，避免后面步骤变 pending。
     * 未传时等同于 currentStep。
     */
    reachedStep?: number;
    steps?: WorkbenchStepDefinition[];
    /** 为 true 时，已到达且可映射 result_type 的步骤可点击切换结果 */
    navigable?: boolean;
  }>(),
  {
    currentStep: 0,
    steps: () => WORKBENCH_STEPS,
    navigable: false,
  }
);

const emit = defineEmits<{
  "step-click": [payload: { index: number; id: WorkbenchStepId }];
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
  if (index > effectiveReachedStep.value) return false;
  return isStepNavigable(id, "completed");
}

function handleStepClick(index: number, id: WorkbenchStepId) {
  if (!isStepClickable(id, index)) return;
  emit("step-click", { index, id });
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
  padding: 10px 14px;
  font: inherit;
  color: var(--text-primary);
  cursor: pointer;
  background: transparent;
  border: none;
  transition:
    background var(--transition-fast),
    border-color var(--transition-fast);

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
  display: flex;
  width: 100%;
  padding: 8px 10px 10px;
  border-top: 1px solid var(--border-default);
}

.workbench-step-bar--collapsed {
  .workbench-step-bar__toggle {
    border-bottom: none;
  }
}
</style>
