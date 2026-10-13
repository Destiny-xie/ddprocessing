<template>
  <div class="page page4">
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
            ]"
            @action-click="handlePageAction"
          />
        </div>
      </header>

      <!-- 勘探线剖面图 -->
      <div v-if="activeTab === 'section'">
        <div class="section-controls">
          <div class="section-controls__item">
            <span class="section-controls__label">勘探线：</span>
            <el-select v-model="activeSectionIndex" size="small" style="width: 200px">
              <el-option v-for="(img, idx) in sectionImages" :key="idx" :label="img.label" :value="idx" />
            </el-select>
          </div>
          <div class="section-controls__nav">
            <el-button size="small" :disabled="activeSectionIndex === 0" @click="activeSectionIndex--">
              <el-icon><ArrowLeft /></el-icon> 上一幅
            </el-button>
            <el-button size="small" :disabled="activeSectionIndex >= sectionImages.length - 1" @click="activeSectionIndex++">
              下一幅 <el-icon><ArrowRight /></el-icon>
            </el-button>
          </div>
          <span class="section-controls__count">共 {{ sectionImages.length }} 幅</span>
        </div>

        <div class="section-image-wrapper">
          <img :src="currentImageSrc" :alt="currentImage.label" class="section-image" @load="imageLoaded = true" @error="imageLoaded = false" />
          <div v-if="!imageLoaded" class="section-image__placeholder">
            <el-icon><Picture /></el-icon><span>加载中...</span>
          </div>
          <div class="section-image__footer">
            <span class="section-image__name">{{ currentImage.label }}</span>
            <el-button size="small" text type="primary" @click="handleDownloadImage">
              <el-icon><Download /></el-icon> 下载原图
            </el-button>
          </div>
        </div>
      </div>

      <!-- 三维断层重建 -->
      <div v-if="activeTab === 'fault3d'">
        <div class="fault-3d-container">
          <iframe ref="fault3dIframe" :src="fault3dSrc" class="fault-3d-iframe" allowfullscreen @load="fault3dLoaded = true" />
          <div v-if="!fault3dLoaded" class="fault-3d-loading">
            <el-icon><Loading /></el-icon><span>三维场景加载中...</span>
          </div>
        </div>

        <div class="fault-3d-hint">
          <el-icon><InfoFilled /></el-icon>
          <span>左键旋转 · 滚轮缩放 · 右键平移 · 右侧面板可切换显示图层</span>
          <el-button size="small" class="fault-3d-fullscreen-btn" @click="open3dFullscreen">
            <el-icon><FullScreen /></el-icon> 全屏查看
          </el-button>
        </div>

        <div class="fault-review">
          <h3 class="fault-review__title">断层解释与人工审核</h3>
          <p class="fault-review__subtitle">逐条确认断层解释方案，记录审核意见</p>
          <div class="fault-review__list">
            <div v-for="fault in faultList" :key="fault.id" class="fault-review__item" :class="{ 'fault-review__item--approved': fault.status === 'approved', 'fault-review__item--changes': fault.status === 'changes' }">
              <div class="fault-review__item-head">
                <span class="fault-review__item-name">{{ fault.name }}</span>
                <el-tag size="small" :type="fault.status === 'approved' ? 'success' : fault.status === 'changes' ? 'warning' : 'info'" effect="light">
                  {{ fault.status === 'approved' ? '已确认' : fault.status === 'changes' ? '需修改' : '待审核' }}
                </el-tag>
              </div>
              <p class="fault-review__item-desc">{{ fault.desc }}</p>
              <div class="fault-review__item-actions">
                <el-button size="small" type="primary" plain @click="approveFault(fault)">确认通过</el-button>
                <el-button size="small" @click="openFaultFeedback(fault)">提修改意见</el-button>
              </div>
            </div>
          </div>
        </div>

        <el-dialog v-model="faultFeedbackVisible" title="断层修改意见" width="480px" destroy-on-close>
          <el-form label-position="top">
            <el-form-item label="断层"><el-input :model-value="activeFault?.name" disabled /></el-form-item>
            <el-form-item label="修改意见">
              <el-input v-model="faultFeedbackContent" type="textarea" :rows="4" placeholder="请描述需修改的内容..." />
            </el-form-item>
          </el-form>
          <template #footer>
            <el-button @click="faultFeedbackVisible = false">取消</el-button>
            <el-button type="primary" @click="submitFaultFeedback">确认提交</el-button>
          </template>
        </el-dialog>
      </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { ArrowLeft, ArrowRight, Download, FullScreen, InfoFilled, Loading, Picture } from "@element-plus/icons-vue";
