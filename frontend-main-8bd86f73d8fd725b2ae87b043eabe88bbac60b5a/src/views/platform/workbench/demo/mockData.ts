import {
  Document,
  DocumentChecked,
  Magnet,
  Medal,
  Operation,
  Promotion,
  Scissor,
  TrendCharts,
} from "@element-plus/icons-vue";
import type {
  WorkbenchActionPanelPayload,
  WorkbenchComparisonChartPayload,
  WorkbenchLineChartPayload,
  WorkbenchMetricGridPayload,
  WorkbenchPageData,
  WorkbenchResultMapCell,
  WorkbenchResultMapLayer,
  WorkbenchScatterPoint,
  WorkbenchStepDefinition,
} from "../types";

export const demoCurrentStep = 2;

const DEMO_RESULT_MAP_GRID = { cols: 48, rows: 32 };

function seedFromId(id: string) {
  return id.split("").reduce((sum, char) => sum + char.charCodeAt(0), 0);
}

/** Demo 页专用：生成示例热力图网格数据 */
function buildDemoHeatmapValues(options: {
  cols: number;
  rows: number;
  valueMin: number;
  valueMax: number;
  seed: number;
}): WorkbenchResultMapCell[] {
  const values: WorkbenchResultMapCell[] = [];
  const range = options.valueMax - options.valueMin;

  for (let x = 0; x < options.cols; x += 1) {
    for (let y = 0; y < options.rows; y += 1) {
      const nx = x / options.cols;
      const ny = y / options.rows;
      const anomaly =
        Math.sin((nx - 0.42) * 14 + options.seed * 0.1) *
          Math.cos((ny - 0.55) * 11 + options.seed * 0.08) *
          0.55 +
        Math.sin((nx + 0.2) * 9) * Math.cos((ny - 0.3) * 8) * 0.25;
      const value = options.valueMin + range * (0.5 + anomaly * 0.45);
      values.push([x, y, Number(value.toFixed(1))]);
    }
  }

  return values;
}

function buildDemoResultMapLayers(options: {
  tabs: { id: string }[];
  thumbnails: { id: string }[];
  valueMin: number;
  valueMax: number;
  baseSeed?: number;
}): WorkbenchResultMapLayer[] {
  const { cols, rows } = DEMO_RESULT_MAP_GRID;

  return options.tabs.flatMap((tab) =>
    options.thumbnails.map((thumbnail) => ({
      tabId: tab.id,
      thumbnailId: thumbnail.id,
      values: buildDemoHeatmapValues({
        cols,
        rows,
        valueMin: options.valueMin,
        valueMax: options.valueMax,
        seed: (options.baseSeed ?? 0) + seedFromId(tab.id) + seedFromId(thumbnail.id),
      }),
    }))
  );
}

/** 测线清洗页步骤条（设计稿子集） */
export const demoLineCleaningSteps: WorkbenchStepDefinition[] = [
  { id: "aircraft-compensation", label: "飞机磁干扰补偿", icon: Promotion },
  { id: "line-cleaning", label: "测线剪裁与清洗", icon: Scissor },
  { id: "map-compilation", label: "异常图生成", icon: Document },
];

/** 化极 / 延拓页内任务步骤（设计稿 5 步） */
export const demoRtpTaskSteps: WorkbenchStepDefinition[] = [
  { id: "data-check", label: "数据检查", icon: DocumentChecked },
  { id: "preprocess", label: "预处理", icon: Operation },
  { id: "rtp-calc", label: "化极计算", icon: Magnet },
  { id: "quality-assessment", label: "质量评估", icon: Medal },
  { id: "result-generation", label: "结果生成", icon: Document },
];

export const demoContinuationTaskSteps: WorkbenchStepDefinition[] = [
  { id: "data-check", label: "数据检查", icon: DocumentChecked },
  { id: "preprocess", label: "预处理", icon: Operation },
  { id: "continuation-calc", label: "延拓计算", icon: TrendCharts },
  { id: "quality-assessment", label: "质量评估", icon: Medal },
  { id: "result-generation", label: "结果生成", icon: Document },
];

