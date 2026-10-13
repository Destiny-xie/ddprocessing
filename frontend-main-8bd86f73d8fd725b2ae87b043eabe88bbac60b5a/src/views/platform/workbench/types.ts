import type { Component } from "vue";

export type WorkbenchStepId =
  | "upload"
  | "health-check"
  | "diurnal-correction"
  | "aircraft-compensation"
  | "line-cleaning"
  | "normal-field-correction"
  | "leveling"
  | "reduction-extension"
  | "map-compilation"
  | "data-check"
  | "preprocess"
  | "rtp-calc"
  | "continuation-calc"
  | "quality-assessment"
  | "result-generation";

export type WorkbenchStepStatus = "completed" | "current" | "pending" | "rejected";

export interface WorkbenchStepDefinition {
  id: WorkbenchStepId;
  label: string;
  icon: Component;
}

export interface WorkbenchStepView extends WorkbenchStepDefinition {
  status: WorkbenchStepStatus;
}

/** 后端可序列化的图标 key */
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

/** 指标项（纯数据，icon 为字符串 key） */
export interface WorkbenchMetricItem {
  label: string;
  value: string;
  theme: WorkbenchMetricTheme;
  icon: WorkbenchIconKey;
  /** 次级说明，如「已完成」「非平稳飞行段数据点」 */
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

/** 结果图 Tab */
export interface WorkbenchResultMapTab {
  id: string;
  label: string;
  recommended?: boolean;
}

/** 结果图缩略图 */
export interface WorkbenchResultMapThumbnail {
  id: string;
  label: string;
  recommended?: boolean;
}

/** 热力图网格单元：[列索引, 行索引, 数值] */
export type WorkbenchResultMapCell = [number, number, number];

/** 单个 Tab × 缩略图组合对应的热力图数据层 */
export interface WorkbenchResultMapLayer {
  tabId: string;
  thumbnailId: string;
  values: WorkbenchResultMapCell[];
}

/** 结果等值线图 payload */
export interface WorkbenchResultMapPayload {
  tabs: WorkbenchResultMapTab[];
  activeTabId?: string;
  thumbnails: WorkbenchResultMapThumbnail[];
  activeThumbnailId?: string;
  footerNote?: string;
  unit: string;
  valueMin: number;
  valueMax: number;
  xMin: number;
  xMax: number;
  yMin: number;
  yMax: number;
  /** 热力图列数 */
  cols: number;
  /** 热力图行数 */
  rows: number;
  /** 各 Tab × 缩略图组合的热力图数据 */
  layers: WorkbenchResultMapLayer[];
  /** 视觉主题：化极蓝 / 延拓绿 */
  theme?: "blue" | "green";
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

/** 原子内容片段（无 Card 标题，供 composite.children 使用） */
export type WorkbenchBlockContentItem =
  | { type: "metric-grid"; data: WorkbenchMetricGridPayload }
  | { type: "bullet-list"; data: WorkbenchBulletListPayload }
  | { type: "line-chart"; data: WorkbenchLineChartPayload }
  | { type: "comparison-chart"; data: WorkbenchComparisonChartPayload }
  | { type: "scatter-chart"; data: WorkbenchScatterChartPayload }
  | { type: "stats-table"; data: WorkbenchStatsTablePayload }
  | { type: "action-panel"; data: WorkbenchActionPanelPayload }
  | { type: "result-map"; data: WorkbenchResultMapPayload };

/** 内容组件类型 */
export type WorkbenchBlockType = WorkbenchBlockContentItem["type"] | "composite";

/** 区块布局跨度 */
export type WorkbenchBlockSpan = "full";

/** 区块：Card 标题 + 类型 + 纯数据 payload */
export type WorkbenchBlock =
  | ({
      id: string;
      title: string;
      subtitle?: string;
      span?: WorkbenchBlockSpan;
    } & WorkbenchBlockContentItem)
  | {
      id: string;
      type: "composite";
      title: string;
      subtitle?: string;
      span?: WorkbenchBlockSpan;
      children: WorkbenchBlockContentItem[];
    };

/** 页面级数据（后端 JSON 契约） */
export interface WorkbenchPageData {
  pageTitle: string;
  pageSubtitle?: string;
  /** 页头场景标签，如「磁干扰补偿」 */
  pageTag?: string;
  pageTagIcon?: WorkbenchIconKey;
  status?: WorkbenchStepStatus;
  statusLabel?: string;
  layout?: "single" | "two-column";
  /** 页面顶部步骤条（可选子集） */
  steps?: WorkbenchStepDefinition[];
  currentStep?: number;
  /** 全流程总步骤数（可与 steps 子集长度不同） */
  totalSteps?: number;
  blocks: WorkbenchBlock[];
}
