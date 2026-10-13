// ============================================================
// Agent 对话 · 演示剧本
//   上传文件后自动执行的"完整功能流程"对话话术。
//   所有数字均来自真实 mock 数据，保证与页面展示一致。
// ============================================================

import { GLOBAL_STATS, HOLE_CODES } from "./drillData";
import {
  GLOBAL_STRUCTURED_STATS,
  sampleAssays,
  geologyIntervals,
} from "./structuredData";
import { QUALITY_TOTALS } from "./qualityData";
import { defaultMineralResult } from "./mineralData";
import type { AgentChip, AgentAction } from "@/stores/agent";

// 路由 tab 常量：各页子 Tab
export const ROUTE_TAB = {
  structuring: "raw",
  tables: "tables",
  quality: "quality",
  mineral: "mineral",
  column: "column",
  aux: "aux",
  section: "section",
  fault3d: "fault3d",
} as const;

/** 演示用的一个"文件"描述 */
export interface DemoFile {
  name: string;
  kind: string;
  size: string;
}

/** 演示阶段描述 */
export interface ScriptStep {
  /** agent 阶段标题 */
  stage: string;
  /** agent 输出正文 */
  text: string;
  /** 报告附加统计标签 */
  chips?: AgentChip[];
  /** 查看详情动作 */
  actions?: AgentAction[];
  /** 该步要导航到的路由（可能为空：仅对话） */
  path?: string;
  /** 目标页子 Tab（配合 path 使用） */
  tab?: string;
  /** 推进到哪一步（reviewStore step，0-based）；用于高亮步骤条 */
  step?: number;
  /** 步骤条 reached 是否推进 */
  advance?: boolean;
  /** 是否在跳转前先输出本消息（false = 跳转后输出） */
  beforeNav?: boolean;
}

/** 让 Agent 决策的默认上传文件 */
export const DEFAULT_UPLOAD: DemoFile = {
  name: "总表.xlsx",
  kind: "Excel 化验表",
  size: "2.4 MB",
};

/** 上传文件名 → 返回一段 Agent 的"文件清单"确认 */
export function describeUpload(files: DemoFile[]): string {
  const parts = files
    .map((f) => `「${f.name}」(${f.kind} · ${f.size})`)
    .join("、");
  return `收到 ${files.length} 份文件：${parts}。开始解析钻孔原始数据，并执行标准化处理流程。`;
}

export interface AgentReport {
  /** 富集比最高元素摘要 */
  topElement: { label: string; enrichment: number };
  mineralCount: number;
}

/** 组装各阶段报告需要的数据摘要 */
export function buildReport() {
  const assayCount = sampleAssays.length;
  const geologyCount = geologyIntervals.length;
  const mineralCount = defaultMineralResult.segments.length;
  const peakAu = defaultMineralResult.segments.length
    ? Math.max(...defaultMineralResult.segments.map((s) => s.peakAu))
    : 0;

  return {
    holes: GLOBAL_STRUCTURED_STATS.钻孔总数,
    depth: GLOBAL_STATS.总进尺,
    survey: GLOBAL_STRUCTURED_STATS.测斜记录数,
    assayCount,
    geologyCount,
    events: GLOBAL_STRUCTURED_STATS.地质事件数,
    qcTotal: QUALITY_TOTALS.total,
    qcFatal: QUALITY_TOTALS.fatal,
    qcHigh: QUALITY_TOTALS.high,
    qcMedium: QUALITY_TOTALS.medium,
    qcLow: QUALITY_TOTALS.low,
    qcAutoFix: QUALITY_TOTALS.autoFix,
    qcQuarantine: QUALITY_TOTALS.quarantine,
    qcReupload: QUALITY_TOTALS.reupload,
    mineralCount,
    peakAu,
    demoHole: HOLE_CODES[0],
    faultCount: 3,
  };
}

