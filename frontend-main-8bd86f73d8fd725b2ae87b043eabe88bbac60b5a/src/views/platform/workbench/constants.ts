import {
  DataLine,
  Document,
  DocumentChecked,
  Grid,
  Magnet,
  Operation,
  Promotion,
  Scissor,
  Upload,
} from "@element-plus/icons-vue";
import type { WorkbenchStepDefinition } from "./types";

export const WORKBENCH_STEPS: WorkbenchStepDefinition[] = [
  { id: "upload", label: "数据上传", icon: Upload },
  { id: "health-check", label: "数据体检", icon: DocumentChecked },
  { id: "diurnal-correction", label: "日变校正", icon: DataLine },
  { id: "aircraft-compensation", label: "飞机磁干扰补偿", icon: Promotion },
  { id: "line-cleaning", label: "测线剪裁与清洗", icon: Scissor },
  { id: "normal-field-correction", label: "正常场校正", icon: Grid },
  { id: "leveling", label: "调平", icon: Operation },
  { id: "reduction-extension", label: "化极/延拓", icon: Magnet },
  { id: "map-compilation", label: "图件编制", icon: Document },
];