function buildSurveyLinePoints(options: {
  lineCount: number;
  pointsPerLine: number;
  lngMin: number;
  lngMax: number;
  latStart: number;
  latSpacing: number;
  trimRatio?: number;
}): { original: WorkbenchScatterPoint[]; corrected: WorkbenchScatterPoint[] } {
  const {
    lineCount,
    pointsPerLine,
    lngMin,
    lngMax,
    latStart,
    latSpacing,
    trimRatio = 0.08,
  } = options;
  const original: WorkbenchScatterPoint[] = [];
  const corrected: WorkbenchScatterPoint[] = [];
  const trimCount = Math.floor(pointsPerLine * trimRatio);

  for (let line = 0; line < lineCount; line += 1) {
    const lat = latStart + line * latSpacing;
    const wobble = Math.sin(line * 1.7) * 0.0004;

    for (let point = 0; point < pointsPerLine; point += 1) {
      const ratio = point / (pointsPerLine - 1);
      const lng = lngMin + (lngMax - lngMin) * ratio;
      const latOffset = Math.sin(ratio * Math.PI * 4 + line) * 0.00015 + wobble;
      original.push({ lng, lat: lat + latOffset });
    }

    for (let point = trimCount; point < pointsPerLine - trimCount; point += 1) {
      const ratio = point / (pointsPerLine - 1);
      const lng = lngMin + (lngMax - lngMin) * ratio;
      const latOffset = Math.sin(ratio * Math.PI * 4 + line) * 0.00012 + wobble * 0.6;
      corrected.push({ lng, lat: lat + latOffset });
    }
  }

  return { original, corrected };
}

const lineCleaningScatter = buildSurveyLinePoints({
  lineCount: 4,
  pointsPerLine: 10,
  lngMin: 119.745,
  lngMax: 119.78,
  latStart: 28.532,
  latSpacing: 0.0016,
  trimRatio: 0.1,
});

/** 测线剪裁与清洗完整页面 mock（对齐设计稿） */
export const demoLineCleaningPage: WorkbenchPageData = {
  pageTitle: "测线剪裁与清洗",
  pageSubtitle: "航向校正后测线已完成批量清洗，结果满足后续异常图生成要求。",
  status: "completed",
  statusLabel: "已完成",
  layout: "two-column",
  steps: demoLineCleaningSteps,
  currentStep: 1,
  blocks: [
    {
      id: "summary",
      type: "metric-grid",
      title: "执行摘要",
      subtitle: "麻铺地区 14 架次航向校正后测线已完成批量清洗",
      data: {
        columns: 2,
        items: [
          {
            label: "总体进度",
            value: "100%",
            hint: "已完成",
            theme: "green",
            icon: "circleCheckFilled",
            progress: 100,
          },
          {
            label: "删除点数",
            value: "11,549",
            hint: "非平稳飞行段数据点",
            theme: "orange",
            icon: "delete",
          },
          {
            label: "清洗率",
            value: "10.08%",
            hint: "已满足网格化输入条件",
            theme: "green",
            icon: "magicStick",
          },
          {
            label: "下一步建议",
            value: "进入异常图生成",
            hint: "可按流程继续推进",
            theme: "blue",
            icon: "aim",
          },
        ],
      },
    },
    {
      id: "conclusion",
      type: "bullet-list",
      title: "执行结论",
      subtitle: "基于批量清洗统计与质检规则。",
      data: {
        variant: "numbered",
        items: [
          "已自动识别并裁切测线两端与转弯段，删除非平稳飞行数据点 11,549 个。",
          "剩余测线点密度与分布满足网格化与异常图编制要求，离群点已剔除。",
          "14 架次清洗结果一致，建议按当前参数进入异常图生成步骤。",
          "输入输出文件已归档，可追溯至原始航磁批次与架次编号。",
        ],
      },
    },
    {
      id: "line-operations",
      type: "composite",
      title: "测线操作",
      subtitle: "原始测线与修正测线 · 空间散点",
      span: "full",
      children: [
        {
          type: "action-panel",
          data: {
            actions: [
              { id: "marquee-delete", label: "框选删除", type: "default", icon: "crop" },
              { id: "clear-selection", label: "清空选区", type: "default", icon: "refresh" },
              { id: "restore-original", label: "恢复原始", type: "default", icon: "document" },
              {
                id: "save-revised",
                label: "保存修订测线",
                type: "primary",
                icon: "folderOpened",
              },
            ],
          },
        },
        {
          type: "scatter-chart",
          data: {
            xLabel: "经度 (°E)",
            yLabel: "纬度 (°N)",
            xMin: 119.744,
            xMax: 119.781,
            yMin: 28.53,
            yMax: 28.556,
            series: [
              {
                name: "原始测线",
                symbol: "circle",
                color: "#2f6bff",
                points: lineCleaningScatter.original,
              },
              {
                name: "修正测线",
                symbol: "triangle",
                color: "#f59e0b",
                points: lineCleaningScatter.corrected,
              },
            ],
          },
        },
      ],
    },
  ],
};

