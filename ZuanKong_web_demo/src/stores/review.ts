import { computed, reactive } from "vue";
import dayjs from "dayjs";

// ============================================================
// 评审确认体系（演示评审用途）
//   - 确认的标识   ：每页状态徽标（待确认 / 已确认 / 有修改意见）
//   - 功能确认按钮 ：页内功能清单的逐项确认开关
//   - 修改意见窗口 ：FeedbackDialog 填写的评审意见
// ============================================================

export type PageKey = "structuring" | "quality" | "analysis" | "section";
export type ReviewStatus = "pending" | "approved" | "changes";
export type FeedbackKind = "suggestion" | "issue" | "praise";

export interface FeatureDef {
  id: string;
  label: string;
  desc: string;
}

export interface FeedbackItem {
  id: string;
  pageKey: PageKey;
  featureId?: string;
  kind: FeedbackKind;
  content: string;
  createdAt: string;
}

export interface PageReview {
  status: ReviewStatus;
  /** 逐项功能确认开关 */
  approvedFeatures: Record<string, boolean>;
  approvedAt?: string;
  feedback: FeedbackItem[];
}

export interface PageMeta {
  key: PageKey;
  label: string;
  route: string;
  features: FeatureDef[];
}

export const PAGES: PageMeta[] = [
  {
    key: "structuring",
    label: "数据集成与结构化",
    route: "/structuring",
    features: [
      { id: "multi-source-upload", label: "多源数据上传", desc: "手写扫描图 / Word / Excel / PDF 四类数据源" },
      { id: "ocr-parsing", label: "OCR 识别与解析动画", desc: "模拟识别进度与原文↔结构化对照" },
      { id: "three-tables", label: "三张标准表产出", desc: "钻孔位置表 / 钻孔形态表 / 采样化验表（岩性描述并入采样表）" },
      { id: "table-operations", label: "分页 · 排序 · 搜索 · 编辑", desc: "支持元素列切换（Au / Cu / Pb / Zn / CaF₂）" },
      { id: "dictionary", label: "术语词典归一", desc: "原始描述 → 标准术语映射" },
    ],
  },
  {
    key: "quality",
    label: "数据质量与异常治理",
    route: "/quality",
    features: [
      { id: "stats-dashboard", label: "数据统计看板", desc: "钻孔总数 / 总进尺 / 样品总数 / 完整度" },
      { id: "qc-checks", label: "11 项质检规则", desc: "fatal / high / medium / low 分级" },
      { id: "highlight-locate", label: "异常高亮定位", desc: "定位并高亮问题行 / 单元格" },
      { id: "repair-routes", label: "三条修复路线", desc: "自动修复 / 隔离留存 / 重新上传" },
      { id: "diff-preview", label: "修复前后对比", desc: "before / after diff 展示" },
    ],
  },
  {
    key: "analysis",
    label: "矿化分析与柱状图编绘",
    route: "/analysis",
    features: [
      { id: "mineral-zone", label: "矿化段识别", desc: "边界品位 / 夹石剔除厚度滑块 + 品位-深度曲线 + 疑似矿化段汇总" },
      { id: "evidence-scoring", label: "多证据评分", desc: "品位厚度 / 岩性 / 蚀变 / 矿物 / 构造 五证据" },
      { id: "column-chart", label: "钻孔柱状图", desc: "SVG 表头 / 表体 / 表尾，比例尺 1:200，导出 PDF / PNG" },
      { id: "aux-analysis", label: "辅助参考分析", desc: "富集比 / 特征强度 / 围岩" },
    ],
  },
  {
    key: "section",
    label: "勘探线剖面与三维重建",
    route: "/section",
    features: [
      { id: "section-view", label: "勘探线剖面图", desc: "多幅勘探线地质剖面图展示与切换" },
      { id: "fault-3d", label: "三维断层重建", desc: "Three.js 3D 场景，断层面 / 迹线 / 钻孔 / 岩心柱" },
      { id: "fault-review", label: "断层解释与人工审核", desc: "断层解释方案确认与修改意见" },
    ],
  },
];

