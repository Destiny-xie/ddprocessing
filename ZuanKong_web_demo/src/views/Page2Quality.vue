<template>
  <div class="page page2">
    <div class="page__scroll">
      <WorkbenchStepBar
        :steps="WORKBENCH_STEPS"
        :current-step="reviewStore.stepProgress.current"
        :reached-step="reviewStore.stepProgress.reached"
        navigable
        @step-click="handleStepClick"
        class="page__step-bar"
      />

      <div class="page__content-card">
      <header class="page__header">
        <div class="page__heading">
          <div class="page__title-row">
            <h1 class="page__title">数据质量与异常治理</h1>
          </div>
          <p class="page__subtitle">
            对结构化结果运行 11 项质检规则，按 fatal / high / medium / low 分级；每条异常支持三条修复路线（自动修复 / 隔离留存 / 重新上传），并可定位到问题行与修复前后对比。
          </p>
        </div>
        <div class="page__heading-actions">
          <WorkbenchActionButtons
            :actions="[
              { id: 'run-qc', label: '重新质检', type: 'primary', icon: 'magicStick' },
              { id: 'more-stats', label: '更多统计', type: 'default', icon: 'dataLine' },
            ]"
            @action-click="handlePageAction"
          />
        </div>
      </header>


      <!-- ① 质检规则与检测 -->
      <div class="qc-section">
        <div class="qc-section__head">
          <div class="qc-section__head-left">
            <span class="qc-section__title">① 质量检测与异常处理</span>
            <span class="qc-section__subtitle">点击「定位」查看命中明细，红色高亮问题值，绿色为修复建议</span>
          </div>
          <div class="qc-section__head-actions">
            <el-button size="small" @click="ruleManageVisible = true">
              <el-icon class="qc-header__btn-icon"><Setting /></el-icon>
              管理规则
            </el-button>
            <el-button size="small" @click="ruleUploadVisible = true">
              <el-icon class="qc-header__btn-icon"><Upload /></el-icon>
              上传规则
            </el-button>
          </div>
        </div>

        <!-- 概览统计条 -->
        <div class="qc-stats-bar">
          <span class="qc-stats-bar__item">
            致命 <b class="qc-stats-bar__num qc-stats-bar__num--fatal">{{ QUALITY_TOTALS.fatal }}</b>
          </span>
          <span class="qc-stats-bar__sep">·</span>
          <span class="qc-stats-bar__item">
            严重 <b class="qc-stats-bar__num qc-stats-bar__num--high">{{ QUALITY_TOTALS.high }}</b>
          </span>
          <span class="qc-stats-bar__sep">·</span>
          <span class="qc-stats-bar__item">
            中等 <b class="qc-stats-bar__num qc-stats-bar__num--medium">{{ QUALITY_TOTALS.medium }}</b>
          </span>
          <span class="qc-stats-bar__sep">·</span>
          <span class="qc-stats-bar__item">
            轻微 <b>{{ QUALITY_TOTALS.low }}</b>
          </span>
          <span class="qc-stats-bar__sep">|</span>
          <span class="qc-stats-bar__item">
            <el-icon :size="12" color="var(--color-primary)"><MagicStick /></el-icon>
            自动修复 <b>{{ QUALITY_TOTALS.autoFix }}</b>
          </span>
          <span class="qc-stats-bar__sep">·</span>
          <span class="qc-stats-bar__item">
            <el-icon :size="12" color="var(--color-primary)"><Operation /></el-icon>
            隔离留存 <b>{{ QUALITY_TOTALS.quarantine }}</b>
          </span>
          <span class="qc-stats-bar__sep">·</span>
          <span class="qc-stats-bar__item">
            <el-icon :size="12" color="var(--color-primary)"><Refresh /></el-icon>
            重新上传 <b>{{ QUALITY_TOTALS.reupload }}</b>
          </span>
        </div>

        <!-- 质检列表 -->
        <div class="qc-grid">
          <div
            v-for="check in sortedChecks"
            :key="check.id"
            class="qc-card"
            :class="{ 'qc-card--repaired': repairedChecks[check.id] }"
          >
            <div class="qc-card__head">
              <span class="qc-card__severity" :class="`qc-card__severity--${check.severity}`">
                {{ SEVERITY_META[check.severity].label }}
              </span>
              <span class="qc-card__count">{{ check.count }} 条</span>
            </div>
            <div class="qc-card__body">
              <span class="qc-card__name">{{ check.name }}</span>
              <span class="qc-card__rule">{{ check.rule }}</span>
            </div>
            <div class="qc-card__foot">
              <span class="qc-card__repair">
                <el-icon class="qc-card__repair-icon"><component :is="routeIcon[check.repair]" /></el-icon>
                <span class="qc-card__repair-label">建议处理方式：</span>{{ REPAIR_META[check.repair].label }}
              </span>
              <el-tag
                v-if="repairedChecks[check.id]"
                type="success"
                effect="light"
                size="small"
              >
                {{ REPAIR_META[repairedChecks[check.id].route].label }} 已处理
              </el-tag>
              <el-button
                v-else
                size="small"
                type="primary"
                plain
                :disabled="check.count === 0"
                @click="openCheck(check)"
              >
                <el-icon class="qc-card__btn-icon"><View /></el-icon>
                定位
              </el-button>
            </div>
          </div>
        </div>
      </div>

      <!-- ② 修复记录 -->
      <WorkbenchSection title="② 修复记录与前后对比" :subtitle="`已处理 ${fixLog.length} 类异常，共处理 ${totalFixed} 条`">
        <div v-if="fixLog.length" class="fix-list">
          <div v-for="fix in fixLog" :key="fix.id" class="fix-item">
            <div class="fix-item__head">
              <span class="fix-item__name">{{ fix.checkName }}</span>
              <el-tag size="small" type="success" effect="light">{{ REPAIR_META[fix.route].label }}</el-tag>
              <span class="fix-item__time">{{ fix.time }}</span>
            </div>
            <div class="fix-item__diff">
              <div class="fix-item__diff-col">
                <span class="fix-item__diff-label">修复前</span>
                <pre class="fix-item__diff-text fix-item__diff-text--before">{{ fix.before }}</pre>
              </div>
              <el-icon class="fix-item__diff-arrow"><Right /></el-icon>
              <div class="fix-item__diff-col">
                <span class="fix-item__diff-label">修复后</span>
                <pre class="fix-item__diff-text fix-item__diff-text--after">{{ fix.after }}</pre>
              </div>
            </div>
          </div>
        </div>
        <div v-else class="qc-empty">
          <el-icon><Document /></el-icon>
          尚无修复记录。在「十一项质检规则」中点击「定位」，对命中异常执行修复路线后，前后对比会展示在这里。
        </div>
      </WorkbenchSection>
      </div>

      <IssueDetailDrawer
        v-model="drawerVisible"
        :check="activeCheck"
        :repaired="!!(activeCheck && repairedChecks[activeCheck.id])"
        :applied-route="activeCheck ? repairedChecks[activeCheck.id]?.route : undefined"
        @apply-repair="applyRepair"
      />
      <MoreStatsDrawer v-model="moreStatsVisible" />

      <!-- 规则管理弹窗 -->
      <el-dialog v-model="ruleManageVisible" title="质检规则管理" width="800px" destroy-on-close>
        <div class="rule-dialog__toolbar">
          <el-button size="small" type="primary" @click="ruleAddVisible = true">
            <el-icon><Plus /></el-icon>添加规则
          </el-button>
          <span class="rule-dialog__count">共 {{ editableRules.length }} 条规则</span>
        </div>
        <div class="rule-dialog__table">
          <div class="rule-dialog__head">
            <span>规则名称</span><span>判定规则</span><span>分级</span><span>修复路线</span><span>状态</span><span>操作</span>
          </div>
          <div v-for="check in editableRules" :key="check.id" class="rule-dialog__row">
            <span class="rule-dialog__name">{{ check.name }}</span>
            <span class="rule-dialog__rule">{{ check.rule }}</span>
            <span>
              <el-tag size="small" :type="check.severity === 'fatal' ? 'danger' : check.severity === 'high' ? 'warning' : check.severity === 'medium' ? 'primary' : 'info'" effect="light">
                {{ SEVERITY_META[check.severity].label }}
              </el-tag>
            </span>
            <span>{{ REPAIR_META[check.repair].label }}</span>
            <span>
              <el-switch
                :model-value="!ruleDisabled[check.id]"
                @change="(v: any) => toggleRule(check.id, v)"
              />
            </span>
            <span class="rule-dialog__actions">
              <el-button size="small" text type="danger" @click="deleteRule(check.id)">删除</el-button>
            </span>
          </div>
        </div>
      </el-dialog>

      <el-dialog v-model="ruleAddVisible" title="添加质检规则" width="480px" destroy-on-close>
        <el-form label-position="top" hide-required-asterisk>
          <el-form-item label="规则名称">
            <el-input v-model="ruleAddForm.name" placeholder="如：钻孔编号空值 / 重复" />
          </el-form-item>
          <el-form-item label="判定规则">
            <el-input v-model="ruleAddForm.rule" type="textarea" :rows="2" placeholder="规则描述，如：钻孔编号不得为空，且全表唯一" />
          </el-form-item>
          <el-form-item label="严重程度">
            <el-select v-model="ruleAddForm.severity" style="width: 100%">
              <el-option v-for="(m, k) in SEVERITY_META as any" :key="k" :label="m.label" :value="k" />
            </el-select>
          </el-form-item>
          <el-form-item label="修复路线">
            <el-select v-model="ruleAddForm.repair" style="width: 100%">
              <el-option v-for="(m, k) in REPAIR_META as any" :key="k" :label="m.label" :value="k" />
            </el-select>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="ruleAddVisible = false">取消</el-button>
          <el-button type="primary" @click="addRule">确认添加</el-button>
        </template>
      </el-dialog>

      <el-dialog v-model="ruleUploadVisible" title="上传质检规则" width="480px" destroy-on-close>
        <el-upload
          drag
          :auto-upload="false"
          :on-change="handleRuleUpload"
          accept=".json,.yaml,.yml"
        >
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">拖拽文件到此处，或 <em>点击上传</em></div>
          <template #tip>
            <div class="el-upload__tip">支持 JSON / YAML 格式质检规则文件</div>
          </template>
        </el-upload>
      </el-dialog>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { Document, MagicStick, Operation, Plus, Refresh, Right, Setting, Upload, UploadFilled, View } from "@element-plus/icons-vue";
