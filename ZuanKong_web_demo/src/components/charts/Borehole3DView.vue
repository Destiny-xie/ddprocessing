<template>
  <div class="bh3d">
    <VChart class="bh3d__chart" :option="option" autoresize />
    <div class="bh3d__legend">
      <div class="bh3d__legend-inner">
        <span v-for="l in legendItems" :key="l.code" class="bh3d__legend-item">
          <span class="bh3d__legend-swatch" :style="{ background: l.color }" />
          <span class="bh3d__legend-name">{{ l.label }}</span>
        </span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { Scatter3DChart, Line3DChart } from "echarts-gl/charts";
import { Grid3DComponent } from "echarts-gl/components";
import { TooltipComponent } from "echarts/components";
import VChart from "vue-echarts";
import { locationRows, morphologyRows } from "@/mock/drillData";

use([CanvasRenderer, Scatter3DChart, Line3DChart, Grid3DComponent, TooltipComponent]);

// ============================================================
// 合成岩性色板（演示用简化分类，约 18 类）
// ============================================================
interface LithoGroup {
  code: string;
  label: string;
  color: string;
  /** 生成权重（越大越常见） */
  w: number;
  /** 仅作为脉体/矿化薄夹层出现 */
  lode?: boolean;
}

const PALETTE: LithoGroup[] = [
  { code: "Q", label: "第四系/残坡积", color: "#e7dcc4", w: 3 },
  { code: "CG", label: "砾岩", color: "#cfb393", w: 6 },
  { code: "SG", label: "砂岩", color: "#c8b787", w: 12 },
  { code: "FS", label: "细砂岩", color: "#d9cfa0", w: 11 },
  { code: "SL", label: "粉砂岩", color: "#b6b18a", w: 12 },
  { code: "MS", label: "泥质粉砂岩", color: "#a7a68a", w: 12 },
  { code: "SM", label: "粉砂质泥岩", color: "#97979a", w: 11 },
  { code: "MU", label: "泥岩", color: "#8d8fa3", w: 10 },
  { code: "CA", label: "炭质泥岩", color: "#6e7078", w: 7 },
  { code: "SI", label: "硅质岩", color: "#9fb4c7", w: 8 },
  { code: "CS", label: "含炭硅质岩", color: "#7b8d9c", w: 6 },
  { code: "FE", label: "霏细斑岩", color: "#d9a8b2", w: 4 },
  { code: "DI", label: "闪长岩", color: "#a3bfa0", w: 3 },
  { code: "PH", label: "千枚岩", color: "#c4a6ca", w: 4 },
  { code: "DO", label: "白云岩", color: "#a8d8ea", w: 2 },
  { code: "QZ", label: "石英脉", color: "#f2c14e", w: 5, lode: true },
  { code: "AL", label: "硅化蚀变岩", color: "#e0a63e", w: 4, lode: true },
  { code: "GD", label: "金矿化体", color: "#e8562a", w: 3, lode: true },
];

