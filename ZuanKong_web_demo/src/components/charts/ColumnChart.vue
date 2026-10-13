<template>
  <div class="column-chart">
    <div class="column-chart__toolbar">
      <div class="column-chart__toolbar-left">
        <span class="column-chart__hole">
          钻孔 <b>{{ holeCode }}</b> · 孔深 {{ depth }}m · 比例尺 1:200
        </span>
      </div>
      <div class="column-chart__toolbar-right">
        <el-button size="small" @click="exportPng()">
          <el-icon class="column-chart__btn-icon"><Picture /></el-icon>
          导出 PNG
        </el-button>
        <el-button size="small" type="primary" @click="exportPdf()">
          <el-icon class="column-chart__btn-icon"><Document /></el-icon>
          导出 PDF
        </el-button>
      </div>
    </div>

    <div class="column-chart__scroll">
      <svg
        ref="svgEl"
        class="column-chart__svg"
        :width="layout.W"
        :height="layout.totalH"
        :viewBox="`0 0 ${layout.W} ${layout.totalH}`"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          <pattern
            v-for="p in patternDefs"
            :key="p.id"
            :id="p.id"
            :width="p.size"
            :height="p.size"
            patternUnits="userSpaceOnUse"
          >
            <svg
              :width="p.size"
              :height="p.size"
              viewBox="0 -1 1 1"
              preserveAspectRatio="none"
            >
              <g v-html="p.svgContent" />
            </svg>
          </pattern>

          <pattern id="bh-open" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="6" stroke="#999" stroke-width="0.5" />
          </pattern>
          <pattern id="bh-sealed" patternUnits="userSpaceOnUse" width="4" height="4" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="4" stroke="#777" stroke-width="0.6" />
            <line x1="0" y1="4" x2="4" y2="0" stroke="#777" stroke-width="0.6" />
          </pattern>
          <pattern id="bh-casing" patternUnits="userSpaceOnUse" width="5" height="5">
            <line x1="2.5" y1="0" x2="2.5" y2="5" stroke="#888" stroke-width="0.7" />
          </pattern>
        </defs>

        <rect :width="layout.W" :height="layout.totalH" fill="#ffffff" />

        <!-- ═══ 页眉：图名居中 + 左/中/右固定区域 ═══ -->
        <g font-family="'Inter','PingFang SC','Microsoft YaHei UI',sans-serif">
          <rect y="0" :width="layout.W" :height="H.HEADER_HEIGHT" fill="#ffffff" :stroke="'#000'" :stroke-width="LINE.outerBorder" />
          <!-- 主图名（居中，单行，超长缩小字号） -->
          <text
            :x="layout.W / 2"
            :y="H.HEADER.titleY"
            text-anchor="middle"
            :font-size="titleFontSize"
            font-weight="700"
            fill="#000"
          >《{{ MINE_NAME }} {{ holeCode }} 钻孔柱状图》</text>
          <line :x1="layout.W / 2 - 200" :x2="layout.W / 2 + 200" :y1="H.HEADER.underlineY" :y2="H.HEADER.underlineY" stroke="#000" stroke-width="1" />

          <!-- 左侧：开/终孔日期、终孔深度（固定三行） -->
          <g :font-size="FONT.headerField" fill="#000">
            <text :x="H.HEADER.leftX" :y="H.HEADER.line1Y">开孔日期：{{ holeMeta.openDate }}</text>
            <text :x="H.HEADER.leftX" :y="H.HEADER.line2Y">终孔日期：{{ holeMeta.closeDate }}</text>
            <text :x="H.HEADER.leftX" :y="H.HEADER.line3Y">终孔深度：{{ depth }} m</text>
          </g>

          <!-- 中间：勘查线号、孔号 -->
          <g :font-size="FONT.headerField" fill="#000" text-anchor="middle">
            <text :x="layout.W / 2" :y="H.HEADER.line1Y">勘查线号：{{ holeMeta.line }}</text>
            <text :x="layout.W / 2" :y="H.HEADER.line2Y">孔号：{{ holeCode }}</text>
          </g>

          <!-- 右侧：坐标/倾角/方位（固定三行，每行一行，不互相侵占） -->
          <g :font-size="FONT.headerField" fill="#000" text-anchor="end">
            <text :x="layout.W - H.HEADER.rightXPad" :y="H.HEADER.line1Y">X={{ holeMeta.x }}</text>
            <text :x="layout.W - H.HEADER.rightXPad" :y="H.HEADER.line2Y">Y={{ holeMeta.y }}</text>
            <text :x="layout.W - H.HEADER.rightXPad" :y="H.HEADER.line3Y">H={{ holeMeta.z }}　倾角 {{ holeMeta.dip }}°　方位 {{ holeMeta.azimuth }}°</text>
          </g>
        </g>

        <!-- ═══ 双层复合表头（严格网格，共用列边界） ═══ -->
        <g>
          <rect :y="H.HEADER_END" :height="H.TABLE_HEADER_HEIGHT" :width="layout.W" fill="#ffffff" :stroke="'#000'" :stroke-width="LINE.majorLine" />
          <line :y1="H.HEADER_END + H.ROW1_H" :y2="H.HEADER_END + H.ROW1_H" :x1="0" :x2="layout.W" :stroke="'#000'" :stroke-width="LINE.majorLine" />

          <!-- 一级表头 -->
          <g :font-size="FONT.tableHead1" font-weight="600" fill="#000" text-anchor="middle">
            <text :x="cellX(L.depth) + L.depth.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 + 3.5">孔深(m)</text>
            <text :x="cellX(L.layerNo) + L.layerNo.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 + 3.5">层位</text>
            <text :x="cellX(L.layer) + L.layer.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 + 3.5">分层情况</text>
            <text :x="cellX(L.litho) + L.litho.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 - 4">柱状图</text>
            <text :x="cellX(L.litho) + L.litho.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 + 11" font-size="7.5" font-weight="400">比例尺 1:200</text>
            <text :x="cellX(L.code) + L.code.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 + 3.5">岩矿石代号</text>
            <text :x="cellX(L.angle) + L.angle.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 + 3.5">岩心夹角</text>
            <text :x="cellX(L.desc) + L.desc.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 + 3.5">分层地质描述</text>
            <text :x="cellX(L.sample) + L.sample.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 + 3.5">采样情况</text>
            <text :x="cellX(L.ana) + L.ana.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 + 3.5">分析结果</text>
            <text :x="cellX(L.struct) + L.struct.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 - 4">钻孔结构</text>
            <text :x="cellX(L.struct) + L.struct.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 + 11" font-size="7.5" font-weight="400">及封孔</text>
            <text :x="cellX(L.note) + L.note.w / 2" :y="H.HEADER_END + H.ROW1_H / 2 + 3.5">备注</text>
          </g>

          <!-- 二级表头：分层情况子列 -->
          <g :font-size="FONT.tableHead2" fill="#000" text-anchor="middle">
            <text :x="cellX(L.layerSubs.from) + L.layerSubs.from.w / 2" :y="H.HEADER_END + H.ROW1_H + H.ROW2_H / 2 + 3">自(m)</text>
            <text :x="cellX(L.layerSubs.to) + L.layerSubs.to.w / 2" :y="H.HEADER_END + H.ROW1_H + H.ROW2_H / 2 + 3">至(m)</text>
            <text :x="cellX(L.layerSubs.len) + L.layerSubs.len.w / 2" :y="H.HEADER_END + H.ROW1_H + H.ROW2_H / 2 + 3">进尺(m)</text>
            <text :x="cellX(L.layerSubs.core) + L.layerSubs.core.w / 2" :y="H.HEADER_END + H.ROW1_H + H.ROW2_H / 2 + 3">岩矿心长(m)</text>
            <text :x="cellX(L.layerSubs.rec) + L.layerSubs.rec.w / 2" :y="H.HEADER_END + H.ROW1_H + H.ROW2_H / 2 + 3">采取率(%)</text>
            <!-- 采样情况子列 -->
            <text :x="cellX(L.sampleSubs.id) + L.sampleSubs.id.w / 2" :y="H.HEADER_END + H.ROW1_H + H.ROW2_H / 2 + 3">样号</text>
            <text :x="cellX(L.sampleSubs.from) + L.sampleSubs.from.w / 2" :y="H.HEADER_END + H.ROW1_H + H.ROW2_H / 2 + 3">自(m)</text>
            <text :x="cellX(L.sampleSubs.to) + L.sampleSubs.to.w / 2" :y="H.HEADER_END + H.ROW1_H + H.ROW2_H / 2 + 3">至(m)</text>
            <text :x="cellX(L.sampleSubs.len) + L.sampleSubs.len.w / 2" :y="H.HEADER_END + H.ROW1_H + H.ROW2_H / 2 + 3">样长(m)</text>
            <text :x="cellX(L.sampleSubs.rec) + L.sampleSubs.rec.w / 2" :y="H.HEADER_END + H.ROW1_H + H.ROW2_H / 2 + 3">采取率(%)</text>
            <!-- 分析结果元素列 -->
            <text
              v-for="col in L.ana.cols"
              :key="col.key"
              :x="col.x + col.w / 2"
              :y="H.HEADER_END + H.ROW1_H + H.ROW2_H / 2 + 3"
            >{{ col.key }}</text>
          </g>
        </g>

        <!-- 竖向列边界（连续、固定，与正文列完全对齐） -->
        <g :stroke="'#000'" :stroke-width="LINE.innerGrid">
          <!-- 一级表头：仅大类边界（合并单元格之间） -->
          <line v-for="vx in majorGridXs" :key="'mv' + vx" :x1="vx" :x2="vx" :y1="H.HEADER_END" :y2="H.HEADER_END + H.ROW1_H" />
          <!-- 二级表头：子列完整纵线 -->
          <line v-for="vx in subGridXs" :key="'sv' + vx" :x1="vx" :x2="vx" :y1="H.HEADER_END + H.ROW1_H" :y2="H.BODY_TOP" />
          <!-- 深度区竖线（与正文子列对齐） -->
          <line v-for="vx in subGridXs" :key="'dv' + vx" :x1="vx" :x2="vx" :y1="H.BODY_TOP" :y2="H.BODY_TOP + layout.bodyH" />
        </g>

        <!-- ═══ 主数据区：分层横线（严格按真实深度） ═══ -->
        <g :stroke="'#000'" :stroke-width="LINE.majorLine">
          <line v-for="b in layerBoundaries" :key="'lb' + b" :x1="H.DEPTH_LEFT" :x2="layout.W - H.PAD_RIGHT" :y1="depthToY(b)" :y2="depthToY(b)" />
        </g>

        <!-- 深度刻度（左侧深度刻度列内，居中） -->
        <g :font-size="FONT.body" fill="#000" font-family="'JetBrains Mono',Consolas,monospace" text-anchor="middle">
          <g v-for="d in depthTicks" :key="'t' + d">
            <text :x="cellX(L.depth) + L.depth.w / 2" :y="depthToY(d) - 2">{{ d }}</text>
            <line :x1="cellX(L.depth) + L.depth.w - 4" :x2="cellX(L.depth) + L.depth.w" :y1="depthToY(d)" :y2="depthToY(d)" :stroke="'#000'" :stroke-width="LINE.innerGrid" />
          </g>
        </g>

        <!-- ═══ ① 层位（层号，居中） ═══ -->
        <g :font-size="FONT.body" fill="#000" text-anchor="middle">
          <text v-for="(l, i) in layers" :key="'N' + i" :x="cellX(L.layerNo) + L.layerNo.w / 2" :y="midY(l) + 3">{{ i + 1 }}</text>
        </g>

        <!-- ═══ ② 分层情况：自/至/进尺/岩矿心长/采取率（垂直居中） ═══ -->
        <g :font-size="FONT.body" fill="#000" text-anchor="middle">
          <template v-for="(l, i) in layers" :key="'L' + i">
            <text :x="cellX(L.layerSubs.from) + L.layerSubs.from.w / 2" :y="midY(l) + 3">{{ l.from }}</text>
            <text :x="cellX(L.layerSubs.to) + L.layerSubs.to.w / 2" :y="midY(l) + 3">{{ l.to }}</text>
            <text :x="cellX(L.layerSubs.len) + L.layerSubs.len.w / 2" :y="midY(l) + 3">{{ l.length }}</text>
            <text :x="cellX(L.layerSubs.core) + L.layerSubs.core.w / 2" :y="midY(l) + 3">{{ l.coreLen }}</text>
            <text :x="cellX(L.layerSubs.rec) + L.layerSubs.rec.w / 2" :y="midY(l) + 3">{{ l.recovery }}</text>
          </template>
        </g>

        <!-- ═══ ③ 柱状图（纯黑白国标花纹，裁剪在本层矩形内） ═══ -->
        <g>
          <g v-for="(l, i) in layers" :key="'C' + i">
            <rect
              :x="cellX(L.litho) + 4"
              :y="depthToY(l.from)"
              :width="L.litho.w - 8"
              :height="segH(l)"
              :fill="`url(#${patternId(l.code)})`"
              :stroke="'#000'"
              :stroke-width="LINE.innerGrid"
            />
          </g>
        </g>

        <!-- ═══ ④ 岩矿石代号（居中） ═══ -->
        <g :font-size="FONT.lithoCode" font-weight="600" fill="#000" text-anchor="middle">
          <text v-for="(l, i) in layers" :key="'CD' + i" :x="cellX(L.code) + L.code.w / 2" :y="midY(l) + 3.5">{{ l.symbol }}</text>
        </g>

        <!-- ═══ ⑤ 岩心夹角（居中） ═══ -->
        <g :font-size="FONT.angle" fill="#000" text-anchor="middle">
          <text v-for="(l, i) in layers" :key="'AN' + i" :x="cellX(L.angle) + L.angle.w / 2" :y="midY(l) + 3">{{ l.angleRange }}</text>
        </g>

        <!-- ═══ ⑥ 分层地质描述（左对齐，受控换行，限定层内） ═══ -->
        <g :font-size="FONT.desc" fill="#000">
          <g v-for="(l, i) in layers" :key="'D' + i">
            <text
              v-for="(line, li) in descLines(l)"
              :key="li"
              :x="cellX(L.desc) + 4"
              :y="depthToY(l.from) + 11 + li * 10"
            >{{ line }}</text>
          </g>
        </g>

        <!-- ═══ ⑦ 采样情况（样号/自/至/样长/采取率） ═══ -->
        <g :font-size="FONT.body" fill="#000" text-anchor="middle">
          <template v-for="(sp, i) in sampleRows" :key="'S' + i">
            <text :x="cellX(L.sampleSubs.id) + L.sampleSubs.id.w / 2" :y="midY(sp) + 3" font-weight="600">{{ sp.id }}</text>
            <text :x="cellX(L.sampleSubs.from) + L.sampleSubs.from.w / 2" :y="midY(sp) + 3">{{ sp.from }}</text>
            <text :x="cellX(L.sampleSubs.to) + L.sampleSubs.to.w / 2" :y="midY(sp) + 3">{{ sp.to }}</text>
            <text :x="cellX(L.sampleSubs.len) + L.sampleSubs.len.w / 2" :y="midY(sp) + 3">{{ sp.len }}</text>
            <text :x="cellX(L.sampleSubs.rec) + L.sampleSubs.rec.w / 2" :y="midY(sp) + 3">{{ sp.recovery }}</text>
          </template>
        </g>

        <!-- ═══ ⑧ 分析结果（元素品位，垂直居中） ═══ -->
        <g :font-size="FONT.body" fill="#000" text-anchor="middle">
          <template v-for="(l, i) in layers" :key="'A' + i">
            <text
              v-for="col in L.ana.cols"
              :key="col.key"
              :x="col.x + col.w / 2"
              :y="midY(l) + 3"
            >{{ l.grades[col.key] }}</text>
          </template>
        </g>

        <!-- ═══ ⑨ 钻孔结构及封孔（数据驱动，独立 renderer） ═══ -->
        <g>
          <path
            :d="structurePath"
            :fill="`url(#${structureFillId})`"
            :stroke="'#000'"
            :stroke-width="LINE.majorLine"
          />
          <g v-for="seg in structureRender" :key="'φ' + seg.y1 + seg.diameter">
            <text
              v-if="seg.showDiameterLabel"
              :x="cellX(L.struct) + L.struct.w / 2 - seg.width / 2 - 4"
              :y="Math.max(seg.y1 + 9, H.BODY_TOP + 4)"
              text-anchor="end"
              :font-size="FONT.angle"
              fill="#000"
            >φ{{ seg.diameter }}</text>
          </g>
          <g v-for="seg in structureRender" :key="'dep' + seg.y1 + seg.diameter">
            <text
              v-if="seg.fromDepth > 0"
              :x="cellX(L.struct) + L.struct.w / 2 + seg.width / 2 + 3"
              :y="seg.y1 - 2"
              text-anchor="start"
              :font-size="FONT.angle"
              fill="#000"
            >{{ seg.fromDepth }}m</text>
          </g>
        </g>

        <!-- ═══ ⑩ 备注 ═══ -->
        <g :font-size="FONT.angle" fill="#000">
          <text :x="cellX(L.note) + 3" :y="H.BODY_TOP + 14">未封孔</text>
        </g>

        <!-- ═══ 底部：弯曲度 / 孔深 / 工程图签（页面坐标） ═══ -->
        <ColumnChartFooter
          :page-width="layout.W"
          :page-height="layout.totalH"
          :deviation="deviationRecords"
          :depth-check="depthCheckRecords"
          :title-data="titleBlockData"
        />
      </svg>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { Document, Picture } from "@element-plus/icons-vue";