import WorkbenchSection from "@/components/workbench/WorkbenchSection.vue";
import WorkbenchStepBar from "@/components/workbench/WorkbenchStepBar.vue";
import WorkbenchActionButtons from "@/components/workbench/WorkbenchActionButtons.vue";
import IssueDetailDrawer from "@/components/quality/IssueDetailDrawer.vue";
import MoreStatsDrawer from "@/components/quality/MoreStatsDrawer.vue";
import { WORKBENCH_STEPS } from "@/components/workbench/constants";
import { useReviewStore, WORKFLOW_INDEX } from "@/stores/review";
import {
  qualityChecks,
  QUALITY_TOTALS,
  SEVERITY_META,
  REPAIR_META,
  type QcCheck,
  type QcSeverity,
  type RepairRoute,
} from "@/mock/qualityData";
import { sampleAssays, geologyIntervals } from "@/mock/structuredData";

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

onMounted(() => reviewStore.setStep(WORKFLOW_INDEX["quality-check"], WORKFLOW_INDEX["quality-check"]));

const routeIcon = {
  "auto-fix": MagicStick,
  quarantine: Operation,
  reupload: Refresh,
};

const TOTALS_KEY: Record<RepairRoute, keyof typeof QUALITY_TOTALS> = {
  "auto-fix": "autoFix",
  quarantine: "quarantine",
  reupload: "reupload",
};