const fluxgateChartTimes = ["00:00", "06:00", "12:00", "18:00", "24:00"];

/** 飞机磁干扰补偿完整页面 mock（对齐设计稿） */
export const demoAircraftCompensationPage: WorkbenchPageData = {
  pageTitle: "飞机磁干扰补偿",
  pageTag: "磁干扰补偿",
  pageTagIcon: "promotion",
  status: "completed",
  statusLabel: "已完成",
  layout: "two-column",
  blocks: [
    {
      id: "summary",
      type: "metric-grid",
      title: "航向校正摘要",
      data: {
        columns: 2,
        items: [
          { label: "当前结论", value: "补偿效果显著", theme: "green", icon: "circleCheckFilled" },
          { label: "补偿改善率 IR", value: "14.9", theme: "blue", icon: "dataLine" },
          { label: "剩余磁干扰", value: "0.077 nT", theme: "orange", icon: "compass" },
          { label: "范围", value: "14 架次批量执行", theme: "slate", icon: "promotion" },
        ],
      },
    },
    {
      id: "conclusion",
      type: "bullet-list",
      title: "执行结论",
      subtitle: "当前补偿结果满足继续批量执行的判断",
      data: {
        items: [
          "补偿改善率 IR 约为 14.9，说明飞机磁干扰已被显著削弱，当前 Tolles-Lawson 模型与参数组合有效。",
          "剩余磁干扰 0.077 nT 处于可接受范围，建议继续沿用当前补偿参数进入后续测线清洗。",
        ],
        variant: "info",
      },
    },
    {
      id: "fluxgate-chart",
      type: "comparison-chart",
      title: "磁通门校正对比图",
      subtitle: "补偿后信号波动显著收敛，背景场一致性提升",
      data: {
        unit: "nT",
        yMin: 46900,
        yMax: 48600,
        yStep: 200,
        series: [
          {
            name: "补偿前 Fluxgate_TF0",
            style: "dashed",
            color: "#a8c4ff",
            points: fluxgateChartTimes.map((time, index) => ({
              time,
              value: [47280, 48380, 47450, 47960, 47710][index],
            })),
          },
          {
            name: "补偿后 FluxgateTF_cali_filter",
            style: "solid",
            color: "#2f6bff",
            points: fluxgateChartTimes.map((time, index) => ({
              time,
              value: [47682, 47694, 47685, 47691, 47690][index],
            })),
          },
        ],
      },
    },
    {
      id: "optical-chart",
      type: "comparison-chart",
      title: "光泵校正对比图",
      subtitle: "补偿后趋势更平稳，残余干扰进一步降低",
      data: {
        unit: "nT",
        yMin: 47400,
        yMax: 49200,
        yStep: 200,
        series: [
          {
            name: "补偿前 MagDC",
            style: "dashed",
            color: "#a8c4ff",
            points: fluxgateChartTimes.map((time, index) => ({
              time,
              value: [47820, 49120, 47640, 48740, 48350][index],
            })),
          },
          {
            name: "补偿后 Rb_comp_filter",
            style: "solid",
            color: "#2f6bff",
            points: fluxgateChartTimes.map((time, index) => ({
              time,
              value: [48308, 48314, 48306, 48311, 48310][index],
            })),
          },
        ],
      },
    },
    {
      id: "recommendations",
      type: "bullet-list",
      title: "推荐动作",
      data: {
        items: [
          "建议继续沿用当前 Tolles-Lawson 参数组合，批量执行航向校正。",
          "质量检查通过后，可进入测线清洗与异常图编制流程。",
        ],
        variant: "primary",
      },
    },
    {
      id: "next-steps",
      type: "action-panel",
      title: "下一步操作",
      data: {
        actions: [
          { id: "enter-line-cleaning", label: "进入测线清洗", type: "primary", icon: "magicStick" },
          { id: "view-comparison", label: "查看补偿对比", type: "default", icon: "trendCharts" },
          { id: "enter-expert", label: "进入专家工作台", type: "default", icon: "user" },
        ],
      },
    },
  ],
};

