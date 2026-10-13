<template>
  <div class="workbench-metric-grid-wrap">
    <div class="workbench-metric-grid" :class="`workbench-metric-grid--cols-${columns}`">
      <WorkbenchMetricCard v-for="(item, index) in items" :key="index" :item="item" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import WorkbenchMetricCard from "./WorkbenchMetricCard.vue";
import type { WorkbenchMetricItem } from "../types";

const props = withDefaults(
  defineProps<{
    items: WorkbenchMetricItem[];
    columns?: 2 | 4;
  }>(),
  {
    columns: 2,
  }
);

const columns = computed(() => props.columns);
</script>

<style scoped lang="scss">
.workbench-metric-grid-wrap {
  width: 100%;
  container-type: inline-size;
}

.workbench-metric-grid {
  display: grid;
  gap: 12px;

  &--cols-2 {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  &--cols-4 {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

@container (max-width: 720px) {
  .workbench-metric-grid--cols-4 {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@container (max-width: 420px) {
  .workbench-metric-grid--cols-2,
  .workbench-metric-grid--cols-4 {
    grid-template-columns: 1fr;
  }
}
</style>
