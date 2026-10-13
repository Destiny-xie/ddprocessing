// ============================================================
// 旧流程统计能力（辅助参考 / 更多统计）
//   富集比 / 特征强度 / 围岩 + 孔深·样长分布直方图
//   统计基于「质控后」数据：自动剔除负值与离群值（Au≥100），
//   与 Page2 的隔离留存路线呼应。
// ============================================================

import { samplingRows, locationRows, ELEMENTS, fmt, type ElementKey } from "./drillData";

/** 各元素区域背景值（g/t 或 %） */
const BACKGROUND: Record<ElementKey, number> = {
  Au: 0.05,
  Cu: 0.02,
  Pb: 0.02,
  Zn: 0.05,
  CaF2: 1.0,
};

/** 质控有效值过滤：剔除负值与离群高值 */
function validValues(el: ElementKey): number[] {
  return samplingRows.map((r) => r[el]).filter((v) => v >= 0 && v < 100);
}

export interface ElementStat {
  key: ElementKey;
  mean: number;
  variance: number;
  max: number;
  background: number;
  enrichment: number; // 富集比 = mean / background
  intensity: number; // 特征强度 = (mean - background) / background
  samplesAbove: number; // 高于背景的样品数
}

export const elementStats: ElementStat[] = ELEMENTS.map((e) => {
  const values = validValues(e.key);
  const mean = values.reduce((s, v) => s + v, 0) / values.length;
  const variance = values.reduce((s, v) => s + (v - mean) ** 2, 0) / values.length;
  const max = Math.max(...values);
  const bg = BACKGROUND[e.key];
  const above = values.filter((v) => v > bg).length;
  return {
    key: e.key,
    mean: fmt(mean),
    variance: fmt(Math.sqrt(variance), 1),
    max,
    background: bg,
    enrichment: fmt(mean / bg, 2),
    intensity: fmt((mean - bg) / bg, 2),
    samplesAbove: above,
  };
});

// ---- 直方图（正确分箱）----
function buildHistogram(
  rows: Array<{ value: number }>,
  uppers: number[],
  labelOf: (i: number, upper: number) => string
): { labels: string[]; counts: number[] } {
  const counts = new Array(uppers.length + 1).fill(0);
  rows.forEach((r) => {
    let idx = uppers.length; // 超过上限
    for (let i = 0; i < uppers.length; i += 1) {
      if (r.value < uppers[i]) {
        idx = i;
        break;
      }
    }
    counts[idx] += 1;
  });
  const labels = [...uppers.map((u, i) => labelOf(i, u)), `≥${uppers[uppers.length - 1]}`];
  return { labels, counts };
}

const DEPTH_UPPERS = [30, 50, 70, 90, 120, 150, 200];
const depthLabel = (i: number, u: number) => (i === 0 ? `<${u}` : `${DEPTH_UPPERS[i - 1]}–${u}`);

/** 孔深分布直方图 */
export const depthHistogram = buildHistogram(
  locationRows.map((r) => ({ value: r.孔深 })),
  DEPTH_UPPERS,
  depthLabel
);

const LEN_UPPERS = [0.4, 0.6, 0.8, 1.0, 1.2, 1.5];
const lenLabel = (i: number, u: number) => (i === 0 ? `<${u}` : `${LEN_UPPERS[i - 1]}–${u}`);

/** 样品长度分布直方图 */
export const lengthHistogram = buildHistogram(
  samplingRows.map((r) => ({ value: r.样长 })),
  LEN_UPPERS,
  lenLabel
);

/** 各岩性样品数（围岩统计） */
export const lithologyDistribution = (() => {
  const map = new Map<string, number>();
  samplingRows.forEach((r) => {
    const key = r.岩性 || "（未填）";
    map.set(key, (map.get(key) ?? 0) + 1);
  });
  return [...map.entries()]
    .sort((a, b) => b[1] - a[1])
    .map(([name, count]) => ({ name, count }));
})();

/** 围岩（非矿化岩性）占比 */
export const wallRockShare = (() => {
  const oreNames = ["石英脉", "硅化蚀变带", "磁铁矿化带", "绢云母化带", "褐铁矿化带", "矽卡岩"];
  const total = samplingRows.length;
  const ore = samplingRows.filter((r) => oreNames.includes(r.岩性)).length;
  return {
    wallRock: total - ore,
    ore,
    wallRockPct: fmt(((total - ore) / total) * 100, 1),
    orePct: fmt((ore / total) * 100, 1),
  };
})();