import { jsPDF } from "jspdf";
import {
  ELEMENTS,
  LITHOLOGIES,
  boreholeSummaries,
  lithoByCode,
  lithologyAt,
  samplingRows,
  morphologyRows,
  type ColumnSegment,
} from "@/mock/drillData";
import { downloadSvgAsPng, svgToPngDataUrl } from "@/composables/useExport";
import { LITHO_PATTERNS } from "@/mock/lithoPatterns";
import {
  DEFAULT_STRUCTURE,
  computeRenderSegments,
  buildOutlinePath,
  patternIdForType,
  depthToY as depthToYFn,
  type BoreholeStructure,
} from "./boreholeStructure";
import ColumnChartFooter from "./ColumnChartFooter.vue";
import type { TitleBlockData } from "./TitleBlock.vue";
import {
  LINE,
  FONT,
  HEADER_HEIGHT,
  HEADER,
  ROW1_H,
  ROW2_H,
  TABLE_HEADER_HEIGHT,
  PX_PER_M,
  BODY_TOP,
  buildColumnLayout,
  fitTextToWidth,
  wrapText,
  FOOTER_GAP,
  FOOTER_HEIGHT,
} from "./columnLayout";

// 国标岩性花纹（?raw 内联）
import siltLegend from "@/assets/legends/RPSE021042_粉砂岩.svg?raw";
import mudLegend from "@/assets/legends/RPSE021064_泥岩.svg?raw";
import limestoneLegend from "@/assets/legends/RPSE021072_灰岩(石灰岩).svg?raw";
import dolomiteLegend from "@/assets/legends/RPSE021111_白云岩.svg?raw";
import graniteLegend from "@/assets/legends/RPMM014007_黑云母花岗岩.svg?raw";
import porphyryLegend from "@/assets/legends/RPMM014004_花斑岩.svg?raw";
import quartziteLegend from "@/assets/legends/RPMR011536_石英岩.svg?raw";
import dioriteLegend from "@/assets/legends/RPMM013002_闪长岩.svg?raw";
import slateLegend from "@/assets/legends/RPMR011001_板岩.svg?raw";
import rhyoliteLegend from "@/assets/legends/RPMM024003_流纹岩.svg?raw";
import cataclasiteLegend from "@/assets/legends/RPTC011004_碎裂岩化花岗岩.svg?raw";
import tectonicLegend from "@/assets/legends/RPTC011003_碎裂岩.svg?raw";
import sericiteLegend from "@/assets/legends/RPMR011253_绢云母角岩.svg?raw";
import skarnLegend from "@/assets/legends/RPMR011528_钙质矽卡岩(csk).svg?raw";
import andesiteLegend from "@/assets/legends/RPBP000028_安山质.svg?raw";
import alluviumLegend from "@/assets/legends/GOQF010001_冲积相.svg?raw";