const severityOrder: Record<string, number> = { fatal: 0, high: 1, medium: 2, low: 3 };
const sortedChecks = computed(() =>
  [...qualityChecks].sort((a, b) => severityOrder[a.severity] - severityOrder[b.severity])
);

// ---- 规则管理 ----
const ruleManageVisible = ref(false);
const ruleUploadVisible = ref(false);
const ruleDisabled = ref<Record<string, boolean>>({});

interface EditableRule {
  id: string;
  name: string;
  rule: string;
  severity: QcSeverity;
  repair: RepairRoute;
}
const editableRules = ref<EditableRule[]>(
  qualityChecks.map((c) => ({ id: c.id, name: c.name, rule: c.rule, severity: c.severity, repair: c.repair }))
);

const ruleAddVisible = ref(false);
const ruleAddForm = ref<EditableRule>({ id: "", name: "", rule: "", severity: "medium", repair: "quarantine" });

function toggleRule(id: string, enabled: boolean) {
  ruleDisabled.value[id] = !enabled;
  ElMessage.success(`规则已${enabled ? '启用' : '禁用'}`);
}

function addRule() {
  const f = ruleAddForm.value;
  if (!f.name || !f.rule) {
    ElMessage.warning("请填写规则名称与判定规则");
    return;
  }
  editableRules.value.push({ ...f, id: `rule-${Date.now()}` });
  f.name = "";
  f.rule = "";
  ruleAddVisible.value = false;
  ElMessage.success("已添加质检规则");
}

function deleteRule(id: string) {
  const target = editableRules.value.find((r) => r.id === id);
  if (!target) return;
  editableRules.value = editableRules.value.filter((r) => r.id !== id);
  ElMessage.success(`已删除规则「${target.name}」`);
}

function handleRuleUpload(file: any) {
  ElMessage.success(`质检规则文件「${file.name}」已接收（演示）`);
  ruleUploadVisible.value = false;
}

