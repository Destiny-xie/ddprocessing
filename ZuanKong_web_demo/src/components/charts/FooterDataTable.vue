<template>
  <g class="footer-table">
    <!-- 标题：独立于表格上方 -->
    <text
      :x="x"
      :y="y"
      font-weight="700"
      :font-size="typo.tableTitle"
      fill="#000"
    >{{ title }}</text>

    <!-- 表格外框（略粗） -->
    <rect
      :x="x"
      :y="tableY"
      :width="totalWidth"
      :height="totalHeight"
      fill="#ffffff"
      :stroke="'#111'"
      :stroke-width="lineWidth.tableOuter"
    />

    <!-- 表头行下网格线 -->
    <line
      :x1="x"
      :x2="x + totalWidth"
      :y1="tableY + rowHeight.header"
      :y2="tableY + rowHeight.header"
      :stroke="'#111'"
      :stroke-width="lineWidth.tableOuter"
    />

    <!-- 表头：无填充色 -->
    <text
      v-for="(h, i) in headers"
      :key="'h' + i"
      :x="cellCenterX(i)"
      :y="tableY + rowHeight.header / 2 + typo.tableHeader * 0.35"
      text-anchor="middle"
      :font-size="typo.tableHeader"
      font-weight="600"
      fill="#000"
    >{{ h }}</text>

    <!-- 垂直网格线 -->
    <line
      v-for="i in colWidths.length - 1"
      :key="'v' + i"
      :x1="colX(i)"
      :x2="colX(i)"
      :y1="tableY"
      :y2="tableY + totalHeight"
      :stroke="'#111'"
      :stroke-width="lineWidth.tableInner"
    />

    <!-- 数据行 -->
    <template v-for="(row, ri) in rows" :key="'r' + ri">
      <line
        v-if="ri < rows.length - 1"
        :x1="x"
        :x2="x + totalWidth"
        :y1="dataY(ri) + rowHeight.data"
        :y2="dataY(ri) + rowHeight.data"
        :stroke="'#111'"
        :stroke-width="lineWidth.tableInner"
      />
      <text
        v-for="(cell, ci) in row"
        :key="'c' + ri + ci"
        :x="cellCenterX(ci)"
        :y="dataY(ri) + rowHeight.data / 2 + typo.tableBody * 0.35"
        text-anchor="middle"
        :font-size="typo.tableBody"
        fill="#000"
      >{{ cell }}</text>
    </template>
  </g>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { LINE_WIDTH, FOOTER_TYPOGRAPHY, ROW_HEIGHT } from "./columnFooterConfig";

const props = defineProps<{
  title: string;
  x: number;
  y: number; // 标题基线
  width: number;
  colWidths: number[];
  headers: string[];
  rows: (string | number)[][];
}>();

const typo = FOOTER_TYPOGRAPHY;
const lineWidth = LINE_WIDTH;
const rowHeight = ROW_HEIGHT;

const tableY = computed(() => props.y + 12);
const totalWidth = computed(() => props.colWidths.reduce((a, b) => a + b, 0));
const totalHeight = computed(() => rowHeight.header + rowHeight.data * props.rows.length);

const colX = (i: number) => {
  let s = props.x;
  for (let k = 0; k < i; k += 1) s += props.colWidths[k];
  return s;
};
const cellCenterX = (ci: number) => colX(ci) + props.colWidths[ci] / 2;
const dataY = (ri: number) => tableY.value + rowHeight.header + ri * rowHeight.data;
</script>
