<template>
  <div class="workbench-demo">
    <aside class="workbench-demo__nav">
      <h2 class="workbench-demo__nav-title">组件列表</h2>
      <nav class="workbench-demo__nav-list">
        <a
          v-for="item in navList"
          :key="item.id"
          href="javascript:void(0)"
          class="workbench-demo__nav-item"
          @click.prevent="scrollToSection(item.id)"
        >
          {{ item.name }}
        </a>
      </nav>
    </aside>

    <main class="workbench-demo__main">
      <header class="workbench-demo__header">
        <h1>Workbench 组件 Demo</h1>
        <p>Card 与内容组件分离，页面由后端 JSON blocks 驱动。</p>
      </header>

      <section id="json-driven-page" class="workbench-demo__section">
        <div class="workbench-demo__section-head">
          <h3>JSON 驱动页面预览</h3>
          <code>WorkbenchPageLayout + blocks[]</code>
          <p>切换下方场景，查看后端 JSON 驱动的完整页面效果。</p>
        </div>
        <div class="workbench-demo__page-switch">
          <el-radio-group v-model="activePageKey" size="default">
            <el-radio-button value="line-cleaning">测线剪裁与清洗</el-radio-button>
            <el-radio-button value="aircraft">飞机磁干扰补偿</el-radio-button>
            <el-radio-button value="diurnal">日变改正</el-radio-button>
            <el-radio-button value="rtp">化极</el-radio-button>
            <el-radio-button value="continuation">延拓</el-radio-button>
          </el-radio-group>
          <el-button type="primary" plain @click="mockDataVisible = true">查看 Mock 数据</el-button>
        </div>
        <div class="workbench-demo__preview workbench-demo__preview--page">
          <WorkbenchPageLayout :page="activePage" @action-click="handleActionClick" />
        </div>
      </section>

      <section
        v-for="item in componentList"
        :id="item.id"
        :key="item.id"
        class="workbench-demo__section"
      >
        <div class="workbench-demo__section-head">
          <h3>{{ item.name }}</h3>
          <code>{{ item.path }}</code>
          <p>{{ item.desc }}</p>
        </div>
        <div class="workbench-demo__preview">
          <WorkbenchSection
            v-if="item.wrapSection"
            :title="item.sectionTitle"
            :subtitle="item.sectionSubtitle"
          >
            <component :is="item.component" v-bind="item.props" v-on="item.listeners ?? {}" />
          </WorkbenchSection>
          <component :is="item.component" v-else v-bind="item.props" v-on="item.listeners ?? {}" />
        </div>
      </section>
    </main>

    <el-drawer v-model="mockDataVisible" title="Mock 数据" size="560px" destroy-on-close>
      <div class="workbench-demo__mock-toolbar">
        <span class="workbench-demo__mock-scene">{{ activePageKey }}</span>
        <el-button size="small" @click="copyMockData">复制 JSON</el-button>
      </div>
      <pre class="workbench-demo__mock-json">{{ activePageJson }}</pre>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import type { Component } from "vue";
import { useClipboard } from "@vueuse/core";
import { ElMessage } from "element-plus";
import WorkbenchSection from "./components/WorkbenchSection.vue";
import WorkbenchPageLayout from "./components/WorkbenchPageLayout.vue";
import WorkbenchMetricCard from "./components/WorkbenchMetricCard.vue";
import WorkbenchStatsTable from "./components/WorkbenchStatsTable.vue";
import WorkbenchBulletList from "./components/WorkbenchBulletList.vue";
import WorkbenchMetricGrid from "./components/WorkbenchMetricGrid.vue";
import WorkbenchLineChart from "./components/WorkbenchLineChart.vue";
import WorkbenchActionButtons from "./components/WorkbenchActionButtons.vue";
import WorkbenchStepBar from "./components/WorkbenchStepBar.vue";
import DemoWorkbenchSection from "./demo/DemoWorkbenchSection.vue";
import DemoWorkbenchStepItem from "./demo/DemoWorkbenchStepItem.vue";
import DemoWorkbenchStepConnector from "./demo/DemoWorkbenchStepConnector.vue";
import {
  demoActionPanelPayload,
  demoAircraftCompensationPage,
  demoBulletListItems,
  demoComparisonChartPayload,
  demoContinuationPage,
  demoCurrentStep,
  demoDiurnalPage,
  demoLineCleaningPage,
  demoLineChartPayload,
  demoMetricCardItem,
  demoMetricGridPayload,
  demoRtpPage,
  demoStatsTablePayload,
} from "./demo/mockData";

