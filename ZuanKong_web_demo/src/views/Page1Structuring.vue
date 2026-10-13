<template>
  <div class="page page1">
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
              { id: 'download', label: '导出标准数据表', type: 'primary', icon: 'folderOpened' },
              { id: 'view-raw', label: '查看原始文件', type: 'default', icon: 'document' },
            ]"
            @action-click="handlePageAction"
          />
        </div>
      </header>

      <!-- ① 原始数据对照 -->
      <div v-if="activeTab === 'raw'" class="raw-grid">
        <div class="raw-panel">
          <div class="raw-panel__head">
            <span class="raw-panel__tag">坑探工程地质记录表 · 扫描原图</span>
            <el-tag size="small" effect="plain">Tc1601 · 第4页</el-tag>
          </div>
          <div class="raw-panel__img-wrap">
            <img
              :src="ocrImageSrc"
              alt="坑探工程地质记录表扫描图"
              class="raw-panel__img"
              @load="imgLoaded = true"
              @error="imgLoaded = false"
            />
            <div v-if="!imgLoaded" class="raw-panel__img-placeholder">
              <el-icon><Picture /></el-icon>
              <span>原图加载中…</span>
            </div>
          </div>
        </div>
        <div class="raw-panel">
          <div class="raw-panel__head">
            <span class="raw-panel__tag">OCR 识别文本</span>
            <el-tag size="small" type="warning" effect="plain">置信度 0.92 · 含未识别字符，待校对</el-tag>
          </div>
          <pre class="raw-panel__text raw-panel__text--ocr" contenteditable="true" @blur="handleOcrEdit($event)">{{ ocrText }}</pre>
          <div class="raw-panel__foot">
            <span class="raw-panel__confirm-hint">
              <el-icon><CircleCheckFilled /></el-icon>
              {{ ocrConfirmed ? "已确认识别结果" : "识别含少量待校对字符，请确认" }}
            </span>
            <div class="raw-panel__confirm-actions">
              <el-button
                v-if="!ocrConfirmed"
                size="small"
                type="primary"
                plain
                @click="confirmOcr"
              >
                <el-icon class="raw-panel__confirm-icon"><Select /></el-icon>
                确认识别结果
              </el-button>
              <el-tag v-else size="small" type="success" effect="light">
                <el-icon class="raw-panel__confirm-icon"><CircleCheckFilled /></el-icon>
                已确认
              </el-tag>
            </div>
          </div>
        </div>
      </div>

      <!-- ② 标准数据表 -->
      <div v-if="activeTab === 'tables'">
        <p class="tables-summary">
          本次结构化共处理 <b class="tables-summary__num">{{ GLOBAL_STRUCTURED_STATS.钻孔总数 }}</b> 个钻孔、累计进尺 <b class="tables-summary__num">{{ GLOBAL_STRUCTURED_STATS.总进尺.toLocaleString() }}</b> m，圈定
          <b class="tables-summary__num">{{ GLOBAL_STRUCTURED_STATS.地质分层数 }}</b> 个地质分层、识别
          <b class="tables-summary__num">{{ GLOBAL_STRUCTURED_STATS.地质事件数 }}</b> 个地质事件；全部数据共采集化验样品
          <b class="tables-summary__num">{{ sampleAssays.length.toLocaleString() }}</b> 件，记录测斜数据
          <b class="tables-summary__num">{{ GLOBAL_STRUCTURED_STATS.测斜记录数 }}</b> 条。以下按 6 类逻辑对象分表展示。
        </p>
        <div class="tables">
          <div class="tables__tabs">
            <el-radio-group v-model="activeTable" size="small">
              <el-radio-button value="hole">钻孔信息（{{ holeRecords.length }}）</el-radio-button>
              <el-radio-button value="survey">测斜记录（{{ surveyRecords.length }}）</el-radio-button>
              <el-radio-button value="geology">地质分层（{{ geologyIntervals.length }}）</el-radio-button>
              <el-radio-button value="assay">采样化验（{{ sampleAssays.length }}）</el-radio-button>
              <el-radio-button value="structure">钻孔结构（{{ holeStructureRecords.length }}）</el-radio-button>
              <el-radio-button value="event">地质事件（{{ geologicalEvents.length }}）</el-radio-button>
            </el-radio-group>
            <div v-if="activeTable === 'assay'" class="tables__elements">
              <span class="tables__elements-label">元素列：</span>
              <el-checkbox-group v-model="selectedElements" size="small">
                <el-checkbox v-for="e in ELEMENTS_NEW" :key="e.key" :value="e.key" size="small">{{ e.label }}</el-checkbox>
              </el-checkbox-group>
            </div>
          </div>
          <StdDataTable v-if="activeTable === 'hole'" :columns="holeColumns" :rows="holeRecords" @export="exportTable('hole')" />
          <StdDataTable v-else-if="activeTable === 'survey'" :columns="surveyColumns" :rows="surveyRecords" @export="exportTable('survey')" />
          <StdDataTable v-else-if="activeTable === 'geology'" :columns="geologyColumns" :rows="geologyIntervals" @export="exportTable('geology')" />
          <StdDataTable v-else-if="activeTable === 'assay'" :columns="assayColumns" :rows="sampleAssays" @export="exportTable('assay')" />
          <StdDataTable v-else-if="activeTable === 'structure'" :columns="structureColumns" :rows="holeStructureRecords" @export="exportTable('structure')" />
          <StdDataTable v-else :columns="eventColumns" :rows="geologicalEvents" @export="exportTable('event')" />
        </div>
      </div>

      <!-- ③ 地质定名审查 -->
      <div v-if="activeTab === 'review'">
        <div class="review-toolbar">
          <div class="review-toolbar__actions">
            <el-button size="small" @click="reviewAll"><el-icon class="review-toolbar__btn-icon"><MagicStick /></el-icon>批量审查</el-button>
            <el-button size="small" @click="dictManageVisible = true"><el-icon class="review-toolbar__btn-icon"><Setting /></el-icon>管理词典</el-button>
          </div>
        </div>

        <div class="review-metrics-bar">
          <span class="review-metrics-bar__item">总分层 <b>{{ geologyIntervals.length }}</b></span>
          <span class="review-metrics-bar__sep">·</span>
          <span class="review-metrics-bar__item">已审核 <b>{{ reviewedCount }}</b></span>
          <span class="review-metrics-bar__sep">·</span>
          <span class="review-metrics-bar__item">建议修改 <b>{{ suggestChangeCount }}</b></span>
          <span class="review-metrics-bar__sep">·</span>
          <span class="review-metrics-bar__item">已确认 <b>{{ approvedCount }}</b></span>
        </div>

        <div class="review-hole-select">
          <span class="review-hole-select__label">钻孔：</span>
          <el-select v-model="reviewHoleCode" size="small" style="width: 120px">
            <el-option v-for="h in holeRecords" :key="h.holeCode" :label="h.holeCode" :value="h.holeCode" />
          </el-select>
        </div>

        <div class="review-table">
          <div class="review-table__head">
            <span class="review-table__col review-table__col--sm">层</span>
            <span class="review-table__col review-table__col--sm">深度</span>
            <span class="review-table__col review-table__col--md">原始定名</span>
            <span class="review-table__col review-table__col--md">建议定名</span>
            <span class="review-table__col review-table__col--md">规范定名</span>
            <span class="review-table__col review-table__col--lg">母岩 / 蚀变 / 矿化 / 构造</span>
            <span class="review-table__col review-table__col--sm">状态</span>
            <span class="review-table__col review-table__col--sm">操作</span>
          </div>
          <div v-for="item in filteredReviewList" :key="item.id" class="review-table__row" :class="{ 'review-table__row--changed': item.suggested !== item.original && item.status === 'pending', 'review-table__row--approved': item.status === 'approved' }">
            <span class="review-table__col review-table__col--sm">{{ item.layerNo }}</span>
            <span class="review-table__col review-table__col--sm">{{ item.depth }}</span>
            <span class="review-table__col review-table__col--md">{{ item.original }}</span>
            <span class="review-table__col review-table__col--md">
              <el-tag v-if="item.suggested !== item.original" size="small" type="warning" effect="light">{{ item.suggested }}</el-tag>
              <span v-else class="review-table__same">—</span>
            </span>
            <span class="review-table__col review-table__col--md">
              <el-input v-model="item.normalized" size="small" :class="{ 'review-table__input--modified': item.normalized !== item.original }" @change="handleNormalizedChange(item)" />
            </span>
            <span class="review-table__col review-table__col--lg">
              <span class="review-table__tags"><el-tag v-for="t in item.tags.slice(0, 3)" :key="t" size="small" effect="plain" class="review-table__tag">{{ t }}</el-tag></span>
            </span>
            <span class="review-table__col review-table__col--sm">
              <el-button v-if="item.status !== 'approved'" size="small" text type="primary" @click="approveItem(item)">确认</el-button>
              <el-tag v-else size="small" type="success" effect="light">已确认</el-tag>
            </span>
            <span class="review-table__col review-table__col--sm">
              <el-button size="small" text type="primary" @click="toggleExpand(item)">{{ item.expanded ? '收起' : '详情' }}</el-button>
            </span>
          </div>
        </div>

        <div v-for="item in expandedItems" :key="'detail-' + item.id" class="review-detail">
          <div class="review-detail__grid">
            <div class="review-detail__section">
              <h4 class="review-detail__title">母岩 / 原岩</h4>
              <div class="review-detail__tags"><el-tag v-for="t in item.parsed.lithology" :key="t" size="small" effect="plain">{{ t }}</el-tag><span v-if="!item.parsed.lithology.length" class="review-detail__empty">未识别</span></div>
            </div>
            <div class="review-detail__section">
              <h4 class="review-detail__title">蚀变</h4>
              <div class="review-detail__tags"><el-tag v-for="t in item.parsed.alteration" :key="t" size="small" type="warning" effect="light">{{ t }}</el-tag><span v-if="!item.parsed.alteration.length" class="review-detail__empty">未识别</span></div>
            </div>
            <div class="review-detail__section">
              <h4 class="review-detail__title">矿化</h4>
              <div class="review-detail__tags"><el-tag v-for="t in item.parsed.mineralization" :key="t" size="small" type="danger" effect="light">{{ t }}</el-tag><span v-if="!item.parsed.mineralization.length" class="review-detail__empty">未识别</span></div>
            </div>
            <div class="review-detail__section">
              <h4 class="review-detail__title">构造改造</h4>
              <div class="review-detail__tags"><el-tag v-for="t in item.parsed.structure" :key="t" size="small" effect="plain">{{ t }}</el-tag><span v-if="!item.parsed.structure.length" class="review-detail__empty">未识别</span></div>
            </div>
            <div class="review-detail__section">
              <h4 class="review-detail__title">脉体</h4>
              <div class="review-detail__tags"><el-tag v-for="t in item.parsed.vein" :key="t" size="small" effect="plain">{{ t }}</el-tag><span v-if="!item.parsed.vein.length" class="review-detail__empty">未识别</span></div>
            </div>
            <div class="review-detail__section">
              <h4 class="review-detail__title">接触关系</h4>
              <div class="review-detail__tags"><el-tag v-for="t in item.parsed.contact" :key="t" size="small" effect="plain">{{ t }}</el-tag><span v-if="!item.parsed.contact.length" class="review-detail__empty">未识别</span></div>
            </div>
            <div class="review-detail__section">
              <h4 class="review-detail__title">产状</h4>
              <div class="review-detail__tags"><el-tag v-for="t in item.parsed.orientation" :key="t" size="small" effect="plain">{{ t }}</el-tag><span v-if="!item.parsed.orientation.length" class="review-detail__empty">未识别</span></div>
            </div>
          </div>
          <div v-if="item.parsed.subEvents.length" class="review-detail__sub">
            <h4 class="review-detail__title">子区间地质事件</h4>
            <div class="review-detail__sub-table">
              <div class="review-detail__sub-head"><span>深度</span><span>事件描述</span></div>
              <div v-for="(ev, ei) in item.parsed.subEvents" :key="ei" class="review-detail__sub-row"><span class="review-detail__sub-depth">{{ ev.depth }}</span><span class="review-detail__sub-desc">{{ ev.description }}</span></div>
            </div>
          </div>
          <div class="review-detail__actions">
            <el-button size="small" type="primary" @click="approveItem(item)">确认规范定名</el-button>
            <el-button size="small" @click="rejectItem(item)">还原</el-button>
          </div>
        </div>

        <el-dialog v-model="dictManageVisible" title="词典映射管理" width="780px" destroy-on-close>
          <div class="dict-dialog__toolbar">
            <el-button size="small" type="primary" @click="dictAddVisible = true"><el-icon><Plus /></el-icon>添加映射</el-button>
            <el-button size="small" @click="dictUploadVisible = true"><el-icon><Upload /></el-icon>批量导入</el-button>
            <span class="dict-dialog__count">共 {{ dictEntries.length }} 条映射</span>
          </div>
          <div class="dict-dialog__scroll">
            <div class="dict-dialog__table">
              <div class="dict-dialog__head"><span>原始描述</span><span>标准术语</span><span>分类</span><span>来源</span><span>状态</span><span>操作</span></div>
              <div v-for="d in dictEntries" :key="d.id" class="dict-dialog__row" :class="{ 'dict-dialog__row--disabled': d.disabled }">
                <span>{{ d.raw }}</span><span>{{ d.standard }}</span><span>{{ d.category }}</span>
                <span><el-tag size="small" :type="d.source === '自动演进' ? 'warning' : 'info'" effect="light">{{ d.source }}</el-tag></span>
                <span><el-tag size="small" :type="d.disabled ? 'danger' : 'success'" effect="light">{{ d.disabled ? '已禁用' : '启用' }}</el-tag></span>
                <span class="dict-dialog__actions">
                  <el-button size="small" text type="primary" @click="toggleDictEntry(d.id)">{{ d.disabled ? '启用' : '禁用' }}</el-button>
                  <el-button size="small" text type="danger" @click="deleteDictEntry(d.id)">删除</el-button>
                </span>
              </div>
            </div>
          </div>
        </el-dialog>

        <el-dialog v-model="dictUploadVisible" title="上传词典" width="480px" destroy-on-close>
          <el-upload drag :auto-upload="false" :on-change="handleDictUpload" accept=".csv,.xlsx,.json">
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">拖拽文件到此处，或 <em>点击上传</em></div>
            <template #tip><div class="el-upload__tip">支持 CSV / Excel / JSON 格式词典文件</div></template>
          </el-upload>
        </el-dialog>

        <el-dialog v-model="dictAddVisible" title="添加词典映射" width="440px" destroy-on-close>
          <el-form label-position="top">
            <el-form-item label="原始描述"><el-input v-model="dictAddForm.raw" placeholder="手写/口语化描述" /></el-form-item>
            <el-form-item label="标准术语"><el-input v-model="dictAddForm.standard" placeholder="标准地质术语" /></el-form-item>
            <el-form-item label="分类">
              <el-select v-model="dictAddForm.category" placeholder="选择分类" style="width:100%">
                <el-option label="母岩" value="母岩" /><el-option label="蚀变" value="蚀变" /><el-option label="矿化" value="矿化" />
                <el-option label="构造" value="构造" /><el-option label="脉体" value="脉体" /><el-option label="接触" value="接触" />
              </el-select>
            </el-form-item>
          </el-form>
          <template #footer>
            <el-button @click="dictAddVisible = false">取消</el-button>
            <el-button type="primary" @click="handleDictAdd">确认添加</el-button>
          </template>
        </el-dialog>
      </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { CircleCheckFilled, Document, FolderOpened, Grid, MagicStick, Picture, Plus, Select, Setting, Upload, UploadFilled } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import WorkbenchStepBar from "@/components/workbench/WorkbenchStepBar.vue";
