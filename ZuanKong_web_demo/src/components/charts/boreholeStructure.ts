// ============================================================
// 钻孔结构及封孔情况 · 独立渲染模块
//   数据驱动：BoreholeStructure → 阶梯状钻孔纵向剖面
//   坐标：与整张柱状图共用 depthToY（同一深度比例）
//   说明：openHole / casing / sealed 视觉逻辑相互独立
// ============================================================

/** 钻孔结构段 */
export interface BoreholeStructureSegment {
  fromDepth: number;
  toDepth: number;
  /** 孔径（mm） */
  diameter: number;
  /** 类型（可扩展） */
  type: "openHole" | "casing" | "sealed";
  /** 是否显示孔径标注 */
  showDiameterLabel?: boolean;
  /** 可选说明 */
  label?: string;
}

/** 钻孔结构（整孔） */
export interface BoreholeStructure {
  totalDepth: number;
  segments: BoreholeStructureSegment[];
}

/** 渲染中间模型（已换算为屏幕坐标） */
export interface BoreholeRenderSegment {
  /** 该段顶部 Y（屏幕坐标） */
  y1: number;
  /** 该段底部 Y（屏幕坐标） */
  y2: number;
  /** 该段显示宽度（屏幕坐标，px） */
  width: number;
  /** 孔径（mm） */
  diameter: number;
  type: BoreholeStructureSegment["type"];
  showDiameterLabel?: boolean;
  label?: string;
}

/**
 * 统一深度 → Y 换算（整张柱状图所有涉及深度的列共用）
 *   y = contentTop + depth / totalDepth * contentHeight
 */
export function depthToY(
  depth: number,
  contentTop: number,
  contentHeight: number,
  totalDepth: number
): number {
  const ratio = totalDepth > 0 ? depth / totalDepth : 0;
  return contentTop + ratio * contentHeight;
}

/**
 * 孔径 → 显示宽度映射
 *   displayWidth = minWidth + (diameter / maxDiameter) * availableWidth
 * 保证：大孔径明显更宽，但差距不过分；始终居中（由调用方用 centerX 定位）
 */
export function widthForDiameter(
  diameter: number,
  maxDiameter: number,
  maxWidth: number
): number {
  const minWidth = maxWidth * 0.32;
  const factor = maxWidth - minWidth;
  const ratio = maxDiameter > 0 ? diameter / maxDiameter : 0;
  return minWidth + ratio * factor;
}

/**
 * 将数据模型转换为渲染模型（换算坐标 + 宽度）
 */
export function computeRenderSegments(
  structure: BoreholeStructure,
  contentTop: number,
  contentHeight: number,
  maxWidth: number
): BoreholeRenderSegment[] {
  const maxDiameter = Math.max(...structure.segments.map((s) => s.diameter), 1);
  return structure.segments
    .map((s) => {
      const y1 = depthToY(s.fromDepth, contentTop, contentHeight, structure.totalDepth);
      const y2 = depthToY(s.toDepth, contentTop, contentHeight, structure.totalDepth);
      return {
        y1: Math.min(y1, y2),
        y2: Math.max(y1, y2),
        width: widthForDiameter(s.diameter, maxDiameter, maxWidth),
        diameter: s.diameter,
        type: s.type,
        showDiameterLabel: s.showDiameterLabel,
        label: s.label,
      };
    })
    .sort((a, b) => a.y1 - b.y1);
}

/**
 * 生成连续阶梯状封闭轮廓 path（单一 Path，不是多个独立 rect）
 *   多级变径自动生成多级台阶：下行沿右侧、变径处水平内收/外扩、上行沿左侧。
 */
export function buildOutlinePath(segments: BoreholeRenderSegment[], centerX: number): string {
  const n = segments.length;
  if (n === 0) return "";

  const parts: string[] = [];
  const xLeft = (i: number) => centerX - segments[i].width / 2;
  const xRight = (i: number) => centerX + segments[i].width / 2;

  // 顶部边：最宽段顶 → 右
  parts.push(`M ${xLeft(0)} ${segments[0].y1}`);
  parts.push(`L ${xRight(0)} ${segments[0].y1}`);

  // 下行：沿右侧逐段向下，变径处水平台阶
  for (let i = 0; i < n; i++) {
    parts.push(`L ${xRight(i)} ${segments[i].y2}`);
    if (i < n - 1) parts.push(`L ${xRight(i + 1)} ${segments[i].y2}`);
  }

  // 底部边
  parts.push(`L ${xLeft(n - 1)} ${segments[n - 1].y2}`);

  // 上行：沿左侧向上，变径处水平台阶
  for (let i = n - 1; i >= 0; i--) {
    parts.push(`L ${xLeft(i)} ${segments[i].y1}`);
    if (i > 0) parts.push(`L ${xLeft(i - 1)} ${segments[i].y1}`);
  }

  parts.push("Z");
  return parts.join(" ");
}

/**
 * 类型 → hatch pattern id（openHole / sealed / casing 各自独立）
 */
export function patternIdForType(type: BoreholeStructureSegment["type"]): string {
  if (type === "sealed") return "bh-sealed";
  if (type === "casing") return "bh-casing";
  return "bh-open";
}

/** 默认演示数据：两级变径（ZK301 用 φ95/φ75） */
export const DEFAULT_STRUCTURE: BoreholeStructure = {
  totalDepth: 70.4,
  segments: [
    { fromDepth: 0, toDepth: 7.75, diameter: 95, type: "openHole", showDiameterLabel: true },
    { fromDepth: 7.75, toDepth: 70.4, diameter: 75, type: "openHole", showDiameterLabel: true },
  ],
};

/** 验收测试①：单一直径 */
export const TEST_SINGLE: BoreholeStructure = {
  totalDepth: 70.4,
  segments: [{ fromDepth: 0, toDepth: 70.4, diameter: 75, type: "openHole", showDiameterLabel: true }],
};

/** 验收测试②：两级变径 */
export const TEST_TWO_STAGE: BoreholeStructure = {
  totalDepth: 70.4,
  segments: [
    { fromDepth: 0, toDepth: 7.75, diameter: 95, type: "openHole", showDiameterLabel: true },
    { fromDepth: 7.75, toDepth: 70.4, diameter: 75, type: "openHole", showDiameterLabel: true },
  ],
};

/** 验收测试③：多级变径（3 段） */
export const TEST_MULTI_STAGE: BoreholeStructure = {
  totalDepth: 70.4,
  segments: [
    { fromDepth: 0, toDepth: 5, diameter: 130, type: "openHole", showDiameterLabel: true },
    { fromDepth: 5, toDepth: 20, diameter: 110, type: "openHole", showDiameterLabel: true },
    { fromDepth: 20, toDepth: 70.4, diameter: 75, type: "openHole", showDiameterLabel: true },
  ],
};
