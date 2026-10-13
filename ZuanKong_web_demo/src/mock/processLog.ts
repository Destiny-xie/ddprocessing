// ============================================================
// 全局处理日志（成果交付 · 第三层：血缘日志）
//   行数 / 质控数字由真实 Mock 数据派生，保证与页面一致
// ============================================================

import { GLOBAL_STATS } from "./drillData";
import { QUALITY_TOTALS } from "./qualityData";

export type LogLevel = "info" | "success" | "warning" | "error";

export interface LogEntry {
  id: string;
  time: string;
  stage: string;
  action: string;
  detail: string;
  level: LogLevel;
}

export const PROCESS_LOG: LogEntry[] = [
  { id: "l1", time: "09:12:05", stage: "数据集成", action: "上传原始文件", detail: "总表.xlsx · 手写扫描图 ×3 · 化验报告.pdf ×2", level: "success" },
  { id: "l2", time: "09:12:41", stage: "数据集成", action: "OCR / 解析", detail: "扫描图文字识别完成，识别置信度 0.92", level: "info" },
  { id: "l3", time: "09:12:58", stage: "结构化", action: "生成三张标准表", detail: `钻孔位置表 ${GLOBAL_STATS.钻孔总数} 行 · 钻孔形态表 ${GLOBAL_STATS.孔段总数} 行 · 采样化验表 ${GLOBAL_STATS.样品总数} 行`, level: "success" },
  { id: "l4", time: "09:13:10", stage: "结构化", action: "术语词典归一", detail: "归一化 12 个词条，命中 448 次", level: "info" },
  { id: "l5", time: "09:13:22", stage: "质控", action: "运行 11 项质检", detail: `发现异常 ${QUALITY_TOTALS.total} 条（fatal ${QUALITY_TOTALS.fatal} / high ${QUALITY_TOTALS.high} / medium ${QUALITY_TOTALS.medium} / low ${QUALITY_TOTALS.low}）`, level: "warning" },
  { id: "l6", time: "09:13:35", stage: "质控", action: "分配修复路线", detail: `auto-fix ${QUALITY_TOTALS.autoFix} 条，quarantine ${QUALITY_TOTALS.quarantine} 条，reupload ${QUALITY_TOTALS.reupload} 条`, level: "success" },
  { id: "l7", time: "09:13:52", stage: "统计分析", action: "生成统计成果", detail: "孔深分布 / 样品长度分布 / 元素富集比", level: "info" },
  { id: "l8", time: "09:14:18", stage: "矿化段识别", action: "圈定疑似矿化段", detail: "ZK8701 圈定 4 段，最高 Au 4.51 g/t", level: "success" },
  { id: "l9", time: "09:14:30", stage: "图件生成", action: "编绘钻孔柱状图", detail: "ZK301 · ZK8701，比例尺 1:200", level: "success" },
  { id: "l10", time: "09:15:02", stage: "成果交付", action: "打包成果", detail: "导出 CSV 三表 + 统计报告 + 柱状图 PNG/PDF", level: "info" },
];

export const LOG_STAGES = ["数据集成", "结构化", "质控", "统计分析", "矿化段识别", "图件生成", "成果交付"];