export const STATUS_META: Record<ReviewStatus, { label: string; tone: string }> = {
  pending: { label: "待确认", tone: "slate" },
  approved: { label: "已确认", tone: "green" },
  changes: { label: "有修改意见", tone: "amber" },
};

function createPageReview(): PageReview {
  return { status: "pending", approvedFeatures: {}, feedback: [] };
}

function uid(): string {
  return `f-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

const state = reactive<{ pages: Record<PageKey, PageReview> }>({
  pages: {
    structuring: createPageReview(),
    quality: createPageReview(),
    analysis: createPageReview(),
    section: createPageReview(),
  },
});

// ============================================================
// 处理流程进度（全局步骤条）
//   current：当前高亮步骤（0-based）
//   reached：已到达的最远步骤（单调递增，用于标记 completed）
// ============================================================

export const WORKFLOW_INDEX = {
  structuring: 0,
  "quality-check": 1,
  mineralization: 2,
  section: 3,
} as const;

const stepProgress = reactive<{ current: number; reached: number }>({
  current: 0,
  reached: 0,
});

/** 设置当前高亮步骤，并把 reached 推进到至少给定值 */
function setStep(current: number, reached: number) {
  stepProgress.current = current;
  stepProgress.reached = Math.max(stepProgress.reached, reached);
}

/** 推进最远已到达步骤（用于"某步骤动作已完成"） */
function advanceStep(reached: number) {
  stepProgress.reached = Math.max(stepProgress.reached, reached);
}

function pageMeta(key: PageKey): PageMeta {
  return PAGES.find((p) => p.key === key)!;
}

function setPageStatus(key: PageKey, status: ReviewStatus) {
  state.pages[key].status = status;
  if (status === "approved") {
    state.pages[key].approvedAt = dayjs().format("YYYY-MM-DD HH:mm");
  }
}

function toggleFeatureApproval(key: PageKey, featureId: string) {
  const page = state.pages[key];
  page.approvedFeatures[featureId] = !page.approvedFeatures[featureId];
}

/** 页面功能已全部确认 */
function allFeaturesApproved(key: PageKey): boolean {
  const meta = pageMeta(key);
  return meta.features.every((f) => state.pages[key].approvedFeatures[f.id]);
}

function addFeedback(input: {
  pageKey: PageKey;
  featureId?: string;
  kind: FeedbackKind;
  content: string;
}) {
  const item: FeedbackItem = {
    id: uid(),
    pageKey: input.pageKey,
    featureId: input.featureId,
    kind: input.kind,
    content: input.content,
    createdAt: dayjs().format("YYYY-MM-DD HH:mm"),
  };
  state.pages[input.pageKey].feedback.unshift(item);
  // 有意见 → 状态改为「有修改意见」（便于评审方看到最新动作）
  setPageStatus(input.pageKey, "changes");
  return item;
}

function removeFeedback(key: PageKey, id: string) {
  const page = state.pages[key];
  page.feedback = page.feedback.filter((f) => f.id !== id);
}

function resetAll() {
  (["structuring", "quality", "analysis", "section"] as PageKey[]).forEach((key) => {
    state.pages[key] = createPageReview();
  });
  stepProgress.current = 0;
  stepProgress.reached = 0;
}

const overall = computed(() => {
  const byStatus: Record<ReviewStatus, number> = { pending: 0, approved: 0, changes: 0 };
  PAGES.forEach((p) => {
    byStatus[state.pages[p.key].status] += 1;
  });
  return {
    total: PAGES.length,
    approved: byStatus.approved,
    changes: byStatus.changes,
    pending: byStatus.pending,
  };
});

export function useReviewStore() {
  return {
    state,
    overall,
    pageMeta,
    setPageStatus,
    toggleFeatureApproval,
    allFeaturesApproved,
    addFeedback,
    removeFeedback,
    resetAll,
    stepProgress,
    setStep,
    advanceStep,
  };
}
