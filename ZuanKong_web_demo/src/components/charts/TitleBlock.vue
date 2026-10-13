<template>
  <g class="title-block">
    <!-- 图签外框（高度由内容自适应，底部闭合无多余空白） -->
    <rect
      :x="x"
      :y="y"
      :width="width"
      :height="totalHeight"
      fill="#ffffff"
      :stroke="'#000'"
      :stroke-width="lineWidth.titleBlockOuter"
    />

    <!-- 单元名称（跨整行） -->
    <text
      :x="x + width / 2"
      :y="y + rowH0 / 2 + orgFontSize * 0.35"
      text-anchor="middle"
      :font-size="orgFontSize"
      font-weight="700"
      fill="#000"
    >{{ data.organization }}</text>
    <line :x1="x" :x2="x + width" :y1="y + rowH0" :y2="y + rowH0" :stroke="'#000'" :stroke-width="lineWidth.cellDivider" />

    <!-- 图名（跨整行） -->
    <text
      :x="x + width / 2"
      :y="y + rowH0 + rowH1 / 2 + nameFontSize * 0.35"
      text-anchor="middle"
      :font-size="nameFontSize"
      font-weight="600"
      fill="#000"
    >{{ data.drawingName }}</text>
    <line :x1="x" :x2="x + width" :y1="y + rowH0 + rowH1" :y2="y + rowH0 + rowH1" :stroke="'#000'" :stroke-width="lineWidth.cellDivider" />

    <!-- 责任栏网格（4 列：字段名/姓名/字段名/值） -->
    <g v-for="(row, ri) in gridRows" :key="'g' + ri">
      <!-- 每行之间的横线（含最后一行底边，保证底部闭合） -->
      <line
        :x1="x"
        :x2="x + width"
        :y1="gridTop + (ri + 1) * gridRowH"
        :y2="gridTop + (ri + 1) * gridRowH"
        :stroke="'#000'"
        :stroke-width="lineWidth.cellDivider"
      />
      <g v-for="(cell, ci) in row" :key="'c' + ri + ci">
        <rect
          v-if="cell.isLabel"
          :x="x + colX(ci)"
          :y="gridTop + ri * gridRowH"
          :width="colW(ci)"
          :height="gridRowH"
          fill="#ffffff"
          :stroke="'#000'"
          :stroke-width="lineWidth.cellDivider"
        />
        <text
          :x="x + colX(ci) + (cell.isLabel ? colW(ci) / 2 : 4)"
          :y="gridTop + ri * gridRowH + gridRowH / 2 + (cell.isLabel ? labelFontSize : valueFontSize) * 0.35"
          :text-anchor="cell.isLabel ? 'middle' : 'start'"
          :font-size="cell.isLabel ? labelFontSize : valueFontSize"
          :font-weight="cell.isLabel ? '600' : 'normal'"
          fill="#000"
        >{{ cell.text }}</text>
      </g>
    </g>
  </g>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { LINE_WIDTH, FOOTER_TYPOGRAPHY, fitTextToCell } from "./columnFooterConfig";

/** 图签数据（字段空值保留格子不显示内容） */
export interface TitleBlockData {
  organization: string;
  drawingName: string;
  preparedBy?: string;
  drawnBy?: string;
  checkedBy?: string;
  technicalLead?: string;
  projectLead?: string;
  organizationLead?: string;
  drawingNo?: string;
  sequenceNo?: string;
  scale?: string;
  date?: string;
  dataSource?: string;
}

const props = defineProps<{
  x: number;
  y: number;
  width: number;
  height: number;
  data: TitleBlockData;
}>();

const typo = FOOTER_TYPOGRAPHY;
const lineWidth = LINE_WIDTH;

// 列宽比例：字段名 / 姓名 / 字段名 / 值
const COL_RATIO = [0.95, 1.25, 0.85, 1.15] as const;
const rowH0 = 28; // 单位行高
const rowH1 = 30; // 图名行高
const gridRowH = 20; // 责任栏行高

const colW = (i: number) => (props.width * COL_RATIO[i]) / COL_RATIO.reduce((a, b) => a + b, 0);
const colX = (i: number) => {
  let s = 0;
  for (let k = 0; k < i; k += 1) s += colW(k);
  return s;
};

const orgFontSize = computed(() =>
  fitTextToCell(props.data.organization, props.width - 8, typo.titleBlockOrg)
);
const nameFontSize = computed(() =>
  fitTextToCell(props.data.drawingName, props.width - 8, typo.titleBlockName)
);
const labelFontSize = typo.titleBlockLabel;
const valueFontSize = typo.titleBlockValue;

const gridTop = computed(() => props.y + rowH0 + rowH1);

/** 图签实际总高 = 单位行 + 图名行 + 全部责任栏行（底部紧凑闭合，无多余空白） */
const totalHeight = computed(() => rowH0 + rowH1 + gridRows.value.length * gridRowH);

interface GridCell {
  text: string;
  isLabel: boolean;
}

const gridRows = computed<GridCell[][]>(() => {
  const rows: [string, string | undefined, string, string | undefined][] = [
    ["拟  编", props.data.preparedBy, "图号", props.data.drawingNo],
    ["制  图", props.data.drawnBy, "顺序号", props.data.sequenceNo],
    ["审  核", props.data.checkedBy, "比例尺", props.data.scale],
    ["技术负责", props.data.technicalLead, "日期", props.data.date],
    ["项目负责", props.data.projectLead, "资料来源", props.data.dataSource],
    ["单位负责人", props.data.organizationLead, "", ""],
  ];
  return rows.map(([l1, v1, l2, v2]) => [
    { text: l1, isLabel: true },
    { text: v1 ?? "", isLabel: false },
    // 空 label 不画格（避免“资料来源”下方多余空格）
    { text: l2, isLabel: !!l2 },
    { text: v2 ?? "", isLabel: false },
  ]);
});

defineExpose({ colW, colX, gridRowH });
</script>
