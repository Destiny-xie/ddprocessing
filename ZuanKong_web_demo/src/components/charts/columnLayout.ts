// ============================================================
// 钻孔柱状图 · 统一页面布局配置
//   所有列宽 / x / 字号 / 线宽 / 页眉 / 表头 / footer 集中定义
//   禁止在组件中散落 magic number
// ============================================================

import { ELEMENTS } from "@/mock/drillData";

/** 线宽（粗细层级：外框 ≥ 主分隔 > 内网格） */
export const LINE = {
  outerBorder: 1.6, // 整图外框
  majorLine: 1.1, // 分层界线 / 表头分隔
  innerGrid: 0.4, // 内部网格
} as const;

/** 字号（紧凑，工程图风格） */
export const FONT = {
  title: 19, // 主图名
  headerField: 11, // 页眉字段
  tableHead1: 10, // 一级表头
  tableHead2: 8.5, // 二级表头
  body: 8.5, // 表体数值
  desc: 8.5, // 地质描述
  lithoCode: 10, // 岩矿石代号
  angle: 8, // 岩心夹角
} as const;

// ---- 页眉 ----
export const HEADER_HEIGHT = 96;
export const HEADER = {
  leftX: 20,
  rightXPad: 20,
  line1Y: 58,
  line2Y: 74,
  line3Y: 90,
  titleY: 30,
  underlineY: 42,
};

// ---- 表头（两级网格）----
export const ROW1_H = 30;
export const ROW2_H = 26;
export const TABLE_HEADER_HEIGHT = ROW1_H + ROW2_H;

// ---- 主数据区 ----
/** 深度 → 屏幕高度比例（1:200 → 1m = 3px） */
export const PX_PER_M = 3;
export const BODY_TOP = HEADER_HEIGHT + TABLE_HEADER_HEIGHT;

// ---- 列布局（x = 左边界, w = 宽度）----
// 从左侧起顺序排列，严格连续
const base = {
  depth: { x: 16, w: 40 }, // 深度刻度
  layerNo: { x: 56, w: 36 }, // 层位（层号）
  layer: { x: 92, w: 212 }, // 分层情况（5 子列）
  litho: { x: 304, w: 108 }, // 柱状图
  code: { x: 412, w: 56 }, // 岩矿石代号
  angle: { x: 468, w: 64 }, // 岩心夹角
  desc: { x: 532, w: 300 }, // 分层地质描述
  sample: { x: 832, w: 220 }, // 采样情况（5 子列）
};

// 分层情况子列（自/至/进尺/岩矿心长/采取率）
// 宽度比例 [1.0, 1.0, 1.0, 1.25, 1.15]：岩矿心长明显更宽、采取率适当加宽
export const LAYER_SUB_RATIO = [1.0, 1.0, 1.0, 1.25, 1.15] as const;
// 采样情况子列（样号/自/至/样长/样品采取率）
export const SAMPLE_SUB = {
  id: { w: 34 }, from: { w: 42 }, to: { w: 42 }, len: { w: 40 }, rec: { w: 42 },
};

// 分析结果列（按元素数动态）
export const ANA_COL_W = 56;
export const anaX = (ei: number, anaStartX: number) => anaStartX + ei * ANA_COL_W;

// 钻孔结构 / 备注
const struct = { x: 0, w: 100 }; // 动态，在 ana 之后
const note = { x: 0, w: 60 };

// 导出最终列布局（含动态 ana/struct/note 计算）
export interface ColumnLayout {
  depth: { x: number; w: number };
  layerNo: { x: number; w: number };
  layer: { x: number; w: number };
  layerSubs: { from: { x: number; w: number }; to: { x: number; w: number }; len: { x: number; w: number }; core: { x: number; w: number }; rec: { x: number; w: number } };
  litho: { x: number; w: number };
  code: { x: number; w: number };
  angle: { x: number; w: number };
  desc: { x: number; w: number };
  sample: { x: number; w: number };
  sampleSubs: { id: { x: number; w: number }; from: { x: number; w: number }; to: { x: number; w: number }; len: { x: number; w: number }; rec: { x: number; w: number } };
  ana: { x: number; w: number; cols: { key: string; x: number; w: number }[] };
  struct: { x: number; w: number };
  note: { x: number; w: number };
  W: number;
}