/** 确定性伪随机（孔号种子） */
function seedRand(seedStr: string): () => number {
  let h = 2166136261;
  for (let i = 0; i < seedStr.length; i++) {
    h ^= seedStr.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return () => {
    h = Math.imul(h ^ (h >>> 15), 2246822507);
    h = Math.imul(h ^ (h >>> 13), 3266489909);
    h ^= h >>> 16;
    return (h >>> 0) / 4294967296;
  };
}

// ============================================================
// 钻孔轨迹（真实测斜）+ 合成岩性带
// ============================================================
interface Band {
  from: number;
  to: number;
  code: string;
}
interface CoreSample {
  code: string;
  depth: number;
}

/** 按孔号确定性生成简化岩性带 */
function synthBands(holeCode: string, totalDepth: number): Band[] {
  const rnd = seedRand(holeCode);
  const bands: Band[] = [];
  let depth = 0;
  while (depth < totalDepth - 0.5) {
    // 0-2m 顶部为第四系
    if (depth < 2) {
      const to = Math.min(totalDepth, 2);
      bands.push({ from: depth, to, code: "Q" });
      depth = to;
      continue;
    }
    const weightSum = PALETTE.reduce((s, g) => s + (depth > 20 ? g.w : g.w), 0);
    let pick = rnd() * weightSum;
    let group = PALETTE[0];
    for (const g of PALETTE) {
      pick -= g.w;
      if (pick <= 0) {
        group = g;
        break;
      }
    }
    // 主岩层：8~40m；脉体/矿化夹层：1~4m
    const isLode = !!group.lode;
    const len = isLode
      ? 1 + rnd() * 3
      : 8 + rnd() * 32;
    const to = Math.min(totalDepth, depth + len);
    bands.push({ from: depth, to, code: group.code });
    depth = to;
  }
  return bands;
}

const DEG = Math.PI / 180;

/** 岩性（合成）随深度查询 */
function makeBandQuery(bands: Band[]) {
  return (depth: number): string => {
    for (const b of bands) if (depth >= b.from && depth < b.to) return b.code;
    return bands[bands.length - 1]?.code ?? "Q";
  };
}

function calcTrajectory(code: string) {
  const loc = locationRows.find((l) => l.钻孔编号 === code);
  if (!loc || loc.孔深 <= 0) return [];
  const morphs = morphologyRows
    .filter((m) => m.钻孔编号 === code)
    .sort((a, b) => a.孔段起始 - b.孔段起始);
  if (morphs.length === 0) return [];

  const bands = synthBands(code, loc.孔深);
  const lithoAt = makeBandQuery(bands);
  const step = 2;
  const pts: { x: number; y: number; z: number; depth: number; litho: string }[] = [];
  let cx = 0, cy = 0, vertDepth = 0;
  pts.push({ x: 0, y: 0, z: 0, depth: 0, litho: lithoAt(0) });

  for (const m of morphs) {
    const from = m.孔段起始;
    const to = m.孔段终止;
    const len = to - from;
    if (len <= 0) continue;
    const dip = m.X轴夹角;
    const az = m.Z轴夹角;
    const vPer = Math.sin(dip * DEG);
    const hPer = Math.cos(dip * DEG);
    const dx = hPer * Math.sin(az * DEG);
    const dy = hPer * Math.cos(az * DEG);
    let d = 0;
    while (d < len) {
      const next = Math.min(d + step, len);
      const seg = next - d;
      cx += dx * seg;
      cy += dy * seg;
      vertDepth += seg * vPer;
      d = next;
      pts.push({ x: cx, y: cy, z: -vertDepth, depth: from + d, litho: lithoAt(from + d) });
    }
  }
  return pts;
}

// ============================================================
// 选取：坐标相近的一簇钻孔（空间紧邻，展示不散）
// ============================================================
// 预选簇：ZK8701 / ZK7701 / ZK7702… 均位于 32323xx / 39623xxx 一带
const CLUSTER = ["ZK8701", "ZK8703", "ZK8702", "ZK7701", "ZK8706", "ZK7702", "ZK7703", "ZK7704", "ZK7706", "ZK7707"];

const holes = CLUSTER
  .map((code) => {
    const loc = locationRows.find((l) => l.钻孔编号 === code);
    if (!loc) return null;
    return { code, loc, pts: calcTrajectory(code) };
  })
  .filter((h): h is NonNullable<typeof h> => !!h && h.pts.length > 1);

// ---- 坐标归一化（仅该簇范围） ----
const xMin = Math.min(...holes.map((h) => h.loc.X坐标));
const yMin = Math.min(...holes.map((h) => h.loc.Y坐标));
const xMax = Math.max(...holes.map((h) => h.loc.X坐标));
const yMax = Math.max(...holes.map((h) => h.loc.Y坐标));
const rangeX = (xMax - xMin) || 1;
const rangeY = (yMax - yMin) || 1;
const maxDx = Math.max(1, ...holes.flatMap((h) => h.pts.map((p) => Math.abs(p.x))));
const maxDy = Math.max(1, ...holes.flatMap((h) => h.pts.map((p) => Math.abs(p.y))));
const span = Math.max(rangeX, rangeY);

// 保持 XY 同一比例：统一映射到 0-100
const normX = (x: number) => ((x - xMin) / span) * 100;
const normY = (y: number) => ((y - yMin) / span) * 100;
// 轨迹偏移按同尺度缩小（跨度内 ±25 单位）
const offX = (ox: number) => (ox / maxDx) * Math.min(18, span * 0.08);
const offY = (oy: number) => (oy / maxDy) * Math.min(18, span * 0.08);

const zMin = Math.min(...holes.flatMap((h) => h.pts.map((p) => p.z)));
const zMax = Math.max(...holes.flatMap((h) => h.pts.map((p) => p.z)));
const zRange = (zMax - zMin) || 1;
// box 纵深：深度取适中压缩比例，避免纵深过高压扁画面
const boxDepth = Math.max(90, Math.min(320, -zMin * 0.42));

// ---- 3D 线段 ----
interface Seg3D { code: string; hole: string; depthFrom: number; depthTo: number; pts: number[][] }

const segments = computed<Seg3D[]>(() => {
  const segs: Seg3D[] = [];
  holes.forEach((h) => {
    const bx = normX(h.loc.X坐标);
    const by = normY(h.loc.Y坐标);
    let curCode = "";
    let curPts: number[][] = [];
    let curFrom = 0;
    const flush = (toDepth: number) => {
      if (curPts.length >= 2) segs.push({ code: curCode, hole: h.code, depthFrom: curFrom, depthTo: toDepth, pts: curPts });
      curPts = [];
    };
    h.pts.forEach((p) => {
      const pt = [bx + offX(p.x), by + offY(p.y), p.z];
      if (p.litho !== curCode) {
        if (curPts.length >= 1) { curPts.push(pt); flush(p.depth); }
        curCode = p.litho;
        curFrom = p.depth;
        curPts = [pt];
      } else {
        curPts.push(pt);
      }
    });
    flush(h.pts[h.pts.length - 1]?.depth ?? 0);
  });
  return segs;
});

function colorOf(code: string): string {
  return PALETTE.find((g) => g.code === code)?.color ?? "#b8c0cc";
}
function labelOf(code: string): string {
  return PALETTE.find((g) => g.code === code)?.label ?? code;
}

// 图例：仅展示实际出现的岩性，按固定顺序
const PALETTE_ORDER = PALETTE.map((g) => g.code);
const legendItems = computed(() => {
  const used = new Set(segments.value.map((s) => s.code));
  return PALETTE_ORDER.filter((c) => used.has(c)).map((c) => ({ code: c, label: labelOf(c), color: colorOf(c) }));
});

// ---- ECharts option ----
const option = computed(() => {
  const textTertiary = "#98a2b3";
  const borderMuted = "#eef1f5";

  const series: any[] = segments.value.map((seg) => ({
    type: "line3D",
    name: `${seg.hole} · ${labelOf(seg.code)}`,
    coordinateSystem: "cartesian3D",
    lineStyle: { width: 22, color: colorOf(seg.code) },
    emphasis: { lineStyle: { width: 30 } },
    data: seg.pts,
  }));

  // 孔口
  series.push({
    type: "scatter3D",
    name: "孔口位置",
    coordinateSystem: "cartesian3D",
    symbolSize: 11,
    itemStyle: { color: "#2f6bff" },
    data: holes.map((h) => [normX(h.loc.X坐标), normY(h.loc.Y坐标), 0]),
  });
  // 孔号
  series.push({
    type: "scatter3D",
    name: "孔号",
    coordinateSystem: "cartesian3D",
    symbolSize: 0,
    label: { show: true, formatter: (p: any) => holes[p.dataIndex]?.code ?? "", color: "#1d4fd8", fontSize: 11, fontWeight: 600, distance: 22 },
    data: holes.map((h) => [normX(h.loc.X坐标), normY(h.loc.Y坐标), 0]),
  });

  return {
    tooltip: {
      formatter: (p: any) => {
        const name = p.seriesName as string;
        if (name === "孔口位置") return `孔口：${holes[p.dataIndex]?.code ?? ""}`;
        if (name === "孔号") return "";
        const seg = segments.value.find((s) => `${s.hole} · ${labelOf(s.code)}` === name);
        if (seg) return `<b>${seg.hole}</b><br/>${labelOf(seg.code)}<br/>深度 ${seg.depthFrom}–${seg.depthTo} m`;
        return name;
      },
    },
    grid3D: {
      show: true,
      boxWidth: 150,
      boxHeight: 150,
      boxDepth,
      axisLine: { lineStyle: { color: "#d0d5dd" } },
      axisTick: { lineStyle: { color: "#d0d5dd" } },
      splitLine: { lineStyle: { color: borderMuted } },
      viewControl: { alpha: 30, beta: 45, distance: 320, rotateSensitivity: 2, zoomSensitivity: 1.5, autoRotate: false },
      light: { main: { intensity: 1.3, shadow: true, alpha: 40, beta: 25 }, ambient: { intensity: 0.7 } },
    },
    xAxis3D: { type: "value", name: "X (m)", min: -5, max: 105, nameTextStyle: { color: textTertiary, fontSize: 11 }, axisLabel: { color: textTertiary, fontSize: 9 } },
    yAxis3D: { type: "value", name: "Y (m)", min: -5, max: 105, nameTextStyle: { color: textTertiary, fontSize: 11 }, axisLabel: { color: textTertiary, fontSize: 9 } },
    zAxis3D: { type: "value", name: "深度 (m)", min: zMin - zRange * 0.05, max: 5, nameTextStyle: { color: textTertiary, fontSize: 11 }, axisLabel: { color: textTertiary, fontSize: 9, formatter: (v: number) => `${Math.abs(v)}` } },
    series,
  };
});
</script>

<style scoped lang="scss">
.bh3d { width: 100%; }
.bh3d__chart { width: 100%; height: 480px; }
.bh3d__legend { padding-top: 8px; }
.bh3d__legend-inner { display: flex; flex-wrap: wrap; gap: 4px 8px; justify-content: center; max-height: 92px; overflow-y: auto; }
.bh3d__legend-item { display: inline-flex; gap: 4px; align-items: center; font-size: 10px; color: var(--text-secondary); white-space: nowrap; }
.bh3d__legend-swatch { flex-shrink: 0; width: 8px; height: 8px; border-radius: 2px; }
.bh3d__legend-name { max-width: 96px; overflow: hidden; text-overflow: ellipsis; }
</style>
