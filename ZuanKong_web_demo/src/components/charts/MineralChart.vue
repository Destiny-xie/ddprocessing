<template>
  <VChart class="mineral-chart" :option="option" autoresize />
</template>

<script setup lang="ts">
import { computed } from "vue";
import { use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { LineChart } from "echarts/charts";
import {
  GridComponent,
  MarkAreaComponent,
  MarkLineComponent,
  TooltipComponent,
} from "echarts/components";
import type { ComposeOption } from "echarts/core";
import type { LineSeriesOption } from "echarts/charts";
import type {
  GridComponentOption,
  MarkAreaComponentOption,
  MarkLineComponentOption,
  TooltipComponentOption,
} from "echarts/components";
import VChart from "vue-echarts";
import type { MineralSegment, GradePoint } from "@/mock/mineralData";

use([CanvasRenderer, LineChart, GridComponent, MarkAreaComponent, MarkLineComponent, TooltipComponent]);

type ChartOption = ComposeOption<
  | LineSeriesOption
  | GridComponentOption
  | MarkAreaComponentOption
  | MarkLineComponentOption
  | TooltipComponentOption
>;

const props = defineProps<{
  points: GradePoint[];
  segments: MineralSegment[];
  boundaryGrade: number;
  maxDepth: number;
}>();

function resolveCssVar(name: string, fallback: string) {
  if (typeof document === "undefined") return fallback;
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

const option = computed<ChartOption>(() => {
  const textTertiary = resolveCssVar("--text-tertiary", "#98a2b3");
  const borderMuted = resolveCssVar("--border-muted", "#f2f4f7");
  const primary = resolveCssVar("--color-primary", "#2f6bff");
  const warning = resolveCssVar("--color-warning", "#f59e0b");
  const success = resolveCssVar("--color-success", "#10b981");

  return {
    animation: false,
    grid: { top: 16, right: 32, bottom: 40, left: 48 },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "line" },
      formatter: (params: any) => {
        const p = Array.isArray(params) ? params[0] : params;
        if (!p) return "";
        const idx = p.dataIndex;
        const pt = props.points[idx];
        if (!pt) return "";
        return `深度 ${pt.depth.toFixed(1)} m<br/>Au ${pt.au.toFixed(2)} g/t<br/>${pt.host}`;
      },
    },
    xAxis: {
      type: "value",
      name: "Au (g/t)",
      min: 0,
      nameTextStyle: { color: textTertiary, fontSize: 11, align: "center", padding: [6, 0, 0, 0] },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: textTertiary, fontSize: 10 },
      splitLine: { lineStyle: { color: borderMuted, type: "dashed" } },
    },
    yAxis: {
      type: "value",
      name: "深度 (m)",
      inverse: true,
      min: 0,
      max: props.maxDepth,
      nameTextStyle: { color: textTertiary, fontSize: 11 },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: textTertiary, fontSize: 10 },
      splitLine: { lineStyle: { color: borderMuted, type: "dashed" } },
    },
    series: [
      {
        type: "line",
        name: "Au",
        data: props.points.map((p) => [p.au, p.depth]),
        symbol: "none",
        lineStyle: { width: 2, color: primary },
        areaStyle: { color: "rgba(47,107,255,0.08)" },
        markLine: {
          silent: true,
          symbol: "none",
          lineStyle: { type: "dashed", color: warning, width: 2 },
          label: {
            show: true,
            position: "insideEndTop",
            color: warning,
            fontSize: 10,
            formatter: `边界 ${props.boundaryGrade} g/t`,
          },
          data: [{ xAxis: props.boundaryGrade }],
        },
        markArea: {
          silent: true,
          itemStyle: { color: "rgba(16,185,129,0.14)" },
          label: {
            show: true,
            position: "inside",
            color: "#047857",
            fontSize: 9,
          },
          data: props.segments.map((s) => [
            { yAxis: s.from, xAxis: 0, name: `S${s.id} ${s.avgAu}g/t` },
            { yAxis: s.to, xAxis: "max" },
          ]),
        },
        markPoint: {
          symbol: "pin",
          symbolSize: 34,
          itemStyle: { color: success },
          label: { color: "#fff", fontSize: 8 },
          data: props.segments.map((s) => ({
            name: `S${s.id}`,
            coord: [s.peakAu, (s.from + s.to) / 2],
            value: `${s.peakAu.toFixed(1)}`,
          })),
        },
      },
    ],
  };
});
</script>

<style scoped lang="scss">
.mineral-chart {
  width: 100%;
  height: 420px;
}
</style>
