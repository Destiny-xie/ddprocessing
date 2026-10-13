<template>
  <div class="workbench-scatter-chart">
    <VChart class="workbench-scatter-chart__canvas" :option="chartOption" autoresize />
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { ScatterChart } from "echarts/charts";
import {
  DataZoomComponent,
  GridComponent,
  LegendComponent,
  ToolboxComponent,
} from "echarts/components";
import type { ComposeOption } from "echarts/core";
import type { ScatterSeriesOption } from "echarts/charts";
import type {
  DataZoomComponentOption,
  GridComponentOption,
  LegendComponentOption,
  ToolboxComponentOption,
} from "echarts/components";
import VChart from "vue-echarts";
import type { WorkbenchScatterSeries } from "../types";

use([
  CanvasRenderer,
  ScatterChart,
  GridComponent,
  LegendComponent,
  ToolboxComponent,
  DataZoomComponent,
]);

type ChartOption = ComposeOption<
  | ScatterSeriesOption
  | GridComponentOption
  | LegendComponentOption
  | ToolboxComponentOption
  | DataZoomComponentOption
>;

const props = defineProps<{
  xLabel: string;
  yLabel: string;
  xMin: number;
  xMax: number;
  yMin: number;
  yMax: number;
  series: WorkbenchScatterSeries[];
}>();

function resolveCssVar(name: string, fallback: string) {
  if (typeof document === "undefined") return fallback;
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

const chartOption = computed<ChartOption>(() => {
  const textTertiary = resolveCssVar("--text-tertiary", "#98a2b3");
  const borderMuted = resolveCssVar("--border-muted", "#f2f4f7");
  const primaryColor = resolveCssVar("--color-primary", "#2f6bff");
  const warningColor = resolveCssVar("--color-warning", "#f59e0b");
  const defaultColors = [primaryColor, warningColor];

  const scatterSeries: ScatterSeriesOption[] = props.series.map((item, index) => {
    const color = item.color ?? defaultColors[index % defaultColors.length];
    return {
      name: item.name,
      type: "scatter",
      symbol: item.symbol ?? "circle",
      symbolSize: item.symbol === "triangle" ? 5 : 4,
      data: item.points.map((point) => [point.lng, point.lat]),
      itemStyle: { color, opacity: 0.85 },
    };
  });

  return {
    animation: false,
    grid: { top: 36, right: 24, bottom: 48, left: 64 },
    legend: {
      show: true,
      top: 0,
      left: 0,
      textStyle: { color: textTertiary, fontSize: 12 },
      itemWidth: 10,
      itemHeight: 10,
    },
    toolbox: {
      right: 0,
      top: 0,
      feature: {
        dataZoom: { yAxisIndex: "none" },
        restore: {},
        saveAsImage: {},
      },
      iconStyle: { borderColor: textTertiary },
    },
    dataZoom: [
      { type: "inside", xAxisIndex: 0, yAxisIndex: 0 },
      { type: "inside", xAxisIndex: 0, yAxisIndex: 0, orient: "vertical" },
    ],
    xAxis: {
      type: "value",
      min: props.xMin,
      max: props.xMax,
      name: props.xLabel,
      nameLocation: "middle",
      nameGap: 28,
      nameTextStyle: { color: textTertiary, fontSize: 11 },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: {
        color: textTertiary,
        fontSize: 10,
        formatter: (value: number) => value.toFixed(3),
      },
      splitLine: { lineStyle: { color: borderMuted, type: "dashed" } },
    },
    yAxis: {
      type: "value",
      min: props.yMin,
      max: props.yMax,
      name: props.yLabel,
      nameTextStyle: { color: textTertiary, fontSize: 11, align: "right", padding: [0, 8, 0, 0] },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: {
        color: textTertiary,
        fontSize: 10,
        formatter: (value: number) => value.toFixed(3),
      },
      splitLine: { lineStyle: { color: borderMuted, type: "dashed" } },
    },
    series: scatterSeries,
  };
});
</script>

<style scoped lang="scss">
.workbench-scatter-chart__canvas {
  width: 100%;
  height: 360px;
}
</style>