import { useRouteTab } from "@/composables/useRouteTab";
import WorkbenchActionButtons from "@/components/workbench/WorkbenchActionButtons.vue";
import StdDataTable, { type StdColumn } from "@/components/tables/StdDataTable.vue";
import { WORKBENCH_STEPS } from "@/components/workbench/constants";
import { useReviewStore, WORKFLOW_INDEX } from "@/stores/review";
import { ELEMENTS as ELEMENTS_NEW, GLOBAL_STRUCTURED_STATS, holeRecords, surveyRecords, geologyIntervals, sampleAssays, holeStructureRecords, geologicalEvents, type ElementKey } from "@/mock/structuredData";
import { DICTIONARY } from "@/mock/dictionary";
import { downloadSingleTable } from "@/composables/useExport";
import { parseGeologyDescription, type GeologyParsedResult } from "@/mock/geologyParser";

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

onMounted(() => reviewStore.setStep(0, 0));

const { activeTab, setTab } = useRouteTab(["raw", "tables", "review"], "raw");

const subTabs = [
  { key: "raw", label: "原始数据对照", icon: Document },
  { key: "tables", label: "标准数据表", icon: Grid },
  { key: "review", label: "地质定名审查", icon: MagicStick },
];

const titles: Record<string, string> = {
  raw: "原始数据对照",
  tables: "标准数据表",
  review: "地质定名审查",
};

