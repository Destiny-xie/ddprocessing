<template>
  <div class="workbench-line-chart">
    <VChart class="workbench-line-chart__canvas" :option="chartOption" autoresize />
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { LineChart } from "echarts/charts";
import { GridComponent, LegendComponent, MarkLineComponent } from "echarts/components";
import type { ComposeOption } from "echarts/core";
import type { LineSeriesOption } from "echarts/charts";
import type { GridComponentOption, LegendComponentOption } from "echarts/components";
import VChart from "vue-echarts";
import type { WorkbenchChartPoint, WorkbenchComparisonSeries } from "../types";

use([CanvasRenderer, LineChart, GridComponent, LegendComponent, MarkLineComponent]);

type ChartOption = ComposeOption<LineSeriesOption | GridComponentOption | LegendComponentOption>;

const props = defineProps<{
  unit: string;
  yMin: number;
  yMax: number;
  yStep: number;
  points?: WorkbenchChartPoint[];
  baseValue?: number;
  legend?: string;
  series?: WorkbenchComparisonSeries[];
}>();

function resolveCssVar(name: string, fallback: string) {
  if (typeof document === "undefined") return fallback;
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

function buildXLabelInterval(count: number) {
  if (count <= 1) return 0;
  const step = Math.max(1, Math.round((count - 1) / 6));
  return step - 1;
}

const chartOption = computed<ChartOption>(() => {
  const textTertiary = resolveCssVar("--text-tertiary", "#98a2b3");
  const borderMuted = resolveCssVar("--border-muted", "#f2f4f7");
  const primaryColor = resolveCssVar("--color-primary", "#2f6bff");
  const primaryHover = resolveCssVar("--color-primary-hover", "#4b84ff");
  const baselineColor = resolveCssVar("--color-warning", "#f59e0b");
  const defaultColors = [primaryColor, primaryHover];
  const isComparison = (props.series?.length ?? 0) > 0;

  const xLabels = isComparison
    ? (props.series![0].points.map((point) => point.time) ?? [])
    : (props.points?.map((point) => point.time) ?? []);

  const lineSeries: LineSeriesOption[] = isComparison
    ? props.series!.map((item, index) => {
        const color = item.color ?? defaultColors[index % defaultColors.length];
        return {
          name: item.name,
          type: "line",
          data: item.points.map((point) => point.value),
          symbol: "none",
          lineStyle: {
            type: item.style === "dashed" ? "dashed" : "solid",
            width: 2.5,
            color,
          },
          itemStyle: { color },
        };
      })
    : [
        {
          name: "__data__",
          type: "line",
          data: props.points?.map((point) => point.value) ?? [],
          symbol: "none",
          lineStyle: { width: 2.5, color: primaryColor },
          itemStyle: { color: primaryColor },
          markLine: {
            silent: true,
            symbol: "none",
            lineStyle: {
              type: "dashed",
              color: baselineColor,
              width: 2,
            },
            data: [{ yAxis: props.baseValue }],
          },
        },
      ];

  const legend: LegendComponentOption | undefined = isComparison
    ? {
        show: true,
        top: 0,
        right: 0,
        textStyle: { color: textTertiary, fontSize: 12 },
        itemWidth: 24,
        itemHeight: 2,
        data: props.series!.map((item, index) => ({
          name: item.name,
          icon: "rect",
          itemStyle: {
            color: item.color ?? defaultColors[index % defaultColors.length],
            borderType: item.style === "dashed" ? "dashed" : "solid",
          },
        })),
      }
    : props.legend
      ? {
          show: true,
          top: 0,
          right: 0,
          textStyle: { color: textTertiary, fontSize: 12 },
          itemWidth: 24,
          itemHeight: 2,
          data: [
            {
              name: props.legend,
              icon: "rect",
              itemStyle: { color: baselineColor, borderType: "dashed" },
            },
          ],
        }
      : undefined;

  return {
    animation: false,
    grid: { top: 32, right: 20, bottom: 32, left: 56 },
    legend,
    xAxis: {
      type: "category",
      data: xLabels,
      boundaryGap: false,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: {
        color: textTertiary,
        fontSize: 11,
        interval: buildXLabelInterval(xLabels.length),
      },
    },
    yAxis: {
      type: "value",
      min: props.yMin,
      max: props.yMax,
      interval: props.yStep,
      name: props.unit,
      nameTextStyle: {
        color: textTertiary,
        fontSize: 11,
        align: "right",
        padding: [0, 8, 0, 0],
      },
      axisLabel: {
        color: textTertiary,
        fontSize: 10,
        formatter: (value: number) => value.toLocaleString(),
      },
      splitLine: {
        lineStyle: { color: borderMuted, type: "dashed" },
      },
    },
    series: lineSeries,
  };
});
</script>

<style scoped lang="scss">
.workbench-line-chart__canvas {
  width: 100%;
  height: 280px;
}
</style>