/** 日变改正完整页面 mock（后端 JSON 契约示例） */
export const demoDiurnalPage: WorkbenchPageData = {
  pageTitle: "日变改正",
  status: "completed",
  statusLabel: "已完成",
  layout: "two-column",
  blocks: [
    {
      id: "summary",
      type: "metric-grid",
      title: "日变改正摘要",
      data: {
        columns: 2,
        items: [
          { label: "当前结论", value: "改正效果良好", theme: "green", icon: "medal" },
          { label: "磁活动等级", value: "平静", theme: "blue", icon: "dataLine" },
          { label: "日变基值", value: "49400.4 nT", theme: "orange", icon: "compass" },
          { label: "改正架次", value: "38 架", theme: "slate", icon: "promotion" },
        ],
      },
    },
    {
      id: "conclusion",
      type: "bullet-list",
      title: "执行结论",
      subtitle: "当前改正结果满足后续处理判断",
      data: {
        items: [
          "当前地磁活动等级为平静，当前批次适合采用标准日变改正链路。",
          "时变背景分量已有有效削弱，改正结果可直接作为航向校正输入。",
        ],
        variant: "info",
      },
    },
    {
      id: "base-chart",
      type: "line-chart",
      title: "日变基站曲线图",
      subtitle: "地磁活动等级：平静",
      data: {
        legend: "日变基值 49400.4 nT（均值）",
        baseValue: 49400.4,
        unit: "nT",
        yMin: 48000,
        yMax: 49600,
        yStep: 400,
        points: [
          { time: "00:00", value: 48980 },
          { time: "04:00", value: 48320 },
          { time: "08:00", value: 49020 },
          { time: "12:00", value: 49560 },
          { time: "16:00", value: 49420 },
          { time: "24:00", value: 48350 },
        ],
      },
    },
    {
      id: "comparison-chart",
      type: "comparison-chart",
      title: "日变改正对比图",
      subtitle: "日变时变分量被抑制，背景场一致性提升",
      data: {
        unit: "nT",
        yMin: 49390,
        yMax: 49420,
        yStep: 5,
        series: [
          {
            name: "校正前 Mag0",
            style: "dashed",
            points: [
              { time: "00:00", value: 49412 },
              { time: "06:00", value: 49405 },
              { time: "12:00", value: 49418 },
              { time: "18:00", value: 49398 },
              { time: "24:00", value: 49410 },
            ],
          },
          {
            name: "校正后 MagDC",
            style: "solid",
            points: [
              { time: "00:00", value: 49401 },
              { time: "06:00", value: 49400 },
              { time: "12:00", value: 49402 },
              { time: "18:00", value: 49401 },
              { time: "24:00", value: 49400 },
            ],
          },
        ],
      },
    },
    {
      id: "stats",
      type: "metric-grid",
      title: "改正前后统计",
      data: {
        columns: 4,
        items: [
          { label: "校正前 RMS", value: "2.792 nT", theme: "blue", icon: "dataLine" },
          { label: "校正后 RMS", value: "2.185 nT", theme: "green", icon: "dataLine" },
          { label: "平均值变化", value: "-1.27 nT", theme: "orange", icon: "trendCharts" },
          {
            label: "当前质量结论",
            value: "未引入额外噪声",
            theme: "slate",
            icon: "circleCheckFilled",
          },
        ],
      },
    },
    {
      id: "actions",
      type: "composite",
      title: "推荐动作",
      children: [
        {
          type: "bullet-list",
          data: {
            items: ["建议按当前参数继续进入飞机磁干扰补偿。", "质量通过后可直接进入后续处理流程。"],
            variant: "primary",
          },
        },
        {
          type: "action-panel",
          data: {
            actions: [
              {
                id: "enter-aircraft",
                label: "进入飞机磁干扰补偿",
                type: "primary",
                icon: "promotion",
              },
              {
                id: "view-comparison",
                label: "查看改正对比",
                type: "default",
                icon: "trendCharts",
              },
              { id: "enter-expert", label: "进入专家工作台", type: "default", icon: "user" },
            ],
          },
        },
      ],
    },
  ],
};