const subtitles: Record<string, string> = {
  raw: "坑探工程地质记录表（Tc1601）扫描原图与 OCR 识别文本对照，识别结果可点击编辑校对。",
  tables: "六张标准数据表：钻孔信息、测斜记录、地质分层、采样化验、钻孔结构、地质事件。",
  review: "从长文本描述中解析母岩、蚀变、矿化、构造等信息，审查原始定名合理性并给出规范定名建议。",
};

const currentTitle = computed(() => titles[activeTab.value] || "数据集成与结构化");
const currentSubtitle = computed(() => subtitles[activeTab.value] || "");

// ---- 原始数据对照：扫描原图 + OCR 识别文本 ----
const ocrImageSrc = "/images/ocr/Snipaste_2026-09-04_23-11-08.png";
const imgLoaded = ref(true);
const ocrConfirmed = ref(false);

function confirmOcr() {
  ocrConfirmed.value = true;
  ElMessage.success("已确认识别结果（置信度 0.92），将继续进入结构化解析");
}

const ocrText = `(坑档2)
………………装……………订……………线………………
I
坑探工程地质记录表
工程编号 Tc1601    第 4 页

矿层厚度 基点 的名称(米) 标 本 样 品 附 注  地 质 描 述 及 起迄距离 水平 真 编 号 编 号(及标本素描)
灰青色带状,透镜状石英脉,其中条带状石英脉厚 5mm 左右,呈乳白色,无金属矿物充填。透镜状石英中褐铁矿化强烈,尤以 15.00-16.10m 段褐铁矿化极强,顶界产状 270-295°∠30-47°。粉砂质泥岩为 64.70-70.00m。灰褐色,粉砂泥质结构,块状构造,成分以泥质粉砂质组成,岩石蚀变弱,仅裂隙面见褐铁矿化浸染。其中顶部约 0.20m 较具挤压透镜状、网脉状石英,乳白色,未见金属矿物充填。`;