const pageMockMap = {
  "line-cleaning": demoLineCleaningPage,
  aircraft: demoAircraftCompensationPage,
  diurnal: demoDiurnalPage,
  rtp: demoRtpPage,
  continuation: demoContinuationPage,
} as const;

type PageMockKey = keyof typeof pageMockMap;

const activePageKey = ref<PageMockKey>("line-cleaning");
const activePage = computed(() => pageMockMap[activePageKey.value]);
const mockDataVisible = ref(false);
const activePageJson = computed(() => JSON.stringify(activePage.value, null, 2));
const { copy } = useClipboard({ source: activePageJson });

async function copyMockData() {
  await copy();
  ElMessage.success("已复制到剪贴板");
}

function handleActionClick(id: string) {
  ElMessage.info(`action-click: ${id}`);
}

function scrollToSection(id: string) {
  document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
}

interface DemoItem {
  id: string;
  name: string;
  path: string;
  desc: string;
  component: Component;

  props?: Record<string, any>;
  listeners?: Record<string, (_actionId: string) => void>;
  wrapSection?: boolean;
  sectionTitle?: string;
  sectionSubtitle?: string;
}

const navList = [
  { id: "json-driven-page", name: "JSON 驱动页面预览" },
  { id: "workbench-section", name: "WorkbenchSection" },
  { id: "workbench-metric-card", name: "WorkbenchMetricCard" },
  { id: "workbench-stats-table", name: "WorkbenchStatsTable" },
  { id: "workbench-bullet-list", name: "WorkbenchBulletList" },
  { id: "workbench-metric-grid", name: "WorkbenchMetricGrid" },
  { id: "workbench-line-chart", name: "WorkbenchLineChart（单系列）" },
  { id: "workbench-comparison-chart", name: "WorkbenchLineChart（对比）" },
  { id: "workbench-action-buttons", name: "WorkbenchActionButtons" },
  { id: "workbench-step-bar", name: "WorkbenchStepBar" },
  { id: "workbench-step-item", name: "WorkbenchStepItem" },
  { id: "workbench-step-connector", name: "WorkbenchStepConnector" },
];