import WorkbenchStepBar from "@/components/workbench/WorkbenchStepBar.vue";
import { useRouteTab } from "@/composables/useRouteTab";
import WorkbenchActionButtons from "@/components/workbench/WorkbenchActionButtons.vue";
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

onMounted(() => reviewStore.setStep(WORKFLOW_INDEX.section, WORKFLOW_INDEX.section));

const { activeTab, setTab } = useRouteTab(["section", "fault3d"], "section");

const subTabs = [
  { key: "section", label: "勘探线剖面图", icon: Picture },
  { key: "fault3d", label: "三维断层重建", icon: FullScreen },
];

const subtitles: Record<string, string> = {
  section: "多幅地质勘探线剖面图展示，支持按勘探线浏览切换与下载。",
  fault3d: "基于钻孔构造岩命中点与断层迹线数据，三维重建断层面与岩心柱场景，支持断层解释人工审核。",
};

const currentSubtitle = computed(() => subtitles[activeTab.value] || "");

const titles: Record<string, string> = {
  section: "勘探线剖面图",
  fault3d: "三维断层重建",
};

const currentTitle = computed(() => titles[activeTab.value] || "勘探线剖面与三维重建");

// ---- 勘探线剖面图 ----
interface SectionImage { label: string; file: string; }
const sectionImages: SectionImage[] = [
  { label: "勘探线 0 号", file: "0.jpg" }, { label: "勘探线 5 号", file: "5.jpg" }, { label: "勘探线 6 号", file: "6.jpg" },
  { label: "勘探线 11 号", file: "11.jpg" }, { label: "勘探线 14 号", file: "14.jpg" }, { label: "勘探线 21 号", file: "21.jpg" },
  { label: "勘探线 29 号", file: "29.jpg" }, { label: "勘探线 37 号", file: "37.jpg" }, { label: "勘探线 38 号", file: "38.jpg" },
  { label: "勘探线 39 号", file: "39.jpg" }, { label: "勘探线 45 号", file: "45.jpg" }, { label: "勘探线 46 号", file: "46.jpg" },
  { label: "勘探线 54 号", file: "54.jpg" }, { label: "勘探线 55 号", file: "55.jpg" }, { label: "勘探线 57 号", file: "57.jpg" },
  { label: "勘探线 65 号", file: "65.jpg" }, { label: "勘探线 70 号", file: "70.jpg" }, { label: "勘探线 77 号", file: "77.jpg" },
  { label: "勘探线 86 号", file: "86.jpg" }, { label: "勘探线 87 号", file: "87.jpg" }, { label: "勘探线 97 号", file: "97.jpg" },
  { label: "勘探线 102 号", file: "102.jpg" }, { label: "勘探线 118 号", file: "118.jpg" }, { label: "勘探线 140 号", file: "140.jpg" },
  { label: "勘探线 146 号", file: "146.jpg" }, { label: "勘探线 152 号", file: "152.jpg" }, { label: "勘探线 160 号", file: "160.jpg" },
  { label: "勘探线 168 号", file: "168.jpg" },
];
const activeSectionIndex = ref(0);
const imageLoaded = ref(false);
const currentImage = computed(() => sectionImages[activeSectionIndex.value]);
const currentImageSrc = computed(() => `/images/sections/${currentImage.value.file}`);

function handleDownloadImage() {
  const link = document.createElement("a");
  link.href = currentImageSrc.value; link.download = currentImage.value.file; link.click();
  ElMessage.success("开始下载 " + currentImage.value.file);
}

// ---- 三维断层重建 ----
const fault3dSrc = "/fault_scene_F1.html";
const fault3dLoaded = ref(false);
const fault3dIframe = ref<HTMLIFrameElement | null>(null);

function open3dFullscreen() {
  const iframe = fault3dIframe.value;
  if (iframe && iframe.requestFullscreen) iframe.requestFullscreen();
  reviewStore.advanceStep(WORKFLOW_INDEX.section);
}

// ---- 断层解释与审核 ----
interface FaultItem { id: string; name: string; desc: string; status: "pending" | "approved" | "changes"; }
const faultList = ref<FaultItem[]>([
  { id: "F1", name: "F1 断层", desc: "迹线 77/97/65 线，贯穿矿区中部，走向 NW-SE，倾向 SW，倾角约 65°，经 12 个钻孔构造岩命中点约束。", status: "pending" },
  { id: "F2", name: "F2 断层", desc: "迹线位于矿区东侧，走向 NE-SW，倾向 SE，倾角约 50°，经 8 个钻孔约束点验证。", status: "pending" },
  { id: "interlayer", name: "层间滑动带", desc: "沿砂岩/泥岩界面发育的层间滑动带，在 11 线、21 线、37 线剖面中均有显示。", status: "pending" },
]);
const faultFeedbackVisible = ref(false);
const activeFault = ref<FaultItem | null>(null);
const faultFeedbackContent = ref("");