// ---- 6 个逻辑对象列定义 ----
const holeColumns: StdColumn[] = [
  { key: "id", label: "ID", width: 50, sortable: true }, { key: "holeCode", label: "钻孔编号", width: 100, sortable: true },
  { key: "x", label: "X 坐标", width: 100, type: "number", sortable: true }, { key: "y", label: "Y 坐标", width: 100, type: "number", sortable: true },
  { key: "z", label: "孔口标高 H", width: 100, type: "number", sortable: true }, { key: "totalDepth", label: "终孔深度 (m)", width: 110, type: "number", sortable: true },
  { key: "explorationLine", label: "勘探线号", width: 100 }, { key: "openDate", label: "开孔日期", width: 110 }, { key: "closeDate", label: "终孔日期", width: 110 },
  { key: "dip", label: "倾角 (°)", width: 80, type: "number" }, { key: "azimuth", label: "方位角 (°)", width: 80, type: "number" },
];
const surveyColumns: StdColumn[] = [
  { key: "id", label: "ID", width: 50, sortable: true }, { key: "holeCode", label: "钻孔编号", width: 100, sortable: true },
  { key: "fromDepth", label: "测段起始 (m)", width: 120, type: "number", sortable: true }, { key: "toDepth", label: "测段终止 (m)", width: 120, type: "number", sortable: true },
  { key: "inclination", label: "孔斜 (°)", width: 90, type: "number", sortable: true }, { key: "azimuth", label: "方位角 (°)", width: 90, type: "number", sortable: true },
];
const geologyColumns: StdColumn[] = [
  { key: "id", label: "ID", width: 50, sortable: true }, { key: "holeCode", label: "钻孔编号", width: 100, sortable: true }, { key: "layerNo", label: "层号", width: 60, sortable: true },
  { key: "fromDepth", label: "起始 (m)", width: 90, type: "number", sortable: true }, { key: "toDepth", label: "终止 (m)", width: 90, type: "number", sortable: true },
  { key: "thickness", label: "厚度 (m)", width: 90, type: "number", sortable: true }, { key: "recovery", label: "采取率 (%)", width: 90, type: "number", sortable: true },
  { key: "rockName", label: "岩矿石名称", width: 180, sortable: true }, { key: "description", label: "岩性描述", width: 300 },
];
const baseAssayColumns: StdColumn[] = [
  { key: "id", label: "ID", width: 50, sortable: true }, { key: "holeCode", label: "钻孔编号", width: 100, sortable: true }, { key: "sampleNo", label: "样号", width: 70, sortable: true },
  { key: "fromDepth", label: "起始 (m)", width: 90, type: "number", sortable: true }, { key: "toDepth", label: "终止 (m)", width: 90, type: "number", sortable: true },
  { key: "sampleLength", label: "样长 (m)", width: 80, type: "number", sortable: true }, { key: "coreLength", label: "岩矿心长 (m)", width: 100, type: "number", sortable: true },
  { key: "recovery", label: "采取率 (%)", width: 90, type: "number", sortable: true }, { key: "rockName", label: "岩矿石名称", width: 160, sortable: true },
];
const selectedElements = ref<ElementKey[]>(["Au", "Cu", "Pb", "Zn"]);
const assayColumns = computed<StdColumn[]>(() => [...baseAssayColumns, ...selectedElements.value.map((k) => { const meta = ELEMENTS_NEW.find((e) => e.key === k)!; return { key: k, label: `${meta.label} (${meta.unit})`, type: "number" as const, sortable: true, width: 100 }; })]);
const structureColumns: StdColumn[] = [
  { key: "id", label: "ID", width: 50, sortable: true }, { key: "holeCode", label: "钻孔编号", width: 100, sortable: true },
  { key: "fromDepth", label: "起始 (m)", width: 90, type: "number", sortable: true }, { key: "toDepth", label: "终止 (m)", width: 90, type: "number", sortable: true },
  { key: "diameter", label: "孔径 (mm)", width: 90, type: "number", sortable: true }, { key: "type", label: "结构类型", width: 100, sortable: true }, { key: "remark", label: "备注", width: 150 },
];
const eventColumns: StdColumn[] = [
  { key: "id", label: "ID", width: 50, sortable: true }, { key: "holeCode", label: "钻孔编号", width: 100, sortable: true },
  { key: "depth", label: "深度 (m)", width: 90, type: "number", sortable: true }, { key: "eventType", label: "事件类型", width: 110, sortable: true },
  { key: "name", label: "事件名称", width: 180, sortable: true }, { key: "description", label: "事件描述", width: 300 },
];
const activeTable = ref<"hole" | "survey" | "geology" | "assay" | "structure" | "event">("hole");

