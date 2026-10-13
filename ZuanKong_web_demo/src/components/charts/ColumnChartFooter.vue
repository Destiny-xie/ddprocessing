<template>
  <g class="column-footer">
    <!-- 左：钻孔弯曲度测量结果表 -->
    <FooterDataTable
      title="钻孔弯曲度测量结果表"
      :x="deviationX"
      :y="deviationTitleY"
      :width="deviationWidth"
      :col-widths="deviationColWidths"
      :headers="['测量次序', '孔深(m)', '孔斜(°)', '方位(°)']"
      :rows="deviationTableRows"
    />

    <!-- 中：钻孔孔深测量结果表 -->
    <FooterDataTable
      title="钻孔孔深测量结果表"
      :x="depthX"
      :y="depthTitleY"
      :width="depthWidth"
      :col-widths="depthColWidths"
      :headers="['测量次序', '记录孔深(m)', '校测孔深(m)', '误差值(m)']"
      :rows="depthTableRows"
    />

    <!-- 右：工程图签 -->
    <TitleBlock :x="titleX" :y="titleY" :width="titleWidth" :height="titleHeight" :data="titleData" />
  </g>
</template>

<script setup lang="ts">
import { computed } from "vue";
import FooterDataTable from "./FooterDataTable.vue";
import TitleBlock, { type TitleBlockData } from "./TitleBlock.vue";
import { FOOTER_TYPOGRAPHY } from "./columnFooterConfig";

interface DeviationRecord {
  sequence: number;
  depth: number;
  inclination: number;
  azimuth: number;
}
interface DepthCheckRecord {
  sequence: number;
  recordedDepth: number;
  measuredDepth: number;
  error: number;
}

const props = defineProps<{
  /** 页面总宽 */
  pageWidth: number;
  /** 页面总高（footer 底部） */
  pageHeight: number;
  deviation: DeviationRecord[];
  depthCheck: DepthCheckRecord[];
  titleData: TitleBlockData;
}>();

// ---- 布局锚定：左表靠左、中表居中、图签靠右，底部向上定位 ----
const PAGE_MARGIN = 20;
const BOTTOM_MARGIN = 16;

// 三模块尺寸（页面坐标，不随孔深缩放）
const deviationWidth = 300;
const depthWidth = 340;
const titleWidth = 300;
// 图签实际高度（与 TitleBlock 内部一致：单位行 28 + 图名行 30 + 6 责任栏 × 20）
const titleHeight = 28 + 30 + 6 * 20;

const deviationTableHeight = FOOTER_TYPOGRAPHY.tableTitle + 16 + 16 + props.deviation.length * 14;
const depthTableHeight = FOOTER_TYPOGRAPHY.tableTitle + 16 + 16 + props.depthCheck.length * 14;

// 左表：pageLeft + margin
const deviationX = PAGE_MARGIN;
const deviationTitleY = props.pageHeight - BOTTOM_MARGIN - deviationTableHeight + 8;

// 中表：pageCenter - width/2
const depthX = props.pageWidth / 2 - depthWidth / 2;
const depthTitleY = props.pageHeight - BOTTOM_MARGIN - depthTableHeight + 8;

// 图签：pageRight - margin - width，底部对齐（高度按实际内容）
const titleX = props.pageWidth - PAGE_MARGIN - titleWidth;
const titleY = props.pageHeight - BOTTOM_MARGIN - titleHeight;

const deviationColWidths = [70, 90, 70, 70];
const depthColWidths = [80, 90, 90, 80];

const deviationTableRows = computed(() =>
  props.deviation.map((r) => [String(r.sequence), r.depth.toFixed(2), r.inclination.toFixed(2), r.azimuth.toFixed(1)])
);
const depthTableRows = computed(() =>
  props.depthCheck.map((r) => [
    String(r.sequence),
    r.recordedDepth.toFixed(2),
    r.measuredDepth.toFixed(2),
    r.error.toFixed(2),
  ])
);
</script>