const legendRaw: Record<string, string> = {
  Q: alluviumLegend,
  SST: siltLegend,
  MUD: mudLegend,
  LS: limestoneLegend,
  DOL: dolomiteLegend,
  GR: graniteLegend,
  GD: porphyryLegend,
  QZ: quartziteLegend,
  DIOR: dioriteLegend,
  SLT: slateLegend,
  RHY: rhyoliteLegend,
  ALT: cataclasiteLegend,
  MAG: tectonicLegend,
  SER: sericiteLegend,
  OX: andesiteLegend,
  SKARN: skarnLegend,
};

const props = defineProps<{
  holeCode: string;
  structure?: BoreholeStructure;
}>();

const svgEl = ref<SVGElement | null>(null);

const MINE_NAME = "XX 金矿勘查区";

const titleBlockData = computed<TitleBlockData>(() => ({
  organization: "XX 地质勘查院",
  drawingName: `${MINE_NAME} ${props.holeCode} 钻孔柱状图`,
  preparedBy: "张伟",
  drawnBy: "刘洋",
  checkedBy: "王磊",
  technicalLead: "赵工",
  projectLead: "钱工",
  organizationLead: "孙总",
  drawingNo: `ZK-${props.holeCode}-001`,
  sequenceNo: "001",
  scale: "1:200",
  date: "2025-06-30",
  dataSource: "实测",
}));