// ---- 术语词典 ----
interface DictEntry { id: string; raw: string; standard: string; category: string; hit: number; source: string; disabled: boolean; }
const dictEntries = ref<DictEntry[]>(DICTIONARY.map((d) => ({ ...d, disabled: false })));
const dictManageVisible = ref(false);
const dictUploadVisible = ref(false);
const dictAddVisible = ref(false);
const dictAddForm = reactive({ raw: "", standard: "", category: "" });

function toggleDictEntry(id: string) { const entry = dictEntries.value.find((e) => e.id === id); if (entry) { entry.disabled = !entry.disabled; ElMessage.success(`已${entry.disabled ? '禁用' : '启用'}「${entry.raw}」`); } }
function deleteDictEntry(id: string) { const entry = dictEntries.value.find((e) => e.id === id); dictEntries.value = dictEntries.value.filter((e) => e.id !== id); ElMessage.success(`已删除「${entry?.raw ?? id}」`); }
function handleDictUpload(file: any) { ElMessage.success(`词典文件「${file.name}」已接收（演示）`); dictUploadVisible.value = false; }
function handleDictAdd() { if (!dictAddForm.raw || !dictAddForm.standard || !dictAddForm.category) { ElMessage.warning("请填写完整信息"); return; } dictEntries.value.unshift({ id: `dict-${Date.now()}`, raw: dictAddForm.raw, standard: dictAddForm.standard, category: dictAddForm.category, hit: 0, source: "人工", disabled: false }); dictAddForm.raw = ""; dictAddForm.standard = ""; dictAddForm.category = ""; dictAddVisible.value = false; ElMessage.success("已添加词典映射"); }
function exportTable(key: string) { ElMessage.success(`已导出 ${key} 表（演示）`); reviewStore.advanceStep(WORKFLOW_INDEX.structuring); }
function handlePageAction(id: string) { if (id === "download") ElMessage.success("已导出结构化数据（演示）"); if (id === "view-raw") ElMessage.info("原始文件已就绪（演示）"); }
function handleOcrEdit(e: FocusEvent) { const target = e.target as HTMLElement; if (target.innerText.trim()) ElMessage.success("OCR 识别文本已更新（演示）"); }

