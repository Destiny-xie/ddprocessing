import type { Component } from "vue";

// ============================================================
// Workbench 组件类型（从 frontend-main 移植，按钻孔数据处理域裁剪）
// ============================================================

export type WorkbenchStepId =
  | "structuring"
  | "quality-check"
  | "mineralization"
  | "section";

export type WorkbenchStepStatus = "completed" | "current" | "pending" | "rejected";

export interface WorkbenchStepDefinition {
  id: WorkbenchStepId;
  label: string;
  icon: Component;
}

export interface WorkbenchStepView extends WorkbenchStepDefinition {
  status: WorkbenchStepStatus;
}

/** 可序列化的图标 key（与 utils/icons.ts 的映射保持一致） */
export type WorkbenchIconKey =
  | "medal"
  | "dataLine"
  | "compass"
  | "promotion"
  | "trendCharts"
  | "user"
  | "circleCheckFilled"
  | "circleCloseFilled"
  | "magicStick"
  | "delete"
  | "aim"
  | "document"
  | "refresh"
  | "crop"
  | "folderOpened"
  | "operation"
  | "calendar";

/** 指标卡片主题色 */
export type WorkbenchMetricTheme = "green" | "blue" | "orange" | "slate" | "red";

/** 指标项 */
export interface WorkbenchMetricItem {
  label: string;
  value: string;
  theme: WorkbenchMetricTheme;
  icon: WorkbenchIconKey;
  hint?: string;
  /** 0–100，展示环形进度 */
  progress?: number;
}

/** 指标网格 payload */
export interface WorkbenchMetricGridPayload {
  columns?: 2 | 4;
  items: WorkbenchMetricItem[];
}

/** 要点列表样式 */
export type WorkbenchBulletVariant = "info" | "primary" | "numbered";

/** 要点列表 payload */
export interface WorkbenchBulletListPayload {
  items: string[];
  variant?: WorkbenchBulletVariant;
}

/** 折线图数据点 */
export interface WorkbenchChartPoint {
  time: string;
  value: number;
}

/** 单系列折线图 payload */
export interface WorkbenchLineChartPayload {
  legend?: string;
  baseValue: number;
  unit: string;
  yMin: number;
  yMax: number;
  yStep: number;
  points: WorkbenchChartPoint[];
}

/** 对比折线图系列 */
export interface WorkbenchComparisonSeries {
  name: string;
  style: "solid" | "dashed";
  color?: string;
  points: WorkbenchChartPoint[];
}

/** 对比折线图 payload */
export interface WorkbenchComparisonChartPayload {
  unit: string;
  yMin: number;
  yMax: number;
  yStep: number;
  series: WorkbenchComparisonSeries[];
}

/** 统计表格 payload */
export interface WorkbenchStatsTablePayload {
  columns: string[];
  rows: string[][];
}

/** 操作按钮 */
export interface WorkbenchActionButton {
  id: string;
  label: string;
  type: "primary" | "default";
  icon?: WorkbenchIconKey;
}

/** 推荐动作 payload */
export interface WorkbenchActionPanelPayload {
  actions: WorkbenchActionButton[];
}

/** 空间散点 */
export interface WorkbenchScatterPoint {
  lng: number;
  lat: number;
}

/** 散点图系列 */
export interface WorkbenchScatterSeries {
  name: string;
  symbol?: "circle" | "triangle";
  color?: string;
  points: WorkbenchScatterPoint[];
}

/** 空间散点图 payload */
export interface WorkbenchScatterChartPayload {
  xLabel: string;
  yLabel: string;
  xMin: number;
  xMax: number;
  yMin: number;
  yMax: number;
  series: WorkbenchScatterSeries[];
}
