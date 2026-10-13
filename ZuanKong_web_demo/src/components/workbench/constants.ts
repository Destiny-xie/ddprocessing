import {
  Upload,
  DocumentChecked,
  Aim,
  Picture,
} from "@element-plus/icons-vue";
import type { WorkbenchStepDefinition } from "./types";

/** 钻孔数据处理 Agent 全局处理流程（4 页 × 4 步） */
export const WORKBENCH_STEPS: WorkbenchStepDefinition[] = [
  { id: "structuring", label: "数据集成与结构化", icon: Upload },
  { id: "quality-check", label: "数据质量与异常治理", icon: DocumentChecked },
  { id: "mineralization", label: "矿化分析与柱状图编绘", icon: Aim },
  { id: "section", label: "勘探线剖面与三维重建", icon: Picture },
];