// ---- 统一布局 ----
const H = {
  HEADER_HEIGHT,
  HEADER,
  ROW1_H,
  ROW2_H,
  TABLE_HEADER_HEIGHT,
  /** 页眉结束 = 表头起始 */
  HEADER_END: HEADER_HEIGHT,
  /** 深度区起始 = 表头结束 */
  BODY_TOP: HEADER_HEIGHT + TABLE_HEADER_HEIGHT,
  PX_PER_M,
  DEPTH_LEFT: 16,
  PAD_RIGHT: 16,
};
const L = buildColumnLayout();

const summary = computed(() => boreholeSummaries.find((b) => b.code === props.holeCode));
const depth = computed(() => summary.value?.depth ?? 120);
const morphRows = computed(() => morphologyRows.filter((r) => r.钻孔编号 === props.holeCode));

const holeMeta = computed(() => {
  const first = morphRows.value[0];
  return {
    x: summary.value?.x ?? 0,
    y: summary.value?.y ?? 0,
    z: summary.value?.z ?? 0,
    line: summary.value?.line ?? "-",
    dip: first ? first.X轴夹角 : 82,
    azimuth: first ? first.Z轴夹角 : 45,
    openDate: props.holeCode === "ZK301" ? "2024-03-12" : "2024-05-06",
    closeDate: props.holeCode === "ZK301" ? "2024-03-28" : "2024-05-20",
  };
});