// ---- 地质定名审查 ----
const reviewHoleCode = ref<string>(holeRecords[0]?.holeCode ?? "");
interface ReviewItem { id: number; holeCode: string; layerNo: number; depth: string; original: string; suggested: string; normalized: string; tags: string[]; parsed: GeologyParsedResult; status: "pending" | "changed" | "approved"; expanded: boolean; statusLabel: string; }
const reviewList = ref<ReviewItem[]>([]);
const expandedItems = computed(() => reviewList.value.filter((i) => i.expanded));
const filteredReviewList = computed(() => reviewList.value.filter((i) => i.holeCode === reviewHoleCode.value));
const reviewedCount = computed(() => reviewList.value.filter((i) => i.status !== "pending").length);
const suggestChangeCount = computed(() => reviewList.value.filter((i) => i.suggested !== i.original && i.status === "pending").length);
const approvedCount = computed(() => reviewList.value.filter((i) => i.status === "approved").length);

function buildReviewList() {
  reviewList.value = geologyIntervals.map((g) => {
    const parsed = parseGeologyDescription(g.rockName, g.description);
    const tags: string[] = [];
    parsed.lithology.slice(0, 2).forEach((t) => tags.push(t)); parsed.alteration.slice(0, 2).forEach((t) => tags.push(t));
    parsed.mineralization.slice(0, 1).forEach((t) => tags.push(t)); parsed.structure.slice(0, 1).forEach((t) => tags.push(t));
    const isChanged = parsed.suggestedName !== g.rockName;
    return { id: g.id, holeCode: g.holeCode, layerNo: g.layerNo, depth: `${g.fromDepth}–${g.toDepth}`, original: g.rockName, suggested: parsed.suggestedName, normalized: parsed.suggestedName, tags, parsed, status: (isChanged ? "changed" : "pending") as "changed" | "pending", expanded: false, statusLabel: isChanged ? "建议修改" : "待审核" };
  });
}
buildReviewList();
function reviewAll() { ElMessage.success(`已审查 ${geologyIntervals.length} 个分层，建议修改 ${suggestChangeCount.value} 处`); }
function toggleExpand(item: ReviewItem) { item.expanded = !item.expanded; }
function handleNormalizedChange(item: ReviewItem) { if (item.normalized !== item.original) item.status = "changed"; }
function approveItem(item: ReviewItem) { item.status = "approved"; ElMessage.success(`第${item.layerNo}层规范定名已确认：${item.normalized}`); }
function rejectItem(item: ReviewItem) { item.normalized = item.original; item.status = "pending"; ElMessage.success("已还原"); }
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

