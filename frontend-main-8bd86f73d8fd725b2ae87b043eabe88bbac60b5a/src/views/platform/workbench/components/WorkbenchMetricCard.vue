<template>
  <div class="workbench-metric-card" :class="`workbench-metric-card--${item.theme}`">
    <div v-if="item.progress != null" class="workbench-metric-card__progress">
      <el-progress
        type="circle"
        :percentage="item.progress"
        :width="44"
        :stroke-width="4"
        :color="progressColor"
      />
    </div>
    <div v-else class="workbench-metric-card__icon">
      <el-icon><component :is="resolveWorkbenchIcon(item.icon)" /></el-icon>
    </div>
    <div class="workbench-metric-card__content">
      <span class="workbench-metric-card__label">{{ item.label }}</span>
      <span class="workbench-metric-card__value">{{ item.value }}</span>
      <span v-if="item.hint" class="workbench-metric-card__hint">{{ item.hint }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { resolveWorkbenchIcon } from "../utils/icons";
import type { WorkbenchMetricItem } from "../types";

const props = defineProps<{
  item: WorkbenchMetricItem;
}>();

function resolveCssVar(name: string, fallback: string) {
  if (typeof document === "undefined") return fallback;
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

const progressColor = computed(() => {
  const map = {
    green: resolveCssVar("--color-success", "#10b981"),
    blue: resolveCssVar("--color-primary", "#2f6bff"),
    orange: resolveCssVar("--color-warning", "#f59e0b"),
    slate: resolveCssVar("--text-secondary", "#475467"),
    red: resolveCssVar("--color-error", "#ef4444"),
  } as const;
  return map[props.item.theme];
});
</script>

<style scoped lang="scss">
.workbench-metric-card {
  display: flex;
  gap: 12px;
  align-items: center;
  min-width: 0;
  padding: 12px 14px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.workbench-metric-card__icon {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  font-size: 20px;
  border-radius: var(--radius-full);
}

.workbench-metric-card__content {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.workbench-metric-card__label {
  font-size: 12px;
  line-height: 1.4;
}

.workbench-metric-card__value {
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 15px;
  font-weight: 600;
  line-height: 1.3;
  white-space: nowrap;
}

.workbench-metric-card__hint {
  font-size: 11px;
  line-height: 1.4;
  color: var(--text-tertiary);
}

.workbench-metric-card__progress {
  flex-shrink: 0;

  :deep(.el-progress__text) {
    font-size: 11px !important;
    font-weight: 600;
  }
}

.workbench-metric-card--green {
  background: var(--color-success-bg);
  border-color: var(--color-success-border);

  .workbench-metric-card__icon {
    color: var(--color-success);
    background: color-mix(in srgb, var(--color-success) 14%, transparent);
  }

  .workbench-metric-card__label,
  .workbench-metric-card__value {
    color: var(--color-success);
  }

  .workbench-metric-card__value {
    color: color-mix(in srgb, var(--color-success) 72%, #000);
  }
}

.workbench-metric-card--blue {
  background: var(--color-primary-light);
  border-color: var(--color-primary-border);

  .workbench-metric-card__icon {
    color: var(--color-primary);
    background: var(--color-primary-bg);
  }

  .workbench-metric-card__label {
    color: var(--color-primary);
  }

  .workbench-metric-card__value {
    color: var(--color-primary-active);
  }
}

.workbench-metric-card--orange {
  background: var(--color-warning-bg);
  border-color: var(--color-warning-border);

  .workbench-metric-card__icon {
    color: var(--color-warning);
    background: color-mix(in srgb, var(--color-warning) 14%, transparent);
  }

  .workbench-metric-card__label {
    color: var(--color-warning);
  }

  .workbench-metric-card__value {
    color: color-mix(in srgb, var(--color-warning) 72%, #000);
  }
}

.workbench-metric-card--slate {
  background: var(--bg-subtle);

  .workbench-metric-card__icon {
    color: var(--text-secondary);
    background: color-mix(in srgb, var(--text-secondary) 10%, transparent);
  }

  .workbench-metric-card__label {
    color: var(--text-secondary);
  }

  .workbench-metric-card__value {
    color: var(--text-primary);
  }
}

.workbench-metric-card--red {
  background: var(--color-error-bg);
  border-color: var(--color-error-border);

  .workbench-metric-card__icon {
    color: var(--color-error);
    background: color-mix(in srgb, var(--color-error) 14%, transparent);
  }

  .workbench-metric-card__label {
    color: var(--color-error);
  }

  .workbench-metric-card__value {
    color: color-mix(in srgb, var(--color-error) 72%, #000);
  }
}
</style>
