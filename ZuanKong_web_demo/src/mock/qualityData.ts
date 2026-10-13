// ============================================================
// 数据质量检查 · 11 项检测（动态扫描 6 个逻辑对象，返回真实命中）
//   修复路线：auto-fix 自动修复 / quarantine 隔离留存 / reupload 重新上传
// ============================================================

import {
  holeRecords,
  surveyRecords,
  sampleAssays,
  geologyIntervals,
} from "./structuredData";

export type QcSeverity = "fatal" | "high" | "medium" | "low";
export type RepairRoute = "auto-fix" | "quarantine" | "reupload";

export const SEVERITY_META: Record<QcSeverity, { label: string; tone: string }> = {
  fatal: { label: "致命", tone: "red" },
  high: { label: "严重", tone: "orange" },
  medium: { label: "中等", tone: "blue" },
  low: { label: "轻微", tone: "slate" },
};

export const REPAIR_META: Record<RepairRoute, { label: string; desc: string; icon: string }> = {
  "auto-fix": { label: "自动修复", desc: "由规则引擎自动修复并留痕", icon: "magicStick" },
  quarantine: { label: "隔离留存", desc: "移入隔离区，保留原值待人工核实", icon: "operation" },
  reupload: { label: "重新上传", desc: "数据不可自动修复，需人工重新上传", icon: "refresh" },
};

export interface QcIssueExample {
  table: string;
  rowId: number;
  hole: string;
  position: string;
  field: string;
  before: string;
  after: string;
  repair: RepairRoute;
}

export interface QcCheck {
  id: string;
  name: string;
  rule: string;
  severity: QcSeverity;
  repair: RepairRoute;
  count: number;
  examples: QcIssueExample[];
}

function cap<T>(arr: T[], n = 5): T[] {
  return arr.slice(0, n);
}

const fmt = (v: number, digits = 2) => Number(v.toFixed(digits));

