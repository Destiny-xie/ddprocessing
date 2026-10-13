<template>
  <span class="workbench-progress-badge" :class="`workbench-progress-badge--${progress.status}`">
    {{ progress.currentStepTitle }}
    {{ progress.currentStep + 1 }}/{{ progress.totalSteps }}
    ·
    {{ statusLabel }}
  </span>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { WORKBENCH_PIPELINE_STATUS_LABELS, type WorkbenchProgress } from "@/types/workbench";

const props = defineProps<{
  progress: WorkbenchProgress;
}>();

const statusLabel = computed(() => WORKBENCH_PIPELINE_STATUS_LABELS[props.progress.status]);
</script>

<style scoped lang="scss">
.workbench-progress-badge {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  padding: 4px 12px;
  font-size: 12px;
  font-weight: 500;
  line-height: 1.4;
  white-space: nowrap;
  border-radius: var(--radius-full);

  &--in_progress {
    color: var(--color-primary);
    background: var(--color-primary-bg);
    border: 1px solid var(--color-primary-border);
  }

  &--completed {
    color: var(--color-success);
    background: var(--color-success-bg);
    border: 1px solid var(--color-success-border);
  }

  &--pending {
    color: var(--text-secondary);
    background: var(--bg-subtle);
    border: 1px solid var(--border-default);
  }
}
</style>