const layout = computed(() => {
  // 深度区起点 = 表头底部（页眉 + 双层表头之后）
  const bodyTop = HEADER_HEIGHT + TABLE_HEADER_HEIGHT;
  const bodyH = depth.value * PX_PER_M;
  const footerTop = bodyTop + bodyH + FOOTER_GAP;
  return {
    W: L.W,
    bodyTop,
    bodyH,
    footerTop,
    totalH: footerTop + FOOTER_HEIGHT,
  };
});

const titleFontSize = computed(() =>
  fitTextToWidth(`${MINE_NAME} ${props.holeCode} 钻孔柱状图`, layout.value.W * 0.7, FONT.title)
);

const depthTicks = computed(() => {
  const ticks: number[] = [];
  const every = 20;
  for (let d = 0; d <= depth.value; d += every) ticks.push(d);
  if (ticks[ticks.length - 1] !== depth.value) ticks.push(depth.value);
  return ticks;
});

/**
 * 统一深度 → Y（全图唯一坐标函数）
 *   y = bodyTop + depth / totalDepth * bodyHeight
 */
function depthToY(dv: number): number {
  const t = depth.value > 0 ? dv / depth.value : 0;
  return layout.value.bodyTop + t * layout.value.bodyH;
}
function segY(from: number): number {
  return depthToY(from);
}
function segH(seg: { from: number; to: number }): number {
  return (seg.to - seg.from) * PX_PER_M;
}
function midY(seg: { from: number; to: number }): number {
  return (depthToY(seg.from) + depthToY(seg.to)) / 2;
}

