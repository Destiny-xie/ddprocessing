<template>
  <div class="page page3">
    <div class="page__scroll">
      <WorkbenchStepBar
        :steps="WORKBENCH_STEPS"
        :current-step="reviewStore.stepProgress.current"
        :reached-step="reviewStore.stepProgress.reached"
        navigable
        :sub-tabs="subTabs"
        :active-tab="activeTab"
        @step-click="handleStepClick"
        @sub-tab-click="setTab($event)"
        class="page__step-bar"
      />

      <div class="page__content-card">
      <header class="page__header">
        <div class="page__heading">
          <div class="page__title-row">
            <h1 class="page__title">{{ currentTitle }}</h1>
          </div>
          <p class="page__subtitle">{{ currentSubtitle }}</p>
        </div>
        <div class="page__heading-actions">
          <WorkbenchActionButtons
            :actions="[
              { id: 'export-pkg', label: '导出成果包', type: 'primary', icon: 'folderOpened' },
              { id: 'view-log', label: '处理日志', type: 'default', icon: 'document' },
            ]"
            @action-click="handlePageAction"
          />
        </div>
      </header>

      <div v-if="activeTab === 'mineral'"><MineralZonePanel /></div>
      <div v-if="activeTab === 'column'"><ColumnChartPanel /></div>
      <div v-if="activeTab === 'aux'"><AuxAnalysisPanel /></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { Aim, DataLine, Grid } from "@element-plus/icons-vue";
import WorkbenchStepBar from "@/components/workbench/WorkbenchStepBar.vue";
import { useRouteTab } from "@/composables/useRouteTab";
import WorkbenchActionButtons from "@/components/workbench/WorkbenchActionButtons.vue";
import MineralZonePanel from "@/components/mineral/MineralZonePanel.vue";
import ColumnChartPanel from "@/components/column/ColumnChartPanel.vue";
import AuxAnalysisPanel from "@/components/analysis-aux/AuxAnalysisPanel.vue";
import { WORKBENCH_STEPS } from "@/components/workbench/constants";
import { useReviewStore, WORKFLOW_INDEX } from "@/stores/review";
import { downloadPackageZip } from "@/composables/useExport";

const reviewStore = useReviewStore();
const router = useRouter();

const STEP_ROUTES: Record<string, string> = {
  structuring: "/structuring",
  "quality-check": "/quality",
  mineralization: "/analysis",
  section: "/section",
};

function handleStepClick(payload: { index: number; id: string }) {
  const route = STEP_ROUTES[payload.id];
  if (route) router.push(route);
}

const { activeTab, setTab } = useRouteTab(["mineral", "column", "aux"], "mineral");

const subTabs = [
  { key: "mineral", label: "矿化段识别", icon: Aim },
  { key: "column", label: "钻孔柱状图", icon: Grid },
  { key: "aux", label: "辅助参考分析", icon: DataLine },
];

const subtitles: Record<string, string> = {
  mineral: "通过边界品位、夹石剔除厚度、最低矿段厚度参数，在品位-深度曲线上圈定疑似矿化段并进行五证据线性评分。",
  column: "按地质规范编绘钻孔柱状图，SVG 表头/表体花纹柱/元素品位柱/测斜/表尾，比例尺 1:200，支持导出 PDF/PNG。",
  aux: "基于全量样品统计的辅助参考：元素富集比、特征强度、围岩岩性构成与钻孔 3D 空间分布。",
};

const currentSubtitle = computed(() => subtitles[activeTab.value] || "");

const titles: Record<string, string> = {
  mineral: "矿化段识别",
  column: "钻孔柱状图",
  aux: "辅助参考分析",
};

const currentTitle = computed(() => titles[activeTab.value] || "矿化分析与柱状图编绘");

onMounted(() => reviewStore.setStep(WORKFLOW_INDEX.mineralization, WORKFLOW_INDEX.mineralization));

async function handlePageAction(id: string) {
  if (id === "export-pkg") {
    await downloadPackageZip();
    reviewStore.advanceStep(WORKFLOW_INDEX.mineralization);
    ElMessage.success("成果包已生成并下载");
  }
  if (id === "view-log") ElMessage.info("请在顶部「处理日志」查看血缘日志");
}
</script>

<style scoped lang="scss">
.page { height: 100%; }
.page__scroll { height: 100%; padding: 20px 24px 40px; overflow-y: auto; }
.page__header { display: flex; gap: 16px; align-items: flex-start; justify-content: space-between; margin-bottom: 14px; }
.page__heading { min-width: 0; }
.page__title-row { display: flex; gap: 10px; align-items: center; margin-bottom: 6px; }
.page__title { margin: 0; font-size: 20px; font-weight: 600; color: var(--text-primary); }
.page__subtitle { margin: 0; font-size: 13px; line-height: 1.6; color: var(--text-secondary); }
.page__heading-actions { flex-shrink: 0; }
.page__step-bar { margin-bottom: 14px; }
</style>