/** 化极完整页面 mock（设计稿左栏，独立页面） */
export const demoRtpPage: WorkbenchPageData = {
  pageTitle: "化极",
  status: "completed",
  statusLabel: "已完成",
  layout: "two-column",
  steps: demoRtpTaskSteps,
  currentStep: 2,
  blocks: [
    {
      id: "summary",
      type: "metric-grid",
      title: "执行摘要",
      data: {
        columns: 2,
        items: [
          { label: "化极方法", value: "FFT 正则化", theme: "blue", icon: "dataLine" },
          { label: "磁倾角", value: "48.7°", theme: "blue", icon: "compass" },
          { label: "磁偏角", value: "-5.1°", theme: "slate", icon: "compass" },
          { label: "网格间距", value: "50 m", theme: "slate", icon: "aim" },
          {
            label: "质量状态",
            value: "良好",
            hint: "满足后续解释要求",
            theme: "green",
            icon: "circleCheckFilled",
          },
        ],
      },
    },
    {
      id: "conclusion",
      type: "bullet-list",
      title: "执行结论",
      data: {
        variant: "info",
        items: [
          "化极处理后，磁异常中心更加集中，异常形态对称性提升，几何特征更容易解释，结果可用于后续地质解释与成图分析。",
        ],
      },
    },
    {
      id: "result-map",
      type: "result-map",
      title: "结果图",
      span: "full",
      data: {
        tabs: [
          { id: "rtp-contour", label: "化极后等值线图", recommended: true },
          { id: "rtp-compare", label: "化极前后对比" },
          { id: "rtp-delta", label: "前后对比（ΔT）" },
        ],
        activeTabId: "rtp-contour",
        thumbnails: [
          { id: "before", label: "化极前 ΔT（原始）" },
          { id: "after", label: "化极后 ΔT", recommended: true },
        ],
        activeThumbnailId: "after",
        unit: "nT",
        valueMin: -700,
        valueMax: 780,
        xMin: 475000,
        xMax: 478000,
        yMin: 3152500,
        yMax: 3154000,
        theme: "blue",
        cols: DEMO_RESULT_MAP_GRID.cols,
        rows: DEMO_RESULT_MAP_GRID.rows,
        layers: buildDemoResultMapLayers({
          tabs: [{ id: "rtp-contour" }, { id: "rtp-compare" }, { id: "rtp-delta" }],
          thumbnails: [{ id: "before" }, { id: "after" }],
          valueMin: -700,
          valueMax: 780,
          baseSeed: 11,
        }),
      },
    },
    {
      id: "actions",
      type: "action-panel",
      title: "推荐动作",
      span: "full",
      data: {
        actions: [
          { id: "enter-map-compilation", label: "进入图件编制", type: "primary", icon: "document" },
          { id: "view-rtp-compare", label: "查看前后对比", type: "default", icon: "trendCharts" },
          { id: "view-quality", label: "查看质量说明", type: "default", icon: "circleCheckFilled" },
        ],
      },
    },
  ],
};