/** 列左边界 */
function cellX(col: { x: number }): number {
  return col.x;
}

/** 分层界线（去重，真实深度） */
const layerBoundaries = computed(() => {
  const set = new Set<number>();
  segments.value.forEach((s) => {
    set.add(s.from);
    set.add(s.to);
  });
  return [...set].sort((a, b) => a - b);
});

/** 竖向网格线 x 坐标 */
/** 一级表头大类边界（合并单元格之间） */
const majorGridXs = computed(() => {
  const xs: number[] = [];
  const push = (c: { x: number }) => xs.push(c.x);
  push(L.depth);
  push(L.layerNo);
  push(L.litho);
  push(L.code);
  push(L.angle);
  push(L.desc);
  push(L.sample);
  push(L.ana);
  push(L.struct);
  push(L.note);
  return xs;
});

/** 子列边界（二级表头 + 深度区共用，与正文列完全对齐） */
const subGridXs = computed(() => {
  const xs: number[] = [];
  const push = (c: { x: number }) => xs.push(c.x);
  push(L.depth);
  push(L.layerNo);
  push(L.layerSubs.from);
  push(L.layerSubs.to);
  push(L.layerSubs.len);
  push(L.layerSubs.core);
  push(L.layerSubs.rec);
  push(L.litho);
  push(L.code);
  push(L.angle);
  push(L.desc);
  push(L.sampleSubs.id);
  push(L.sampleSubs.from);
  push(L.sampleSubs.to);
  push(L.sampleSubs.len);
  push(L.sampleSubs.rec);
  L.ana.cols.forEach((c) => push(c));
  push(L.struct);
  push(L.note);
  return xs;
});

const verticalGridXs = subGridXs;