// ---- 修复处理 ----
const repairedChecks = ref<Record<string, { route: RepairRoute; time: string }>>({});
const fixLog = ref<
  { id: string; checkName: string; route: RepairRoute; time: string; before: string; after: string }[]
>([]);
const activeCheck = ref<QcCheck | null>(null);
const drawerVisible = ref(false);
const moreStatsVisible = ref(false);

const totalFixed = computed(() =>
  qualityChecks
    .filter((c) => repairedChecks.value[c.id])
    .reduce((s, c) => s + c.count, 0)
);

function openCheck(check: QcCheck) {
  activeCheck.value = check;
  drawerVisible.value = true;
}

function applyRepair(route: RepairRoute) {
  const check = activeCheck.value;
  if (!check) return;
  if (route === "auto-fix") {
    applyAutoFix(check);
  }
  const now = new Date().toLocaleTimeString("zh-CN", { hour12: false });
  repairedChecks.value[check.id] = { route, time: now };
  fixLog.value.unshift({
    id: `fix-${Date.now()}`,
    checkName: check.name,
    route,
    time: now,
    before: check.examples.slice(0, 2).map((e) => `${e.hole} ${e.position}: ${e.before}`).join("\n") || "—",
    after: check.examples.slice(0, 2).map((e) => `${e.hole} ${e.position}: ${e.after}`).join("\n") || "—",
  });
  ElMessage.success(`「${check.name}」已按 ${REPAIR_META[route].label} 处理`);
}

function applyAutoFix(check: QcCheck) {
  const fixers: Record<string, (id: number) => void> = {
    "qc-range-reverse": (id) => {
      const row = sampleAssays.find((r) => r.id === id);
      if (row) {
        const tmp = row.fromDepth;
        row.fromDepth = row.toDepth;
        row.toDepth = tmp;
      }
    },
    "qc-recovery": (id) => {
      const row = sampleAssays.find((r) => r.id === id);
      if (row) row.coreLength = row.sampleLength;
    },
    "qc-negative": (id) => {
      const row = sampleAssays.find((r) => r.id === id);
      if (row) row.Au = 0.005;
    },
    "qc-litho-empty": (id) => {
      const row = geologyIntervals.find((r) => r.id === id);
      if (row) {
        row.rockName = "灰岩";
        row.description = "深灰色灰岩，隐晶质结构（词典补全）";
      }
    },
    "qc-desc-missing": (id) => {
      const row = geologyIntervals.find((r) => r.id === id);
      if (row) row.description = `${row.rockName}，中厚层状（模板补全）`;
    },
  };
  const fixer = fixers[check.id];
  if (fixer) check.examples.forEach((e) => fixer(e.rowId));
}

function handlePageAction(id: string) {
  if (id === "more-stats") {
    moreStatsVisible.value = true;
    reviewStore.advanceStep(WORKFLOW_INDEX["quality-check"]);
  }
  if (id === "run-qc") ElMessage.success("质检完成：发现异常 " + QUALITY_TOTALS.total + " 条");
}
</script>

<style scoped lang="scss">
.page {
  height: 100%;
}

.page__scroll {
  height: 100%;
  padding: 20px 24px 40px;
  overflow-y: auto;
}

.page__header {
  display: flex;
  gap: 16px;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 14px;
}

.page__heading {
  min-width: 0;
}

.page__title-row {
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 6px;
}

.page__title {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
}

.page__subtitle {
  margin: 0;
  font-size: 13px;
  line-height: 1.6;
  color: var(--text-secondary);
}

.page__heading-actions {
  flex-shrink: 0;
}

.page__step-bar {
  margin-bottom: 14px;
}

// ---- 质检规则区域（位于 page__content-card 内，作为内部卡片分区）----
.qc-section {
  padding: 16px;
  margin-top: 6px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
}

.qc-section__head {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 12px;
}

.qc-section__head-left {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.qc-section__title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.qc-section__subtitle {
  font-size: 12px;
  line-height: 1.45;
  color: var(--text-secondary);
}

.qc-section__head-actions {
  display: flex;
  flex-shrink: 0;
  gap: 8px;
  align-items: center;
}

.qc-header__btn-icon {
  margin-right: 4px;
}

// ---- 概览统计条 ----
.qc-stats-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
  margin-bottom: 14px;
  padding: 8px 12px;
  font-size: 12px;
  color: var(--text-secondary);
  background: var(--bg-subtle);
  border-radius: var(--radius-md);

  .el-icon {
    vertical-align: middle;
  }
}

.qc-stats-bar__item {
  display: inline-flex;
  gap: 3px;
  align-items: center;
}