function approveFault(fault: FaultItem) { fault.status = "approved"; ElMessage.success(`「${fault.name}」已确认通过`); reviewStore.advanceStep(WORKFLOW_INDEX.section); }
function openFaultFeedback(fault: FaultItem) { activeFault.value = fault; faultFeedbackContent.value = ""; faultFeedbackVisible.value = true; }
function submitFaultFeedback() {
  if (!activeFault.value || !faultFeedbackContent.value.trim()) { ElMessage.warning("请填写修改意见"); return; }
  activeFault.value.status = "changes"; faultFeedbackVisible.value = false;
  ElMessage.success(`已提交对「${activeFault.value.name}」的修改意见`);
  reviewStore.advanceStep(WORKFLOW_INDEX.section);
}

async function handlePageAction(id: string) {
  if (id === "export-pkg") { await downloadPackageZip(); reviewStore.advanceStep(WORKFLOW_INDEX.section); ElMessage.success("成果包已生成并下载"); }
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

.section-controls { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin-bottom: 12px; padding: 10px 14px; background: var(--bg-subtle); border: 1px solid var(--border-default); border-radius: var(--radius-md); }
.section-controls__item { display: flex; gap: 8px; align-items: center; }
.section-controls__label { font-size: 12px; color: var(--text-secondary); white-space: nowrap; }
.section-controls__nav { display: flex; gap: 8px; align-items: center; }
.section-controls__count { margin-left: auto; font-size: 12px; color: var(--text-tertiary); }
.section-image-wrapper { position: relative; overflow: hidden; border: 1px solid var(--border-default); border-radius: var(--radius-md); background: var(--bg-page); }
.section-image { display: block; width: 100%; height: auto; max-height: 70vh; object-fit: contain; background: #fff; }
.section-image__placeholder { display: flex; flex-direction: column; gap: 12px; align-items: center; justify-content: center; height: 400px; color: var(--text-tertiary); font-size: 13px; .el-icon { font-size: 32px; } }
.section-image__footer { display: flex; gap: 12px; align-items: center; justify-content: space-between; padding: 8px 14px; background: var(--bg-subtle); border-top: 1px solid var(--border-default); }
.section-image__name { font-size: 12px; font-weight: 500; color: var(--text-primary); }

.fault-3d-container { position: relative; overflow: hidden; border: 1px solid var(--border-default); border-radius: var(--radius-md); background: #10151d; }
.fault-3d-iframe { display: block; width: 100%; height: 520px; border: none; }
.fault-3d-loading { position: absolute; inset: 0; display: flex; flex-direction: column; gap: 12px; align-items: center; justify-content: center; color: #9fb0c3; font-size: 13px; background: #10151d; .el-icon { font-size: 32px; animation: spin 1s linear infinite; } }
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.fault-3d-hint { display: flex; gap: 6px; align-items: center; margin-top: 8px; font-size: 12px; color: var(--text-tertiary); .el-icon { font-size: 14px; } }
.fault-3d-fullscreen-btn { margin-left: auto; }

.fault-review { margin-top: 16px; padding: 16px; border: 1px solid var(--border-default); border-radius: var(--radius-lg); }
.fault-review__title { margin: 0 0 4px; font-size: 14px; font-weight: 600; color: var(--text-primary); }
.fault-review__subtitle { margin: 0 0 12px; font-size: 12px; color: var(--text-secondary); }
.fault-review__list { display: flex; flex-direction: column; gap: 10px; }
.fault-review__item { padding: 14px; border: 1px solid var(--border-default); border-radius: var(--radius-md); transition: background var(--transition-fast); &--approved { background: var(--color-success-bg); border-color: var(--color-success-border); } &--changes { background: var(--color-warning-bg); border-color: var(--color-warning-border); } }
.fault-review__item-head { display: flex; gap: 10px; align-items: center; margin-bottom: 6px; }
.fault-review__item-name { font-size: 14px; font-weight: 600; color: var(--text-primary); }
.fault-review__item-desc { margin: 0 0 10px; font-size: 12px; line-height: 1.6; color: var(--text-secondary); }
.fault-review__item-actions { display: flex; gap: 8px; }
</style>