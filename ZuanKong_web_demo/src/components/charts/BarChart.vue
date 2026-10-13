<template>
  <VChart class="bar-chart" :option="option" autoresize :style="{ height: `${height}px` }" />
</template>

<script setup lang="ts">
import { computed } from "vue";
import { use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { BarChart } from "echarts/charts";
import { GridComponent } from "echarts/components";
import type { ComposeOption } from "echarts/core";
import type { BarSeriesOption } from "echarts/charts";
import type { GridComponentOption } from "echarts/components";
import VChart from "vue-echarts";

use([CanvasRenderer, BarChart, GridComponent]);

type ChartOption = ComposeOption<BarSeriesOption | GridComponentOption>;

const props = withDefaults(
  defineProps<{
    labels: string[];
    values: number[];
    unit?: string;
    color?: string;
    height?: number;
  }>(),
  {
    unit: "",
    color: "#2f6bff",
    height: 260,
  }
);

function resolveCssVar(name: string, fallback: string) {
  if (typeof document === "undefined") return fallback;
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

const option = computed<ChartOption>(() => {
  const textTertiary = resolveCssVar("--text-tertiary", "#98a2b3");
  const borderMuted = resolveCssVar("--border-muted", "#f2f4f7");
  return {
    animation: false,
    grid: { top: 20, right: 16, bottom: 28, left: 44 },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
    },
    xAxis: {
      type: "category",
      data: props.labels,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: textTertiary, fontSize: 11, interval: 0, rotate: props.labels.length > 6 ? 30 : 0 },
    },
    yAxis: {
      type: "value",
      name: props.unit,
      nameTextStyle: { color: textTertiary, fontSize: 11 },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: textTertiary, fontSize: 10 },
      splitLine: { lineStyle: { color: borderMuted, type: "dashed" } },
    },
    series: [
      {
        type: "bar",
        data: props.values,
        barMaxWidth: 28,
        itemStyle: { color: props.color, borderRadius: [4, 4, 0, 0] },
      },
    ],
  };
});
</script>

<style scoped lang="scss">
.bar-chart {
  width: 100%;
}
</style>