/** 延拓完整页面 mock（设计稿右栏，独立页面） */
export const demoContinuationPage: WorkbenchPageData = {
  pageTitle: "延拓",
  status: "completed",
  statusLabel: "已完成",
  layout: "two-column",
  steps: demoContinuationTaskSteps,
  currentStep: 2,
  blocks: [
    {
      id: "summary",
      type: "metric-grid",
      title: "执行摘要",
      data: {
        columns: 2,
        items: [
          {
            label: "当前推荐高度",
            value: "300 m",
            hint: "解释分析推荐",
            theme: "green",
            icon: "aim",
          },
          {
            label: "已生成高度",
            value: "100 / 300 / 500 / 1000 m",
            theme: "blue",
            icon: "dataLine",
          },
          {
            label: "噪声抑制",
            value: "明显",
            theme: "green",
            icon: "magicStick",
          },
          {
            label: "深部趋势",
            value: "更清晰",
            theme: "green",
            icon: "trendCharts",
          },
        ],
      },
    },
    {
      id: "conclusion",
      type: "bullet-list",
      title: "执行结论",
      data: {
        variant: "info",
        items: [
          "延拓处理有效抑制浅部高频异常，增强区域背景与深部趋势，不同高度结果可用于多尺度解释对比，推荐采用 300 m 高度进行解释分析。",
        ],
      },
    },
    {
      id: "result-map",
      type: "result-map",
      title: "结果图",
      span: "full",
      data: {
        tabs: [
          { id: "height-300", label: "推荐高度：300 m 等值线图", recommended: true },
          { id: "height-compare", label: "高度对比" },
        ],
        activeTabId: "height-300",
        thumbnails: [
          { id: "h100", label: "100 m" },
          { id: "h300", label: "300 m", recommended: true },
          { id: "h500", label: "500 m" },
          { id: "h1000", label: "1000 m" },
        ],
        activeThumbnailId: "h300",
        footerNote: "高度越大：浅部细节逐渐减少，区域背景与深部趋势更清晰。",
        unit: "nT",
        valueMin: -325,
        valueMax: 440,
        xMin: 475000,
        xMax: 478000,
        yMin: 3152500,
        yMax: 3154000,
        theme: "green",
        cols: DEMO_RESULT_MAP_GRID.cols,
        rows: DEMO_RESULT_MAP_GRID.rows,
        layers: buildDemoResultMapLayers({
          tabs: [{ id: "height-300" }, { id: "height-compare" }],
          thumbnails: [{ id: "h100" }, { id: "h300" }, { id: "h500" }, { id: "h1000" }],
          valueMin: -325,
          valueMax: 440,
          baseSeed: 23,
        }),
      },
    },
    {
      id: "actions",
      type: "action-panel",
      title: "推荐动作",
      span: "full",
      data: {
        actions: [
          {
            id: "view-height-compare",
            label: "查看高度对比",
            type: "default",
            icon: "trendCharts",
          },
          {
            id: "confirm-height-300",
            label: "确认采用 300 m",
            type: "primary",
            icon: "circleCheckFilled",
          },
          { id: "view-params-quality", label: "查看参数与质量", type: "default", icon: "dataLine" },
        ],
      },
    },
  ],
};

const [summaryBlock, conclusionBlock, baseChartBlock, comparisonBlock, , actionsBlock] =
  demoDiurnalPage.blocks;

export const demoSummaryItems = (
  summaryBlock as Extract<typeof summaryBlock, { type: "metric-grid" }>
).data.items;

/** 原子组件 demo 用数据 */
export const demoMetricCardItem = demoSummaryItems[0];

/** WorkbenchMetricGrid 独立 demo 数据（与 JSON 页面 blocks 解耦） */
export const demoMetricGridPayload: WorkbenchMetricGridPayload = {
  columns: 2,
  items: [
    { label: "处理批次", value: "2024-Q3-航磁-07", theme: "blue", icon: "dataLine" },
    { label: "有效测线", value: "128 条", theme: "green", icon: "promotion" },
    { label: "数据完整率", value: "99.2%", theme: "orange", icon: "trendCharts" },
    { label: "质检状态", value: "已通过", theme: "slate", icon: "circleCheckFilled" },
  ],
};

export const demoBulletListItems = (
  conclusionBlock as Extract<typeof conclusionBlock, { type: "bullet-list" }>
).data.items;

export const demoLineChartPayload: WorkbenchLineChartPayload = (
  baseChartBlock as Extract<typeof baseChartBlock, { type: "line-chart" }>
).data;

export const demoComparisonChartPayload: WorkbenchComparisonChartPayload = (
  comparisonBlock as Extract<typeof comparisonBlock, { type: "comparison-chart" }>
).data;

const demoActionPanelBlock = (
  actionsBlock as Extract<typeof actionsBlock, { type: "composite" }>
).children.find(
  (child): child is { type: "action-panel"; data: WorkbenchActionPanelPayload } =>
    child.type === "action-panel"
);
if (!demoActionPanelBlock) {
  throw new Error("demoDiurnalPage actions block missing action-panel child");
}

export const demoActionPanelPayload: WorkbenchActionPanelPayload = demoActionPanelBlock.data;

export const demoStatsTablePayload = {
  columns: ["指标名称", "数值", "单位 / 备注"],
  rows: [
    ["最大值", "49,407.62", "nT"],
    ["最大值时刻", "05:48:08", "HH:MM:SS"],
    ["最小值", "49,391.55", "nT"],
    ["最小值时刻", "03:51:38", "HH:MM:SS"],
    ["日变基值", "49,400.4", "nT（均值法）"],
  ],
};