.raw-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.raw-panel { display: flex; flex-direction: column; min-width: 0; min-height: 360px; overflow: hidden; border: 1px solid var(--border-default); border-radius: var(--radius-md); }
.raw-panel__head { display: flex; gap: 8px; align-items: center; justify-content: space-between; padding: 8px 12px; background: var(--bg-subtle); border-bottom: 1px solid var(--border-default); }
.raw-panel__tag { font-size: 12px; font-weight: 500; color: var(--text-primary); }

.raw-panel__img-wrap {
  position: relative;
  flex: 1;
  min-height: 0;
  overflow: auto;
  background: var(--bg-page);
}

.raw-panel__img {
  display: block;
  width: 100%;
  height: auto;
}

.raw-panel__img-placeholder {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 260px;
  color: var(--text-tertiary);
  font-size: 12px;

  .el-icon { font-size: 30px; }
}

.raw-panel__text {
  flex: 1;
  max-height: 420px;
  padding: 12px;
  margin: 0;
  overflow: auto;
  font-size: 12px;
  line-height: 1.8;
  color: var(--text-secondary);
  white-space: pre-wrap;
  word-break: break-all;

  &:focus {
    outline: 1px solid var(--color-primary-border);
    outline-offset: -1px;
  }

  &--ocr {
    font-family: var(--font-sans);
    color: var(--text-primary);
  }
}

.raw-panel__foot {
  display: flex;
  gap: 10px;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  background: var(--bg-subtle);
  border-top: 1px solid var(--border-default);
}

.raw-panel__confirm-hint {
  display: inline-flex;
  gap: 5px;
  align-items: center;
  font-size: 12px;
  color: var(--color-warning);

  .el-icon {
    font-size: 14px;
  }
}

.raw-panel__confirm-actions {
  display: inline-flex;
  gap: 6px;
  align-items: center;
}

.raw-panel__confirm-icon {
  margin-right: 3px;
}