.qc-stats-bar__num {
  font-weight: 700;
  color: var(--text-primary);
}

.qc-stats-bar__num--fatal {
  color: var(--color-error);
}

.qc-stats-bar__num--high {
  color: var(--color-warning);
}

.qc-stats-bar__num--medium {
  color: var(--color-info);
}

.qc-stats-bar__sep {
  margin: 0 4px;
  color: var(--border-strong);
}

// ---- 质检卡片网格 ----
.qc-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.qc-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 10px 12px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  transition: border-color var(--transition-fast), background var(--transition-fast);

  &--repaired {
    background: var(--color-success-bg);
    border-color: var(--color-success-border);
  }
}

.qc-card__head {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
}

.qc-card__severity {
  padding: 1px 8px;
  font-size: 11px;
  font-weight: 600;
  border-radius: var(--radius-full);

  &--fatal {
    color: var(--color-error);
    background: var(--color-error-bg);
  }

  &--high {
    color: var(--color-warning);
    background: var(--color-warning-bg);
  }

  &--medium {
    color: var(--color-info);
    background: var(--color-info-bg);
  }

  &--low {
    color: var(--text-secondary);
    background: var(--bg-subtle);
  }
}

.qc-card__count {
  font-size: 11px;
  color: var(--text-tertiary);
}

.qc-card__body {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.qc-card__name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.qc-card__rule {
  font-size: 11px;
  line-height: 1.4;
  color: var(--text-tertiary);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.qc-card__foot {
  display: flex;
  gap: 6px;
  align-items: center;
  justify-content: space-between;
  margin-top: 2px;
  padding-top: 6px;
  border-top: 1px solid var(--border-muted);
}

.qc-card__repair {
  display: inline-flex;
  gap: 3px;
  align-items: center;
  font-size: 11px;
  color: var(--text-secondary);
  white-space: nowrap;
}

.qc-card__repair-icon {
  font-size: 12px;
  color: var(--color-primary);
}

.qc-card__repair-label {
  color: var(--text-tertiary);
  font-size: 10px;
}

.qc-card__btn-icon {
  margin-right: 3px;
}

// ---- 修复记录 ----
.fix-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 420px;
  padding-right: 4px;
  overflow-y: auto;
}

.fix-item {
  padding: 12px 14px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.fix-item__head {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 10px;
}

.fix-item__name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.fix-item__time {
  margin-left: auto;
  font-size: 11px;
  color: var(--text-tertiary);
}

.fix-item__diff {
  display: grid;
  grid-template-columns: 1fr 32px 1fr;
  gap: 8px;
  align-items: center;
}

.fix-item__diff-label {
  font-size: 11px;
  color: var(--text-tertiary);
}

.fix-item__diff-text {
  padding: 8px 10px;
  margin: 4px 0 0;
  overflow: auto;
  font-family: var(--font-mono);
  font-size: 11px;
  line-height: 1.6;
  white-space: pre-wrap;
  border-radius: var(--radius-sm);

  &--before {
    color: var(--color-error);
    background: var(--color-error-bg);
  }

  &--after {
    color: var(--color-success);
    background: var(--color-success-bg);
  }
}

.fix-item__diff-arrow {
  justify-self: center;
  color: var(--text-tertiary);
}

.qc-empty {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: center;
  padding: 20px;
  font-size: 12px;
  color: var(--text-tertiary);
  background: var(--bg-subtle);
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-md);

  .el-icon {
    font-size: 16px;
  }
}

// ---- 规则弹窗 ----
.rule-dialog__toolbar {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-bottom: 12px;
  flex-shrink: 0;
}

.rule-dialog__count {
  font-size: 12px;
  color: var(--text-tertiary);
}

.rule-dialog__actions {
  display: flex;
  gap: 4px;
}

.rule-dialog__table {
  overflow: hidden;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.rule-dialog__head,
.rule-dialog__row {
  display: grid;
  grid-template-columns: 1.6fr 2.2fr 0.6fr 0.9fr 0.7fr 0.6fr;
  gap: 10px;
  align-items: center;
  padding: 9px 12px;
  font-size: 12px;
}

.rule-dialog__head {
  font-weight: 500;
  color: var(--text-tertiary);
  background: var(--bg-subtle);
  border-bottom: 1px solid var(--border-default);
}

.rule-dialog__row {
  color: var(--text-primary);
  border-bottom: 1px solid var(--border-muted);

  &:last-child { border-bottom: none; }
}

.rule-dialog__name {
  font-weight: 500;
}

.rule-dialog__rule {
  color: var(--text-secondary);
}
</style>