<template>
  <div class="workbench-result-map">
    <el-tabs v-model="activeTabId" class="workbench-result-map__tabs">
      <el-tab-pane v-for="tab in tabs" :key="tab.id" :name="tab.id">
        <template #label>
          <span class="workbench-result-map__tab-label">
            {{ tab.label }}
            <span v-if="tab.recommended" class="workbench-result-map__tab-badge">推荐</span>
          </span>
        </template>
      </el-tab-pane>
    </el-tabs>

    <div class="workbench-result-map__body">
      <div class="workbench-result-map__main">
        <div v-if="!mainValues.length" class="workbench-result-map__empty">暂无结果图数据</div>
        <VChart v-else class="workbench-result-map__chart" :option="mainChartOption" autoresize />
      </div>

      <div class="workbench-result-map__thumbs">
        <button
          v-for="thumb in thumbnails"
          :key="thumb.id"
          type="button"
          class="workbench-result-map__thumb"
          :class="{
            'workbench-result-map__thumb--active': thumb.id === activeThumbnailId,
            'workbench-result-map__thumb--recommended': thumb.recommended,
          }"
          @click="activeThumbnailId = thumb.id"
        >
          <div
            v-if="!resolveLayerValues(activeTabId, thumb.id).length"
            class="workbench-result-map__thumb-empty"
          />
          <VChart
            v-else
            class="workbench-result-map__thumb-chart"
            :option="buildThumbOption(thumb.id)"
            autoresize
          />
          <span class="workbench-result-map__thumb-label">{{ thumb.label }}</span>
          <span v-if="thumb.recommended" class="workbench-result-map__thumb-badge">推荐</span>
        </button>
      </div>
    </div>

    <p v-if="footerNote" class="workbench-result-map__note">{{ footerNote }}</p>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { HeatmapChart } from "echarts/charts";
import { GridComponent, VisualMapComponent } from "echarts/components";
import type { ComposeOption } from "echarts/core";
import type { HeatmapSeriesOption } from "echarts/charts";
import type { GridComponentOption, VisualMapComponentOption } from "echarts/components";
import VChart from "vue-echarts";
import type {
  WorkbenchResultMapCell,
  WorkbenchResultMapPayload,
  WorkbenchResultMapThumbnail,
} from "../types";

use([CanvasRenderer, HeatmapChart, GridComponent, VisualMapComponent]);

type ChartOption = ComposeOption<
  HeatmapSeriesOption | GridComponentOption | VisualMapComponentOption
>;

const props = defineProps<WorkbenchResultMapPayload>();

const activeTabId = ref(props.activeTabId ?? props.tabs[0]?.id ?? "");
const activeThumbnailId = ref(props.activeThumbnailId ?? props.thumbnails[0]?.id ?? "");

const themeColors = computed(() => {
  if (props.theme === "green") {
    return ["#ecfdf5", "#6ee7b7", "#10b981", "#047857", "#064e3b"];
  }
  return ["#eff6ff", "#93c5fd", "#3b82f6", "#1d4ed8", "#1e3a8a"];
});

function resolveCssVar(name: string, fallback: string) {
  if (typeof document === "undefined") return fallback;
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

function resolveLayerValues(tabId: string, thumbnailId: string): WorkbenchResultMapCell[] {
  return (
    props.layers.find((layer) => layer.tabId === tabId && layer.thumbnailId === thumbnailId)
      ?.values ?? []
  );
}

const mainValues = computed(() => resolveLayerValues(activeTabId.value, activeThumbnailId.value));

function buildChartOption(values: WorkbenchResultMapCell[], compact = false): ChartOption {
  const textTertiary = resolveCssVar("--text-tertiary", "#98a2b3");
  const borderMuted = resolveCssVar("--border-muted", "#f2f4f7");

  return {
    animation: false,
    grid: compact
      ? { top: 4, right: 4, bottom: 4, left: 4 }
      : { top: 12, right: 56, bottom: 40, left: 56 },
    xAxis: {
      type: "category",
      show: !compact,
      data: compact
        ? []
        : Array.from({ length: 4 }, (_, index) =>
            String(Math.round(props.xMin + ((props.xMax - props.xMin) * index) / 3))
          ),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: textTertiary, fontSize: 10 },
      splitLine: { show: false },
    },
    yAxis: {
      type: "category",
      show: !compact,
      data: compact
        ? []
        : Array.from({ length: 4 }, (_, index) =>
            String(Math.round(props.yMin + ((props.yMax - props.yMin) * index) / 3))
          ),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: textTertiary, fontSize: 10 },
      splitLine: { show: false },
    },
    visualMap: {
      show: !compact,
      min: props.valueMin,
      max: props.valueMax,
      calculable: false,
      orient: "vertical",
      right: 8,
      top: "center",
      itemHeight: 120,
      text: [props.unit, ""],
      textStyle: { color: textTertiary, fontSize: 10 },
      inRange: { color: themeColors.value },
    },
    series: [
      {
        type: "heatmap",
        data: values,
        emphasis: { itemStyle: { borderColor: borderMuted } },
        itemStyle: { borderWidth: 0 },
      },
    ],
  };
}

const mainChartOption = computed(() => buildChartOption(mainValues.value));

function buildThumbOption(thumbId: WorkbenchResultMapThumbnail["id"]): ChartOption {
  return buildChartOption(resolveLayerValues(activeTabId.value, thumbId), true);
}
</script>

<style scoped lang="scss">
.workbench-result-map__tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 12px;
  }

  :deep(.el-tabs__item) {
    font-size: 13px;
  }
}

.workbench-result-map__tab-label {
  display: inline-flex;
  gap: 6px;
  align-items: center;
}

.workbench-result-map__tab-badge {
  padding: 1px 6px;
  font-size: 11px;
  font-weight: 500;
  color: var(--color-primary);
  background: var(--color-primary-bg);
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-full);
}

.workbench-result-map__body {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 148px;
  gap: 12px;
  min-height: 320px;
}

.workbench-result-map__main {
  min-width: 0;
  overflow: hidden;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.workbench-result-map__chart {
  width: 100%;
  height: 320px;
}

.workbench-result-map__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 320px;
  font-size: 13px;
  color: var(--text-tertiary);
  background: var(--bg-subtle);
}

.workbench-result-map__thumbs {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.workbench-result-map__thumb {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 6px;
  cursor: pointer;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  transition:
    border-color var(--transition-fast),
    box-shadow var(--transition-fast);

  &:hover {
    border-color: var(--color-primary-border);
  }

  &--active {
    border-color: var(--color-primary);
    box-shadow: 0 0 0 2px var(--color-primary-bg);
  }

  &--recommended {
    .workbench-result-map__thumb-label {
      font-weight: 600;
      color: var(--color-primary);
    }
  }
}

.workbench-result-map__thumb-chart {
  width: 100%;
  height: 72px;
}

.workbench-result-map__thumb-empty {
  width: 100%;
  height: 72px;
  background: var(--bg-subtle);
  border-radius: var(--radius-sm);
}

.workbench-result-map__thumb-label {
  font-size: 11px;
  line-height: 1.3;
  color: var(--text-secondary);
  text-align: center;
}

.workbench-result-map__thumb-badge {
  position: absolute;
  top: 4px;
  right: 4px;
  padding: 1px 5px;
  font-size: 10px;
  color: var(--color-primary);
  background: var(--color-primary-bg);
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-full);
}

.workbench-result-map__note {
  margin: 10px 0 0;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-tertiary);
}
</style>
