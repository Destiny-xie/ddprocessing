// ============================================================
// 矿化段识别（合规措辞：疑似矿化段）
//   边界品位 / 夹石剔除厚度 / 最低矿段厚度 → 圈定疑似矿化段
//   五证据线性评分：品位厚度0.35 + 岩性0.25 + 蚀变0.20 + 矿物0.15 + 构造0.05
// ============================================================

import { samplingRows, fmt } from "./drillData";

export interface GradePoint {
  depth: number;
  au: number;
  host: string;
}

export interface EvidenceItem {
  key: string;
  label: string;
  weight: number;
  score: number;
}

export interface MineralSegment {
  id: number;
  from: number;
  to: number;
  thickness: number;
  avgAu: number;
  peakAu: number;
  hostRock: string;
  alteration: string[];
  evidence: EvidenceItem[];
  totalScore: number;
  strength: "强" | "中" | "弱";
  /** 金属量参考估算（示意值，标注为参考） */
  metalEstimate: number;
}

export interface MineralResult {
  points: GradePoint[];
  segments: MineralSegment[];
}

const ORE_ROCKS = ["石英脉", "硅化蚀变带", "磁铁矿化带", "绢云母化带", "褐铁矿化带", "矽卡岩"];

function strengthOf(score: number): MineralSegment["strength"] {
  if (score >= 0.75) return "强";
  if (score >= 0.5) return "中";
  return "弱";
}

export function computeSegments(
  holeCode: string,
  boundaryGrade: number,
  maxWaste: number,
  minThickness: number
): MineralResult {
  // 1) 取该钻孔样本，按深度排序
  const rows = samplingRows
    .filter((r) => r.钻孔编号 === holeCode && r.样长 > 0)
    .sort((a, b) => a.孔段起始 - b.孔段起始);

  const points: GradePoint[] = rows.map((r) => ({
    depth: r.孔段起始,
    au: r.Au,
    host: r.岩性,
  }));

  // 2) 连续品位 ≥ 边界品位 → 原始"矿化样品"段
  type RawRun = { from: number; to: number; idxs: number[] };
  const rawRuns: RawRun[] = [];
  rows.forEach((r, i) => {
    if (r.Au >= boundaryGrade) {
      const last = rawRuns[rawRuns.length - 1];
      if (last && r.孔段起始 <= last.to + 0.001) {
        last.to = r.孔段终止;
        last.idxs.push(i);
      } else {
        rawRuns.push({ from: r.孔段起始, to: r.孔段终止, idxs: [i] });
      }
    }
  });

  // 3) 夹石剔除：相邻段间隔 ≤ 夹石剔除厚度 则合并
  const merged: RawRun[] = [];
  rawRuns.forEach((run) => {
    const last = merged[merged.length - 1];
    if (last && run.from - last.to <= maxWaste) {
      last.to = run.to;
      last.idxs.push(...run.idxs);
    } else {
      merged.push({ from: run.from, to: run.to, idxs: [...run.idxs] });
    }
  });

  // 4) 计算每段指标 + 证据评分
  const segments: MineralSegment[] = merged
    .filter((run) => run.to - run.from >= minThickness)
    .map((run, idx) => {
      const sampleRows = run.idxs.map((i) => rows[i]);
      const totalLen = sampleRows.reduce((s, r) => s + (r.孔段终止 - r.孔段起始), 0);
      const avgAu = sampleRows.reduce((s, r) => s + r.Au * (r.孔段终止 - r.孔段起始), 0) / totalLen;
      const peakAu = Math.max(...sampleRows.map((r) => r.Au));
      const host = sampleRows.sort((a, b) => b.Au - a.Au)[0]?.岩性 || "—";

      // 五证据评分
      const gradeThickness = avgAu * (run.to - run.from);
      const sGrade = Math.min(gradeThickness / 12, 1);
      const sLitho = ORE_ROCKS.includes(host) ? 1 : 0.4;
      const sAlter = host === "硅化蚀变带" || host === "绢云母化带" || host === "矽卡岩" ? 1 : host === "石英脉" ? 0.8 : 0.3;
      const sMineral = host === "石英脉" || host === "褐铁矿化带" ? 0.9 : 0.5;
      const sStruct = run.to < 120 ? 0.5 + (run.from / 120) * 0.3 : 0.6;

      const evidence: EvidenceItem[] = [
        { key: "grade", label: "品位×厚度", weight: 0.35, score: sGrade },
        { key: "litho", label: "岩性", weight: 0.25, score: sLitho },
        { key: "alter", label: "蚀变", weight: 0.2, score: sAlter },
        { key: "mineral", label: "矿物", weight: 0.15, score: sMineral },
        { key: "struct", label: "构造", weight: 0.05, score: sStruct },
      ];
      const totalScore = evidence.reduce((s, e) => s + e.score * e.weight, 0);

      return {
        id: idx + 1,
        from: run.from,
        to: run.to,
        thickness: fmt(run.to - run.from, 1),
        avgAu: fmt(avgAu, 2),
        peakAu: fmt(peakAu, 2),
        hostRock: host,
        alteration: host.includes("蚀变") ? [host.replace("带", ""), "黄铁矿化"] : ["黄铁矿化"],
        evidence,
        totalScore: fmt(totalScore, 2),
        strength: strengthOf(totalScore),
        metalEstimate: fmt(avgAu * (run.to - run.from) * 260, 0),
      };
    });

  return { points, segments };
}

/** 默认参数下的 ZK8701 圈定结果（用于首屏） */
export const defaultMineralResult = computeSegments("ZK8701", 0.5, 2, 1);