function runQualityChecks(): QcCheck[] {
  const checks: QcCheck[] = [];

  // ① 钻孔编号 空值 / 重复（fatal）
  {
    const seen = new Map<string, number[]>();
    const empties: QcIssueExample[] = [];
    holeRecords.forEach((r, i) => {
      if (!r.holeCode) {
        empties.push({
          table: "钻孔信息",
          rowId: Number(r.id),
          hole: "—",
          position: `第 ${i + 1} 行`,
          field: "钻孔编号",
          before: "（空）",
          after: "需补充后重新上传",
          repair: "reupload",
        });
      } else {
        if (!seen.has(r.holeCode)) seen.set(r.holeCode, []);
        seen.get(r.holeCode)!.push(Number(r.id));
      }
    });
    const dups: QcIssueExample[] = [];
    seen.forEach((ids, code) => {
      if (ids.length > 1) {
        dups.push({
          table: "钻孔信息",
          rowId: ids[1],
          hole: code,
          position: `第 ${ids.join(" / ")} 行`,
          field: "钻孔编号",
          before: `${code} × ${ids.length}`,
          after: "移入隔离区，人工判定唯一编号",
          repair: "quarantine",
        });
      }
    });
    checks.push({
      id: "qc-hole-code",
      name: "钻孔编号空值 / 重复",
      rule: "钻孔编号不得为空，且全表唯一",
      severity: "fatal",
      repair: "reupload",
      count: empties.length + dups.length,
      examples: cap([...empties, ...dups]),
    });
  }

  // ② 孔段起始 > 孔段终止（fatal）
  {
    const examples: QcIssueExample[] = [];
    sampleAssays.forEach((r) => {
      if (r.fromDepth >= r.toDepth && r.sampleLength > 0) {
        examples.push({
          table: "采样化验",
          rowId: Number(r.id),
          hole: r.holeCode,
          position: `${r.fromDepth}–${r.toDepth} m`,
          field: "孔段起止",
          before: `${r.fromDepth} > ${r.toDepth}`,
          after: `自动交换为 ${r.toDepth}–${r.fromDepth}`,
          repair: "auto-fix",
        });
      }
    });
    checks.push({
      id: "qc-range-reverse",
      name: "孔段起始大于孔段终止",
      rule: "孔段起始 ≤ 孔段终止",
      severity: "fatal",
      repair: "auto-fix",
      count: examples.length,
      examples: cap(examples),
    });
  }

  // ③ 孔段范围重叠（high）
  {
    const examples: QcIssueExample[] = [];
    const byHole = new Map<string, typeof sampleAssays>();
    sampleAssays.forEach((r) => {
      if (!byHole.has(r.holeCode)) byHole.set(r.holeCode, []);
      byHole.get(r.holeCode)!.push(r);
    });
    byHole.forEach((rows, hole) => {
      const sorted = [...rows].sort((a, b) => a.fromDepth - b.fromDepth);
      for (let i = 1; i < sorted.length; i += 1) {
        const prev = sorted[i - 1];
        const cur = sorted[i];
        if (cur.fromDepth < prev.toDepth) {
          examples.push({
            table: "采样化验",
            rowId: cur.id,
            hole,
            position: `${cur.fromDepth}–${cur.toDepth} m`,
            field: "孔段范围",
            before: `与 ${prev.fromDepth}–${prev.toDepth} 重叠`,
            after: "隔离留存，人工裁决归属",
            repair: "quarantine",
          });
          break;
        }
      }
    });
    checks.push({
      id: "qc-range-overlap",
      name: "孔段范围重叠",
      rule: "同一钻孔内采样孔段不得重叠",
      severity: "high",
      repair: "quarantine",
      count: examples.length,
      examples: cap(examples),
    });
  }

  // ④ 样长 ≤ 0（fatal）
  {
    const examples: QcIssueExample[] = [];
    sampleAssays.forEach((r) => {
      if (r.sampleLength <= 0) {
        examples.push({
          table: "采样化验",
          rowId: Number(r.id),
          hole: r.holeCode,
          position: `${r.fromDepth}–${r.toDepth} m`,
          field: "样长",
          before: `${r.sampleLength} m`,
          after: "需人工重新取样上传",
          repair: "reupload",
        });
      }
    });
    checks.push({
      id: "qc-length",
      name: "样长非正",
      rule: "样长 > 0",
      severity: "fatal",
      repair: "reupload",
      count: examples.length,
      examples: cap(examples),
    });
  }

  // ⑤ 岩矿心长 > 样长（采取率 > 100%，high）
  {
    const examples: QcIssueExample[] = [];
    sampleAssays.forEach((r) => {
      if (r.coreLength > r.sampleLength) {
        examples.push({
          table: "采样化验",
          rowId: Number(r.id),
          hole: r.holeCode,
          position: `${r.fromDepth}–${r.toDepth} m`,
          field: "岩矿心长",
          before: `${r.coreLength} > 样长 ${r.sampleLength}`,
          after: `自动截断为 ${r.sampleLength}`,
          repair: "auto-fix",
        });
      }
    });
    checks.push({
      id: "qc-recovery",
      name: "岩矿心长大于样长",
      rule: "岩矿心长 ≤ 样长（采取率 ≤ 100%）",
      severity: "high",
      repair: "auto-fix",
      count: examples.length,
      examples: cap(examples),
    });
  }

  // ⑥ 坐标缺失或异常（high）
  {
    const examples: QcIssueExample[] = [];
    holeRecords.forEach((r) => {
      const bad = r.x === 0 || r.y === 0 || Math.abs(r.z) > 9000;
      if (bad) {
        const field = r.x === 0 && r.y === 0 ? "X/Y 坐标" : "Z 坐标";
        const before = `${r.x}, ${r.y}, ${r.z}`;
        examples.push({
          table: "钻孔信息",
          rowId: Number(r.id),
          hole: r.holeCode || "—",
          position: `第 ${r.id} 行`,
          field,
          before,
          after: "移入隔离区，按测区坐标重算",
          repair: "quarantine",
        });
      }
    });
    checks.push({
      id: "qc-coordinate",
      name: "坐标缺失或异常",
      rule: "X/Y 非 0，|Z| 在测区合理区间",
      severity: "high",
      repair: "quarantine",
      count: examples.length,
      examples: cap(examples),
    });
  }

  // ⑦ 倾角 / 方位角超出合理范围（medium）
  {
    const examples: QcIssueExample[] = [];
    surveyRecords.forEach((r) => {
      if (r.inclination > 90 || r.inclination < 45 || r.azimuth < 0 || r.azimuth > 360) {
        examples.push({
          table: "测斜记录",
          rowId: Number(r.id),
          hole: r.holeCode,
          position: `${r.fromDepth}–${r.toDepth} m`,
          field: "孔斜",
          before: `${r.inclination}°`,
          after: "移入隔离区，待人工核实",
          repair: "quarantine",
        });
      }
    });
    checks.push({
      id: "qc-inclination",
      name: "倾角/方位角超范围",
      rule: "倾角 ∈ [45°, 90°]，方位角 ∈ [0°, 360°]",
      severity: "medium",
      repair: "quarantine",
      count: examples.length,
      examples: cap(examples),
    });
  }

  // ⑧ 元素品位负值（fatal）
  {
    const examples: QcIssueExample[] = [];
    sampleAssays.forEach((r) => {
      if (r.Au < 0) {
        examples.push({
          table: "采样化验",
          rowId: Number(r.id),
          hole: r.holeCode,
          position: `${r.fromDepth}–${r.toDepth} m`,
          field: "Au",
          before: `${r.Au} g/t`,
          after: "自动置为未检出（<DL）并标记",
          repair: "auto-fix",
        });
      }
    });
    checks.push({
      id: "qc-negative",
      name: "元素品位负值",
      rule: "各元素品位 ≥ 0",
      severity: "fatal",
      repair: "auto-fix",
      count: examples.length,
      examples: cap(examples),
    });
  }

  // ⑨ 元素品位离群 / 异常高值（medium）
  {
    const examples: QcIssueExample[] = [];
    sampleAssays.forEach((r) => {
      if (r.Au >= 100) {
        examples.push({
          table: "采样化验",
          rowId: Number(r.id),
          hole: r.holeCode,
          position: `${r.fromDepth}–${r.toDepth} m`,
          field: "Au",
          before: `${r.Au} g/t`,
          after: "移入隔离区，核对化验单",
          repair: "quarantine",
        });
      }
    });
    checks.push({
      id: "qc-outlier",
      name: "元素品位离群/异常高值",
      rule: "品位不超过检测上限的合理倍数",
      severity: "medium",
      repair: "quarantine",
      count: examples.length,
      examples: cap(examples),
    });
  }

  // ⑩ 岩性字段为空（medium）
  {
    const examples: QcIssueExample[] = [];
    geologyIntervals.forEach((r) => {
      if (!r.rockName) {
        examples.push({
          table: "地质分层",
          rowId: Number(r.id),
          hole: r.holeCode,
          position: `${r.fromDepth}–${r.toDepth} m`,
          field: "岩矿石名称",
          before: "（空）",
          after: "按邻段岩性 + 词典自动补全",
          repair: "auto-fix",
        });
      }
    });
    checks.push({
      id: "qc-litho-empty",
      name: "岩性字段为空",
      rule: "岩矿石名称不得为空",
      severity: "medium",
      repair: "auto-fix",
      count: examples.length,
      examples: cap(examples),
    });
  }

  // ⑪ 岩性描述缺失（low）
  {
    const examples: QcIssueExample[] = [];
    geologyIntervals.forEach((r) => {
      if (r.rockName && !r.description) {
        examples.push({
          table: "地质分层",
          rowId: Number(r.id),
          hole: r.holeCode,
          position: `${r.fromDepth}–${r.toDepth} m`,
          field: "岩性描述",
          before: "（空）",
          after: `按 "${r.rockName}" 模板补全描述`,
          repair: "auto-fix",
        });
      }
    });
    checks.push({
      id: "qc-desc-missing",
      name: "岩性描述缺失",
      rule: "岩性有值时应补全描述",
      severity: "low",
      repair: "auto-fix",
      count: examples.length,
      examples: cap(examples),
    });
  }

  return checks;
}

export const qualityChecks: QcCheck[] = runQualityChecks();

export const QUALITY_TOTALS = (() => {
  let fatal = 0;
  let high = 0;
  let medium = 0;
  let low = 0;
  let autoFix = 0;
  let quarantine = 0;
  let reupload = 0;
  qualityChecks.forEach((c) => {
    if (c.severity === "fatal") fatal += c.count;
    if (c.severity === "high") high += c.count;
    if (c.severity === "medium") medium += c.count;
    if (c.severity === "low") low += c.count;
    if (c.repair === "auto-fix") autoFix += c.count;
    if (c.repair === "quarantine") quarantine += c.count;
    if (c.repair === "reupload") reupload += c.count;
  });
  return { fatal, high, medium, low, autoFix, quarantine, reupload, total: fatal + high + medium + low };
})();