// ---- 分层数据 ----
function buildSegmentsFromSamples(holeCode: string): ColumnSegment[] {
  const rows = samplingRows
    .filter((r) => r.钻孔编号 === holeCode)
    .sort((a, b) => a.孔段起始 - b.孔段起始);

  const segments: ColumnSegment[] = [];
  let i = 0;
  while (i < rows.length) {
    const r = rows[i];
    let j = i;
    while (j < rows.length && rows[j].岩性 === r.岩性) {
      j += 1;
    }
    const fromD = r.孔段起始;
    const toD = rows[j - 1].孔段终止;
    const thickness = Math.round((toD - fromD) * 100) / 100;
    const litho = lithologyAt(holeCode, fromD + 0.5);
    const code = litho?.code ?? "L000";
    segments.push({
      id: segments.length + 1,
      fromDepth: fromD,
      toDepth: toD,
      thickness: Math.max(thickness, 0.1),
      rockName: r.岩性,
      rockCode: code,
      Au: 0,
      from: fromD,
      to: toD,
      code,
      desc: r.岩性,
    });
    i = j;
  }
  return segments.length > 0 ? segments : buildFallbackSegments(holeCode);
}

function buildFallbackSegments(holeCode: string): ColumnSegment[] {
  const rows = samplingRows.filter((r) => r.钻孔编号 === holeCode).sort((a, b) => a.孔段起始 - b.孔段起始);
  if (rows.length === 0) return [];
  return rows.map((r) => {
    const litho = lithologyAt(holeCode, r.孔段起始 + 0.5);
    const code = litho?.code ?? "L000";
    return {
      id: r.id,
      fromDepth: r.孔段起始,
      toDepth: r.孔段终止,
      thickness: Math.max(r.孔段终止 - r.孔段起始, 0.1),
      rockName: r.岩性,
      rockCode: code,
      Au: r.Au,
      from: r.孔段起始,
      to: r.孔段终止,
      code,
      desc: r.岩性,
    };
  });
}

const segments = computed<ColumnSegment[]>(() =>
  buildSegmentsFromSamples(props.holeCode)
);

const samples = computed(() =>
  samplingRows.filter((r) => r.钻孔编号 === props.holeCode).sort((a, b) => a.孔段起始 - b.孔段起始)
);

// ---- 钻孔结构（数据驱动）----
const structure = ref<BoreholeStructure>(props.structure ?? DEFAULT_STRUCTURE);
watch(
  () => props.structure,
  (v: BoreholeStructure | undefined) => {
    if (v) structure.value = v;
  }
);
const structureAdjusted = computed<BoreholeStructure>(() => {
  const src = structure.value;
  const chartDepth = depth.value;
  if (!src || src.totalDepth <= 0 || Math.abs(src.totalDepth - chartDepth) < 0.01) return src;
  const scale = chartDepth / src.totalDepth;
  return {
    totalDepth: chartDepth,
    segments: src.segments.map((s) => ({
      ...s,
      fromDepth: s.fromDepth * scale,
      toDepth: s.toDepth * scale,
    })),
  };
});

const structureRender = computed(() => {
  const maxWidth = L.struct.w * 0.6;
  const segs = computeRenderSegments(structureAdjusted.value, layout.value.bodyTop, layout.value.bodyH, maxWidth);
  return segs.map((s, i) => ({
    ...s,
    fromDepth: structureAdjusted.value.segments[i]?.fromDepth ?? 0,
  }));
});
const structurePath = computed(() =>
  buildOutlinePath(structureRender.value, L.struct.x + L.struct.w / 2)
);
const structureFillId = computed(() =>
  patternIdForType(structureAdjusted.value.segments[0]?.type ?? "openHole")
);

// ---- 分层（含进尺/岩矿心长/采取率/代号/夹角/品位）----
interface LayerInfo {
  from: number;
  to: number;
  code: string;
  name: string;
  symbol: string;
  desc: string;
  length: number;
  coreLen: number;
  recovery: number;
  angleRange: string;
  grades: Record<string, string>;
}

const fmt = (v: number, digits = 2) => Number(v.toFixed(digits));

const layers = computed<LayerInfo[]>(() =>
  segments.value.map((seg, idx) => {
    const litho = lithoByCode(seg.code);
    if (!litho) return null;
    const rows = samples.value.filter((s) => s.孔段起始 >= seg.from && s.孔段终止 <= seg.to);
    const length = Math.max(seg.to - seg.from, 0.1);
    const coreLen = rows.length
      ? fmt(rows.reduce((sum, r) => sum + r.岩矿心长, 0) / rows.length, 2)
      : fmt(length, 2);
    const recovery = fmt((coreLen / length) * 100, 1);
    const grades: Record<string, string> = {};
    ELEMENTS.forEach((el) => {
      const key = el.key as keyof (typeof rows)[number];
      const vals = rows.map((r) => r[key] as number);
      grades[el.key] = vals.length ? String(fmt(vals.reduce((s, v) => s + v, 0) / vals.length, 3)) : "—";
    });
    const angle = Math.round(20 + (idx % 5) * 12);
    return {
      from: seg.from,
      to: seg.to,
      code: seg.code,
      name: litho.name,
      symbol: seg.code,
      desc: seg.desc || litho.desc,
      length,
      coreLen,
      recovery,
      angleRange: `${angle}°~${angle + 50}°`,
      grades,
    };
  }).filter(Boolean) as LayerInfo[]
);

