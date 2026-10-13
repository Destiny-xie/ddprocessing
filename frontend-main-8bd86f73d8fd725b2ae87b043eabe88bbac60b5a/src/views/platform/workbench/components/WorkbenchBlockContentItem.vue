<template>
  <WorkbenchMetricGrid
    v-if="item.type === 'metric-grid'"
    :items="item.data.items"
    :columns="item.data.columns"
  />

  <WorkbenchBulletList
    v-else-if="item.type === 'bullet-list'"
    :items="item.data.items"
    :variant="item.data.variant"
  />

  <WorkbenchLineChart
    v-else-if="item.type === 'line-chart'"
    :points="item.data.points"
    :base-value="item.data.baseValue"
    :unit="item.data.unit"
    :y-min="item.data.yMin"
    :y-max="item.data.yMax"
    :y-step="item.data.yStep"
    :legend="item.data.legend"
  />

  <WorkbenchLineChart
    v-else-if="item.type === 'comparison-chart'"
    :series="item.data.series"
    :unit="item.data.unit"
    :y-min="item.data.yMin"
    :y-max="item.data.yMax"
    :y-step="item.data.yStep"
  />

  <WorkbenchScatterChart
    v-else-if="item.type === 'scatter-chart'"
    :series="item.data.series"
    :x-label="item.data.xLabel"
    :y-label="item.data.yLabel"
    :x-min="item.data.xMin"
    :x-max="item.data.xMax"
    :y-min="item.data.yMin"
    :y-max="item.data.yMax"
  />

  <WorkbenchStatsTable
    v-else-if="item.type === 'stats-table'"
    :columns="item.data.columns"
    :rows="item.data.rows"
  />

  <WorkbenchActionButtons
    v-else-if="item.type === 'action-panel'"
    :actions="item.data.actions"
    @action-click="emit('action-click', $event)"
  />

  <WorkbenchResultMap v-else-if="item.type === 'result-map'" v-bind="item.data" />
</template>

<script setup lang="ts">
import WorkbenchMetricGrid from "./WorkbenchMetricGrid.vue";
import WorkbenchBulletList from "./WorkbenchBulletList.vue";
import WorkbenchLineChart from "./WorkbenchLineChart.vue";
import WorkbenchScatterChart from "./WorkbenchScatterChart.vue";
import WorkbenchStatsTable from "./WorkbenchStatsTable.vue";
import WorkbenchActionButtons from "./WorkbenchActionButtons.vue";
import WorkbenchResultMap from "./WorkbenchResultMap.vue";
import type { WorkbenchBlockContentItem } from "../types";

defineProps<{
  item: WorkbenchBlockContentItem;
}>();

const emit = defineEmits<{
  "action-click": [id: string];
}>();
</script>