export function buildColumnLayout(): ColumnLayout {
  const anaStart = base.sample.x + base.sample.w;
  const anaCols = ELEMENTS.map((el, ei) => ({
    key: el.key,
    x: anaStart + ei * ANA_COL_W,
    w: ANA_COL_W,
  }));
  const anaW = ELEMENTS.length * ANA_COL_W;
  const structX = anaStart + anaW + 8;
  const noteX = structX + struct.w + 4;

  // 分层情况子列按比例分配（岩矿心长/采取率更宽）
  const layerTotalW = 212;
  const layerRatioSum = LAYER_SUB_RATIO.reduce((a, b) => a + b, 0);
  const layerWList = LAYER_SUB_RATIO.map((r) => (layerTotalW * r) / layerRatioSum);
  const layerSubs = {
    from: { x: base.layer.x, w: layerWList[0] },
    to: { x: base.layer.x + layerWList[0], w: layerWList[1] },
    len: { x: base.layer.x + layerWList[0] + layerWList[1], w: layerWList[2] },
    core: { x: base.layer.x + layerWList[0] + layerWList[1] + layerWList[2], w: layerWList[3] },
    rec: { x: base.layer.x + layerWList[0] + layerWList[1] + layerWList[2] + layerWList[3], w: layerWList[4] },
  };
  base.layer.w = layerSubs.rec.x + layerSubs.rec.w - base.layer.x;

  const sampleSubs = {
    id: { x: base.sample.x, w: SAMPLE_SUB.id.w },
    from: { x: base.sample.x + SAMPLE_SUB.id.w, w: SAMPLE_SUB.from.w },
    to: { x: base.sample.x + SAMPLE_SUB.id.w + SAMPLE_SUB.from.w, w: SAMPLE_SUB.to.w },
    len: { x: base.sample.x + SAMPLE_SUB.id.w + SAMPLE_SUB.from.w + SAMPLE_SUB.to.w, w: SAMPLE_SUB.len.w },
    rec: {
      x: base.sample.x + SAMPLE_SUB.id.w + SAMPLE_SUB.from.w + SAMPLE_SUB.to.w + SAMPLE_SUB.len.w,
      w: SAMPLE_SUB.rec.w,
    },
  };
  base.sample.w = sampleSubs.rec.x + sampleSubs.rec.w - base.sample.x;

  const W = noteX + note.w + 20;

  return {
    depth: base.depth,
    layerNo: base.layerNo,
    layer: base.layer,
    layerSubs,
    litho: base.litho,
    code: base.code,
    angle: base.angle,
    desc: base.desc,
    sample: base.sample,
    sampleSubs,
    ana: { x: anaStart, w: anaW, cols: anaCols },
    struct: { x: structX, w: struct.w },
    note: { x: noteX, w: note.w },
    W,
  };
}

// ---- footer ----
export const FOOTER_GAP = 20;
export const FOOTER_HEIGHT = 260;

// ---- 文本工具 ----
/** 估算文本宽度（中文=字号，数字/字母≈0.58×字号） */
export function measureText(text: string, fontSize: number): number {
  let w = 0;
  for (const ch of text) {
    w += /[一-鿿]/.test(ch) ? fontSize : fontSize * 0.58;
  }
  return w;
}

/** 收缩字号以适应最大宽度 */
export function fitTextToWidth(text: string, maxWidth: number, maxFontSize: number, minFontSize = 6): number {
  let fs = maxFontSize;
  while (fs > minFontSize && measureText(text, fs) > maxWidth) fs -= 0.5;
  return fs;
}

/** 受控换行：按最大宽度切分文本，返回行数组 */
export function wrapText(text: string, maxWidth: number, fontSize: number): string[] {
  const lines: string[] = [];
  let cur = "";
  for (const ch of text) {
    const trial = cur + ch;
    if (measureText(trial, fontSize) > maxWidth && cur.length > 0) {
      lines.push(cur);
      cur = ch;
    } else {
      cur = trial;
    }
  }
  if (cur) lines.push(cur);
  return lines.length ? lines : [""];
}