.tables-summary {
  margin: 0 0 14px;
  padding: 10px 14px;
  font-size: 13px;
  line-height: 1.9;
  color: var(--text-secondary);
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.tables-summary__num {
  padding: 0 1px;
  font-weight: 700;
  color: var(--color-primary);
  font-family: var(--font-mono);
}
.tables__tabs { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.tables__elements { display: flex; gap: 8px; align-items: center; }
.tables__elements-label { font-size: 12px; color: var(--text-secondary); }

.review-toolbar { display: flex; gap: 12px; align-items: center; justify-content: flex-end; width: 100%; margin-bottom: 12px; }
.review-toolbar__actions { display: flex; flex-shrink: 0; gap: 8px; align-items: center; }
.review-toolbar__btn-icon { margin-right: 4px; }
.review-metrics-bar { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; margin-bottom: 12px; font-size: 12px; color: var(--text-secondary); b { color: var(--text-primary); font-weight: 700; } }
.review-metrics-bar__sep { margin: 0 6px; color: var(--border-strong); }
.review-hole-select { display: flex; gap: 8px; align-items: center; margin-bottom: 10px; }
.review-hole-select__label { font-size: 12px; color: var(--text-secondary); }
.review-table { overflow: hidden; border: 1px solid var(--border-default); border-radius: var(--radius-md); }
.review-table__head, .review-table__row { display: grid; grid-template-columns: 36px 80px 1.2fr 1.2fr 1.2fr 1.5fr 60px 60px; gap: 6px; align-items: center; padding: 6px 10px; font-size: 12px; }
.review-table__head { font-weight: 600; color: var(--text-tertiary); background: var(--bg-subtle); border-bottom: 1px solid var(--border-default); }
.review-table__row { color: var(--text-primary); border-bottom: 1px solid var(--border-muted); &:last-child { border-bottom: none; } &:hover { background: var(--table-row-current-bg); } &--changed { background: var(--color-warning-bg); } &--approved { background: var(--color-success-bg); color: var(--color-success); } }
.review-table__col { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.review-table__same { color: var(--text-tertiary); font-size: 11px; }
.review-table__input--modified input { color: var(--color-warning) !important; font-weight: 600 !important; }
.review-table__tags { display: flex; gap: 3px; flex-wrap: wrap; }
.review-table__tag { font-size: 10px !important; }
.review-detail { padding: 14px; margin-top: 10px; background: var(--bg-page); border: 1px solid var(--border-default); border-radius: var(--radius-md); }
.review-detail__grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 14px; }
.review-detail__section { display: flex; flex-direction: column; gap: 6px; }
.review-detail__title { margin: 0; font-size: 12px; font-weight: 600; color: var(--text-primary); }
.review-detail__tags { display: flex; flex-wrap: wrap; gap: 4px; }
.review-detail__empty { font-size: 11px; color: var(--text-tertiary); font-style: italic; }
.review-detail__sub { margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border-default); }
.review-detail__sub-table { overflow: hidden; border: 1px solid var(--border-default); border-radius: var(--radius-md); }
.review-detail__sub-head, .review-detail__sub-row { display: grid; grid-template-columns: 100px 1fr; gap: 8px; padding: 5px 10px; font-size: 11px; }
.review-detail__sub-head { font-weight: 600; color: var(--text-tertiary); background: var(--bg-subtle); border-bottom: 1px solid var(--border-default); }
.review-detail__sub-row { color: var(--text-secondary); border-bottom: 1px solid var(--border-muted); &:last-child { border-bottom: none; } }
.review-detail__sub-depth { font-family: var(--font-mono); color: var(--color-primary); }
.review-detail__sub-desc { color: var(--text-secondary); }
.review-detail__actions { display: flex; gap: 8px; margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border-default); }

.dict-dialog__toolbar { display: flex; gap: 12px; align-items: center; margin-bottom: 12px; flex-shrink: 0; }
.dict-dialog__count { font-size: 12px; color: var(--text-tertiary); }
.dict-dialog__scroll { max-height: 440px; overflow-y: auto; }
.dict-dialog__table { overflow: hidden; border: 1px solid var(--border-default); border-radius: var(--radius-md); }
.dict-dialog__head, .dict-dialog__row { display: grid; grid-template-columns: 1.2fr 1.2fr 0.6fr 0.8fr 0.6fr 1fr; gap: 8px; align-items: center; padding: 8px 12px; font-size: 12px; }
.dict-dialog__head { font-weight: 500; color: var(--text-tertiary); background: var(--bg-subtle); border-bottom: 1px solid var(--border-default); }
.dict-dialog__row { color: var(--text-primary); border-bottom: 1px solid var(--border-muted); &:last-child { border-bottom: none; } &--disabled { opacity: 0.45; } }
.dict-dialog__actions { display: flex; gap: 4px; }
</style>