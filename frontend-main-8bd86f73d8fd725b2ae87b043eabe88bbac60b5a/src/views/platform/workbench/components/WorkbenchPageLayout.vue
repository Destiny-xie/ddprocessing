<template>
  <div class="workbench-page">
    <WorkbenchStepBar
      v-if="page.steps?.length"
      class="workbench-page__step-bar"
      :steps="page.steps"
      :current-step="page.currentStep ?? 0"
      :reached-step="reachedStep ?? page.currentStep ?? 0"
      navigable
      @step-click="emit('step-click', $event)"
    />

    <header class="workbench-page__header">
      <div class="workbench-page__heading">
        <span v-if="page.pageTag" class="workbench-page__tag">
          <el-icon v-if="page.pageTagIcon" class="workbench-page__tag-icon">
            <component :is="resolveWorkbenchIcon(page.pageTagIcon)" />
          </el-icon>
          {{ page.pageTag }}
        </span>
        <h1 class="workbench-page__title">{{ page.pageTitle }}</h1>
        <p v-if="page.pageSubtitle" class="workbench-page__subtitle">{{ page.pageSubtitle }}</p>
      </div>
      <span
        v-if="page.status && page.statusLabel"
        class="workbench-page__status"
        :class="`workbench-page__status--${page.status}`"
      >
        <el-icon>
          <CircleCloseFilled v-if="page.status === 'rejected'" />
          <CircleCheckFilled v-else />
        </el-icon>
        {{ page.statusLabel }}
      </span>
    </header>

    <div class="workbench-page__blocks" :class="`workbench-page__blocks--${layout}`">
      <div
        v-for="block in page.blocks"
        :key="block.id"
        class="workbench-page__block"
        :class="{ 'workbench-page__block--full': block.span === 'full' }"
      >
        <WorkbenchBlockRenderer :block="block" @action-click="emit('action-click', $event)" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { CircleCheckFilled, CircleCloseFilled } from "@element-plus/icons-vue";
import WorkbenchBlockRenderer from "./WorkbenchBlockRenderer.vue";
import WorkbenchStepBar from "./WorkbenchStepBar.vue";
import { resolveWorkbenchIcon } from "../utils/icons";
import type { WorkbenchPageData, WorkbenchStepId } from "../types";

const props = defineProps<{
  page: WorkbenchPageData;
  /** 流水线已到达的最远步骤；回看历史页时用于保持后续步骤可点 */
  reachedStep?: number;
}>();

const emit = defineEmits<{
  "action-click": [id: string];
  "step-click": [payload: { index: number; id: WorkbenchStepId }];
}>();

const layout = computed(() => props.page.layout ?? "two-column");
</script>

<style scoped lang="scss">
.workbench-page__step-bar {
  margin-bottom: 14px;
}

.workbench-page__header {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 14px;
}

.workbench-page__heading {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}

.workbench-page__tag {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  align-self: flex-start;
  padding: 2px 8px;
  font-size: 11px;
  font-weight: 500;
  color: var(--color-success);
  background: var(--color-success-bg);
  border: 1px solid var(--color-success-border);
  border-radius: var(--radius-full);
}

.workbench-page__tag-icon {
  font-size: 13px;
}

.workbench-page__title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  line-height: 1.3;
  color: var(--text-primary);
}

.workbench-page__subtitle {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--text-secondary);
}

.workbench-page__status {
  display: inline-flex;
  gap: 5px;
  align-items: center;
  padding: 4px 10px;
  font-size: 12px;
  font-weight: 500;
  border-radius: var(--radius-full);

  &--completed {
    color: var(--color-success);
    background: var(--color-success-bg);
    border: 1px solid var(--color-success-border);
  }

  &--current {
    color: var(--color-primary);
    background: var(--color-primary-bg);
    border: 1px solid var(--color-primary-border);
  }

  &--pending {
    color: var(--text-secondary);
    background: var(--bg-subtle);
    border: 1px solid var(--border-default);
  }

  &--rejected {
    color: var(--color-error);
    background: var(--color-error-bg);
    border: 1px solid var(--color-error-border);
  }
}

.workbench-page__blocks {
  display: grid;
  gap: 12px;
  align-items: stretch;

  &--two-column {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  &--single {
    grid-template-columns: minmax(0, 1fr);
  }
}

.workbench-page__block {
  display: flex;
  min-height: 0;

  > * {
    flex: 1;
    width: 100%;
  }
}

.workbench-page__block--full {
  grid-column: 1 / -1;
}
</style>
