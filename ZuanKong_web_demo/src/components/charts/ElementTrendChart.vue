<template>
  <div class="element-trend">
    <div class="element-trend__controls">
      <span class="element-trend__label">元素：</span>
      <el-select v-model="selectedElement" size="small" style="width: 120px">
        <el-option v-for="e in ELEMENTS" :key="e.key" :label="e.label" :value="e.key" />
      </el-select>
      <span class="element-trend__hint">按孔段统计的元素含量折线（离散数据连线）</span>
    </div>
    <VChart class="element-trend__chart" :option="option" autoresize :style="{ height: `${height}px` }" />
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { LineChart } from "echarts/charts";
import { GridComponent, TooltipComponent } from "echarts/components";
import type { ComposeOption } from "echarts/core";
import type { LineSeriesOption } from "echarts/charts";
import type { GridComponentOption, TooltipComponentOption } from "echarts/components";
import VChart from "vue-echarts";
import { ELEMENTS, samplingRows, type ElementKey } from "@/mock/drillData";

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent]);

type ChartOption = ComposeOption<
  LineSeriesOption | GridComponentOption | TooltipComponentOption
>;

const props = withDefaults(
  defineProps<{
    holeCode: string;
    height?: number;
  }>(),
  {
    height: 300,
  }
);

const selectedElement = ref<ElementKey>("Au");

// 元素配色
const COLOR: Record<ElementKey, string> = {
  Au: "#d97706",
  Cu: "#b45309",
  Pb: "#64748b",
  Zn: "#2563eb",
  CaF2: "#7c3aed",
};

/** 当前钻孔的采样行（按孔段排序） */
const holeSamples = computed(() =>
  samplingRows
    .filter((r) => r.钻孔编号 === props.holeCode)
    .sort((a, b) => a.孔段起始 - b.孔段起始)
);

const option = computed<ChartOption>(() => {
  const textTertiary = "#98a2b3";
  const borderMuted = "#f2f4f7";
  const samples = holeSamples.value;

  // 横轴：孔段（用孔段起始深度作为标签，稀疏显示）
  const labels = samples.map((s) => `${s.孔段起始}`);
  const labelStep = Math.max(1, Math.ceil(labels.length / 12));

  const el = selectedElement.value;
  const meta = ELEMENTS.find((e) => e.key === el)!;

  const series: LineSeriesOption[] = [
    {
      name: meta.label,
      type: "line",
      data: samples.map((s) => s[el]),
      smooth: true,
      symbol: "none",
      lineStyle: { width: 2, color: COLOR[el] },
      itemStyle: { color: COLOR[el] },
      areaStyle: {
        color: {
          type: "linear",
          x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: COLOR[el] + "40" },
            { offset: 1, color: COLOR[el] + "05" },
          ],
        },
      },
    },
  ];

  return {
    animation: false,
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "cross" },
      formatter: (params: any) => {
        const list = Array.isArray(params) ? params : [params];
        const first = list[0];
        const s = samples[first.dataIndex];
        if (!s) return "";
        const head = `孔段 ${s.孔段起始}–${s.孔段终止} m<br/>`;
        const rows = list
          .map((p: any) => `<span style="color:${p.color}">●</span> ${p.seriesName}：${Number(p.value).toFixed(3)} g/t`)
          .join("<br/>");
        return head + rows;
      },
    },
    grid: { top: 16, right: 24, bottom: 28, left: 52 },
    xAxis: {
      type: "category",
      data: labels,
      name: "孔段 (m)",
      nameTextStyle: { color: textTertiary, fontSize: 11 },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: textTertiary, fontSize: 10, interval: labelStep - 1 },
    },
    yAxis: {
      type: "value",
      name: meta.label,
      nameTextStyle: { color: textTertiary, fontSize: 11 },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: textTertiary, fontSize: 10 },
      splitLine: { lineStyle: { color: borderMuted, type: "dashed" } },
    },
    series,
  };
});
</script>

<style scoped lang="scss">
.element-trend {
  width: 100%;
}

.element-trend__controls {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin-bottom: 10px;
}

.element-trend__label {
  font-size: 12px;
  font-weight: 500;
  color: var(--text-secondary);
  white-space: nowrap;
}

.element-trend__hint {
  margin-left: auto;
  font-size: 11px;
  color: var(--text-tertiary);
}

.element-trend__chart {
  width: 100%;
}
</style>