// ---- 采样与分析（按层聚合样号）----
const sampleRows = computed(() =>
  layers.value.map((l, i) => ({
    id: `H${i + 1}`,
    from: l.from,
    to: l.to,
    len: l.length,
    recovery: l.recovery,
  }))
);

// ---- 弯曲度 / 孔深 ----
const deviationRecords = computed(() =>
  morphRows.value.slice(0, 6).map((m, i) => ({
    sequence: i + 1,
    depth: m.孔段起始,
    inclination: m.X轴夹角,
    azimuth: m.Z轴夹角,
  }))
);
const depthCheckRecords = computed(() => {
  const d = depth.value;
  return [
    { sequence: 1, recordedDepth: d, measuredDepth: fmt(d + 0.01, 2), error: 0.01 },
    { sequence: 2, recordedDepth: fmt(d / 2, 2), measuredDepth: fmt(d / 2 - 0.02, 2), error: 0.02 },
  ];
});

// ---- 地质描述（受控换行，限定层内）----
function descLines(l: LayerInfo): string[] {
  const full = `${l.name}：${l.desc}`;
  const descColW = L.desc.w - 8;
  // 每层可用行数（层高 / 行距）
  const availableLines = Math.max(1, Math.floor(segH(l) / 10));
  // 受控换行（按列宽）
  const wrapped = wrapText(full, descColW, FONT.desc);
  // 高度不足则截断
  return wrapped.slice(0, availableLines);
}

// ---- 花纹 pattern ----
function normalizeLegendSvg(raw: string, uid: string): string {
  const unique = `c-${uid}`;
  return raw
    .replace(/id="c"/g, `id="${unique}"`)
    .replace(/url\(#c\)/g, `url(#${unique})`)
    .replace(/stroke-width="0\.012"/g, 'stroke-width="0.08"')
    .replace(/stroke-width="0\.008"/g, 'stroke-width="0.04"');
}

const patternDefs = computed(() =>
  LITHOLOGIES.map((l) => {
    const raw = legendRaw[l.code];
    if (!raw) {
      return { id: `pat-${l.code}`, size: 12, svgContent: "" };
    }
    const normalized = normalizeLegendSvg(raw, l.code);
    const gMatch = normalized.match(/<g[^>]*>([\s\S]*?)<\/g>/);
    const inner = gMatch ? gMatch[1] : "";
    return {
      id: `pat-${l.code}`,
      size: LITHO_PATTERNS[l.code]?.size ?? 12,
      svgContent: inner,
    };
  })
);

function patternId(code: string): string {
  return `pat-${code}`;
}

// ---- 导出 ----
function exportPng() {
  if (!svgEl.value) return;
  downloadSvgAsPng(svgEl.value, `钻孔柱状图_${props.holeCode}.png`);
  ElMessage.success("已导出 PNG");
}

async function exportPdf() {
  if (!svgEl.value) return;
  const W = layout.value.W;
  const Hh = layout.value.totalH;
  const pngDataUrl = await svgToPngDataUrl(svgEl.value);
  const doc = new jsPDF({
    orientation: "portrait",
    unit: "px",
    format: [W, Hh],
    compress: true,
  });
  doc.addImage(pngDataUrl, "PNG", 0, 0, W, Hh);
  doc.save(`钻孔柱状图_${props.holeCode}.pdf`);
  ElMessage.success("已导出 PDF");
}

defineExpose({ exportPng, exportPdf });
</script>

<style scoped lang="scss">
.column-chart {
  min-width: 0;
}

.column-chart__toolbar {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.column-chart__toolbar-left {
  display: flex;
  gap: 10px;
  align-items: center;
}

.column-chart__hole {
  font-size: 12px;
  color: var(--text-secondary);

  b {
    color: var(--text-primary);
  }
}

.column-chart__toolbar-right {
  display: flex;
  gap: 8px;
  align-items: center;
}

.column-chart__btn-icon {
  margin-right: 4px;
}

.column-chart__scroll {
  overflow: auto;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}
</style>
