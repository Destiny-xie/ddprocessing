import {
  Aim,
  Calendar,
  CircleCheckFilled,
  CircleCloseFilled,
  Compass,
  Crop,
  DataLine,
  Delete,
  Document,
  FolderOpened,
  MagicStick,
  Medal,
  Operation,
  Promotion,
  Refresh,
  TrendCharts,
  User,
} from "@element-plus/icons-vue";
import type { Component } from "vue";
import type { WorkbenchIconKey } from "../types";

const ICON_MAP: Record<WorkbenchIconKey, Component> = {
  medal: Medal,
  dataLine: DataLine,
  compass: Compass,
  promotion: Promotion,
  trendCharts: TrendCharts,
  user: User,
  circleCheckFilled: CircleCheckFilled,
  circleCloseFilled: CircleCloseFilled,
  magicStick: MagicStick,
  delete: Delete,
  aim: Aim,
  document: Document,
  refresh: Refresh,
  crop: Crop,
  folderOpened: FolderOpened,
  operation: Operation,
  calendar: Calendar,
};

const DEFAULT_WORKBENCH_ICON = Document;

export function resolveWorkbenchIcon(key?: WorkbenchIconKey | string): Component {
  if (!key) return DEFAULT_WORKBENCH_ICON;
  return ICON_MAP[key as WorkbenchIconKey] ?? DEFAULT_WORKBENCH_ICON;
}