/** 原子内容组件：无 title，生产环境由 BlockRenderer 的 Card 包裹 */
const componentList: DemoItem[] = [
  {
    id: "workbench-section",
    name: "WorkbenchSection",
    path: "components/WorkbenchSection.vue",
    desc: "Card 壳：props title?, subtitle?；默认插槽放内容组件",
    component: DemoWorkbenchSection,
    props: {},
  },
  {
    id: "workbench-metric-card",
    name: "WorkbenchMetricCard",
    path: "components/WorkbenchMetricCard.vue",
    desc: "props: item { label, value, theme, icon(key) }",
    component: WorkbenchMetricCard,
    props: { item: demoMetricCardItem },
  },
  {
    id: "workbench-stats-table",
    name: "WorkbenchStatsTable",
    path: "components/WorkbenchStatsTable.vue",
    desc: "props: columns[], rows[][]",
    component: WorkbenchStatsTable,
    props: demoStatsTablePayload,
  },
  {
    id: "workbench-bullet-list",
    name: "WorkbenchBulletList",
    path: "components/WorkbenchBulletList.vue",
    desc: "props: items[], variant?: info | primary",
    component: WorkbenchBulletList,
    props: { items: demoBulletListItems, variant: "info" },
  },
  {
    id: "workbench-metric-grid",
    name: "WorkbenchMetricGrid",
    path: "components/WorkbenchMetricGrid.vue",
    desc: "props: items[], columns?: 2|4（无 title，由 BlockRenderer 包 Card）",
    component: WorkbenchMetricGrid,
    props: demoMetricGridPayload,
  },
  {
    id: "workbench-line-chart",
    name: "WorkbenchLineChart（单系列）",
    path: "components/WorkbenchLineChart.vue",
    desc: "单系列 + 基线：props points[], baseValue, unit, yMin, yMax, yStep, legend?",
    component: WorkbenchLineChart,
    props: demoLineChartPayload,
  },
  {
    id: "workbench-comparison-chart",
    name: "WorkbenchLineChart（对比）",
    path: "components/WorkbenchLineChart.vue",
    desc: "多系列对比：props series[], unit, yMin, yMax, yStep",
    component: WorkbenchLineChart,
    props: demoComparisonChartPayload,
  },
  {
    id: "workbench-action-buttons",
    name: "WorkbenchActionButtons",
    path: "components/WorkbenchActionButtons.vue",
    desc: "props: actions[]；emit: action-click",
    component: WorkbenchActionButtons,
    props: demoActionPanelPayload,
    listeners: { "action-click": handleActionClick },
  },
  {
    id: "workbench-step-bar",
    name: "WorkbenchStepBar",
    path: "components/WorkbenchStepBar.vue",
    desc: "props: currentStep?, steps?, navigable?；emit: step-click",
    component: WorkbenchStepBar,
    props: { currentStep: demoCurrentStep, navigable: true },
  },
  {
    id: "workbench-step-item",
    name: "WorkbenchStepItem",
    path: "components/WorkbenchStepItem.vue",
    desc: "props: label, icon, status, showLeftConnector?, showRightConnector?, leftConnectorActive?, rightConnectorActive?, clickable?",
    component: DemoWorkbenchStepItem,
    props: {},
  },
  {
    id: "workbench-step-connector",
    name: "WorkbenchStepConnector",
    path: "components/WorkbenchStepConnector.vue",
    desc: "props: active",
    component: DemoWorkbenchStepConnector,
    props: {},
  },
];
</script>

<style scoped lang="scss">
.workbench-demo {
  display: flex;
  width: 100%;
  height: 100vh;
  overflow: hidden;
  background: var(--bg-page);
}

.workbench-demo__nav {
  flex-shrink: 0;
  width: 220px;
  height: 100%;
  padding: 20px 12px;
  overflow-y: auto;
  background: var(--surface-bg);
  border-right: 1px solid var(--border-default);
}

.workbench-demo__nav-title {
  padding: 0 8px;
  margin: 0 0 12px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.workbench-demo__nav-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.workbench-demo__nav-item {
  padding: 8px 10px;
  font-size: 12px;
  color: var(--text-secondary);
  text-decoration: none;
  border-radius: var(--radius-md);
  transition: background var(--transition-fast);

  &:hover {
    color: var(--color-primary);
    background: var(--color-primary-bg);
  }
}

.workbench-demo__main {
  flex: 1;
  min-width: 0;
  min-height: 0;
  padding: 24px 32px 48px;
  overflow-y: auto;
}

.workbench-demo__header {
  margin-bottom: 32px;

  h1 {
    margin: 0 0 8px;
    font-size: 22px;
    font-weight: 600;
    color: var(--text-primary);
  }

  p {
    margin: 0;
    font-size: 14px;
    color: var(--text-secondary);
  }
}

.workbench-demo__section {
  margin-bottom: 40px;
  scroll-margin-top: 24px;
}

.workbench-demo__section-head {
  margin-bottom: 12px;

  h3 {
    margin: 0 0 4px;
    font-size: 16px;
    font-weight: 600;
    color: var(--text-primary);
  }

  code {
    font-size: 12px;
    color: var(--color-primary);
  }

  p {
    margin: 6px 0 0;
    font-size: 13px;
    color: var(--text-tertiary);
  }
}

.workbench-demo__page-switch {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  margin-bottom: 16px;
}

.workbench-demo__mock-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.workbench-demo__mock-scene {
  font-size: 13px;
  color: var(--text-secondary);
}

.workbench-demo__mock-json {
  padding: 12px;
  margin: 0;
  overflow: auto;
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-primary);
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.workbench-demo__preview {
  min-width: 0;
}

.workbench-demo__preview--page {
  padding: 24px;
  background: var(--bg-page);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
}
</style>
