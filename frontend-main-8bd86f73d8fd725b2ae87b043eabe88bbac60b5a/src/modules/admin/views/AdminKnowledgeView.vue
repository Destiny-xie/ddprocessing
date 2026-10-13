<template>
  <div class="admin-page kb-admin">
    <AdminPageToolbar title="知识库治理" description="超管专用：全局指标、一致性扫描与全局资料发布">
      <template #actions>
        <el-button :loading="metricsLoading || scanLoading" @click="refreshGovernance">
          刷新治理数据
        </el-button>
        <el-button type="primary" @click="createBaseVisible = true">新建全局库</el-button>
      </template>
    </AdminPageToolbar>

    <!-- 指标 -->
    <section v-loading="metricsLoading" class="admin-page__panel kb-admin__metrics">
      <div class="kb-admin__section-head">
        <h3>全局指标</h3>
      </div>
      <div class="kb-admin__metric-grid">
        <div v-for="item in metricCards" :key="item.label" class="kb-admin__metric">
          <span class="kb-admin__metric-label">{{ item.label }}</span>
          <strong class="kb-admin__metric-value">{{ item.value }}</strong>
        </div>
      </div>
    </section>

    <!-- 扫描 + 运维动作 -->
    <div class="kb-admin__row">
      <section v-loading="scanLoading" class="admin-page__panel kb-admin__scan">
        <div class="kb-admin__section-head">
          <h3>一致性扫描</h3>
        </div>
        <div class="kb-admin__scan-grid">
          <div v-for="item in scanCards" :key="item.label" class="kb-admin__scan-item">
            <span>{{ item.label }}</span>
            <strong :class="{ 'kb-admin__warn': item.warn && item.value > 0 }">
              {{ item.value }}
            </strong>
          </div>
        </div>
      </section>

      <section class="admin-page__panel kb-admin__ops">
        <div class="kb-admin__section-head">
          <h3>运维动作</h3>
        </div>
        <el-form label-position="top" class="admin-form kb-admin__ops-form" @submit.prevent>
          <el-form-item label="重索引版本 ID">
            <div class="kb-admin__ops-line">
              <el-input v-model="reindexVersionId" clearable placeholder="document version uuid" />
              <el-button type="primary" :loading="reindexing" @click="handleReindex">
                重索引
              </el-button>
            </div>
          </el-form-item>
          <el-form-item label="清理超龄终态任务">
            <el-button :loading="purging" @click="handlePurge">执行 purge-jobs</el-button>
          </el-form-item>
        </el-form>
      </section>
    </div>

    <!-- 全局库与文档 -->
    <section class="admin-page__panel">
      <div class="kb-admin__section-head kb-admin__section-head--pad">
        <div>
          <h3>全局资料发布</h3>
          <p class="kb-admin__hint">创建全局库后上传文档；用户可在「全局资料」中浏览并导入</p>
        </div>
        <div class="kb-admin__toolbar">
          <el-select
            v-model="selectedBaseId"
            filterable
            clearable
            placeholder="选择全局知识库"
            class="kb-admin__base-select"
          >
            <el-option
              v-for="item in globalBases"
              :key="item.id"
              :label="item.name"
              :value="item.id"
            />
          </el-select>
          <el-upload
            :show-file-list="false"
            :disabled="!selectedBaseId || uploading"
            :http-request="handleUpload"
            accept=".pdf,.docx,.xlsx,.jpg,.jpeg,.png,.webp"
            multiple
          >
            <el-button type="primary" :disabled="!selectedBaseId" :loading="uploading">
              上传文档
            </el-button>
          </el-upload>
          <el-button :loading="docsLoading || basesLoading" @click="refreshGlobal">刷新</el-button>
        </div>
      </div>

      <div class="admin-page__table">
        <el-table v-loading="docsLoading" :data="documents" stripe height="420">
          <el-table-column prop="name" label="文档" min-width="200" />
          <el-table-column prop="knowledge_base_name" label="所属库" min-width="140" />
          <el-table-column prop="file_type" label="类型" width="90" />
          <el-table-column label="摄取状态" width="120">
            <template #default="{ row }">
              <el-tag :type="statusTagType(row.id)" size="small" effect="plain">
                {{ statusLabel(row.id) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="创建时间" width="170">
            <template #default="{ row }">
              {{ formatTime(row.created_at) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="160" fixed="right">
            <template #default="{ row }">
              <el-button
                link
                type="primary"
                :loading="reprocessId === row.id"
                @click="handleReprocess(row)"
              >
                重处理
              </el-button>
              <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <div v-if="docsHasMore" class="kb-admin__load-more">
          <el-button text type="primary" :loading="docsLoadingMore" @click="loadMoreDocuments">
            加载更多
          </el-button>
        </div>
      </div>
    </section>

    <AdminKnowledgeGlobalBaseDialog v-model="createBaseVisible" @success="onBaseCreated" />
  </div>
</template>

<script setup lang="ts">
/**
 * 知识库超管治理页
 * @see backend/knowledge-base-api.md §6 / §8.3
 */
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import type { UploadRequestOptions } from "element-plus";
import { ElMessage, ElMessageBox } from "element-plus";
import dayjs from "dayjs";
import AdminPageToolbar from "../components/AdminPageToolbar.vue";
import AdminKnowledgeGlobalBaseDialog from "./components/AdminKnowledgeGlobalBaseDialog.vue";
import {
  confirmKnowledgeAdminGlobalUploadApi,
  createKnowledgeAdminGlobalUploadUrlApi,
  deleteKnowledgeAdminGlobalDocumentApi,
  fetchKnowledgeAdminMetricsApi,
  fetchKnowledgeAdminScanApi,
  purgeKnowledgeAdminJobsApi,
  reindexKnowledgeAdminApi,
  reprocessKnowledgeAdminGlobalDocumentApi,
} from "../api/knowledge";
import {
  fetchKnowledgeBaseListApi,
  fetchKnowledgeGlobalDocumentListApi,
  putKnowledgeFileToUploadUrl,
} from "@/api/knowledge";
import {
  assertKnowledgeFileValid,
  formatIngestionLabel,
  isIngestionFailed,
  isIngestionReady,
  resolveKnowledgeContentType,
  useKnowledgeIngestion,
} from "@/composables/useKnowledgeIngestion";
import type {
  KnowledgeAdminMetrics,
  KnowledgeAdminScan,
  KnowledgeBase,
  KnowledgeGlobalDocument,
} from "@/types/knowledge";
import { KNOWLEDGE_PAGE_SIZE } from "@/views/platform/knowledge/constants";

const metrics = ref<KnowledgeAdminMetrics | null>(null);
const scan = ref<KnowledgeAdminScan | null>(null);
const metricsLoading = ref(false);
const scanLoading = ref(false);
const reindexVersionId = ref("");
const reindexing = ref(false);
const purging = ref(false);

const globalBases = ref<KnowledgeBase[]>([]);
const basesLoading = ref(false);
const selectedBaseId = ref("");
const documents = ref<KnowledgeGlobalDocument[]>([]);
const docsLoading = ref(false);
const docsLoadingMore = ref(false);
const docsPageNumber = ref(1);
const docsTotal = ref(0);
const uploading = ref(false);
const reprocessId = ref("");
const createBaseVisible = ref(false);
const { statusMap, watchDocument, dispose } = useKnowledgeIngestion();

const docsHasMore = computed(() => documents.value.length < docsTotal.value);

const metricCards = computed(() => {
  const m = metrics.value;
  return [
    { label: "知识库", value: formatCount(m?.knowledge_base_count) },
    { label: "文档", value: formatCount(m?.document_count) },
    { label: "版本", value: formatCount(m?.version_count) },
    { label: "任务", value: formatCount(sumStatusCounts(m?.job_status_counts)) },
    { label: "已索引 chunk", value: formatCount(m?.indexed_chunk_count) },
    { label: "未索引 chunk", value: formatCount(m?.unindexed_chunk_count) },
  ];
});

const scanCards = computed(() => {
  const s = scan.value;
  return [
    {
      label: "未索引就绪版本",
      value: s ? s.unindexed_ready_versions.length : 0,
      warn: true,
    },
    { label: "滞留任务", value: s?.stale_job_count ?? 0, warn: true },
    {
      label: "悬空 active 版本",
      value: s ? s.dangling_active_versions.length : 0,
      warn: true,
    },
    { label: "失败任务", value: s?.failed_job_count ?? 0, warn: true },
  ];
});

function sumStatusCounts(counts?: Record<string, number>) {
  if (!counts) return undefined;
  return Object.values(counts).reduce((sum, n) => sum + n, 0);
}

function formatCount(value?: number) {
  if (value == null) return "—";
  return value.toLocaleString();
}

function formatTime(value: string) {
  return dayjs(value).format("YYYY-MM-DD HH:mm");
}

function statusLabel(documentId: string) {
  return formatIngestionLabel(statusMap.value[documentId]);
}

function statusTagType(documentId: string) {
  const status = statusMap.value[documentId];
  if (isIngestionReady(status)) return "success";
  if (isIngestionFailed(status)) return "danger";
  return "warning";
}

async function loadMetrics() {
  metricsLoading.value = true;
  try {
    metrics.value = await fetchKnowledgeAdminMetricsApi();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "加载指标失败");
  } finally {
    metricsLoading.value = false;
  }
}

async function loadScan() {
  scanLoading.value = true;
  try {
    scan.value = await fetchKnowledgeAdminScanApi();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "扫描失败");
  } finally {
    scanLoading.value = false;
  }
}

async function refreshGovernance() {
  await Promise.all([loadMetrics(), loadScan()]);
}

async function handleReindex() {
  const versionId = reindexVersionId.value.trim();
  if (!versionId) {
    ElMessage.warning("请输入 version_id");
    return;
  }
  reindexing.value = true;
  try {
    await reindexKnowledgeAdminApi(versionId);
    ElMessage.success("已提交重索引");
    reindexVersionId.value = "";
    await loadScan();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "重索引失败");
  } finally {
    reindexing.value = false;
  }
}

async function handlePurge() {
  try {
    await ElMessageBox.confirm("确认清理超龄终态摄取任务？", "purge-jobs", {
      type: "warning",
      confirmButtonText: "清理",
      cancelButtonText: "取消",
    });
    purging.value = true;
    const result = await purgeKnowledgeAdminJobsApi();
    ElMessage.success(`已清理 ${result.purged_jobs} 条`);
    await refreshGovernance();
  } catch (error) {
    if (error === "cancel" || error === "close") return;
    ElMessage.error(error instanceof Error ? error.message : "清理失败");
  } finally {
    purging.value = false;
  }
}

async function loadGlobalBases() {
  basesLoading.value = true;
  try {
    const data = await fetchKnowledgeBaseListApi({
      include_archived: false,
      pageNumber: 1,
      pageSize: 100,
    });
    globalBases.value = data.infoLists.filter((item) => item.scope === "global");
    if (
      selectedBaseId.value &&
      !globalBases.value.some((item) => item.id === selectedBaseId.value)
    ) {
      selectedBaseId.value = "";
    }
    if (!selectedBaseId.value && globalBases.value.length) {
      selectedBaseId.value = globalBases.value[0].id;
    }
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "加载全局库失败");
  } finally {
    basesLoading.value = false;
  }
}

async function fetchDocumentsPage(page: number, append: boolean) {
  const data = await fetchKnowledgeGlobalDocumentListApi({
    pageNumber: page,
    pageSize: KNOWLEDGE_PAGE_SIZE,
  });
  const list = data.infoLists;
  documents.value = append ? [...documents.value, ...list] : list;
  docsPageNumber.value = data.pageNumber;
  docsTotal.value = Number(data.totalNumber);
  list.forEach((doc) => watchDocument(doc.id));
}

async function loadDocuments() {
  docsLoading.value = true;
  try {
    await fetchDocumentsPage(1, false);
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "加载全局文档失败");
  } finally {
    docsLoading.value = false;
  }
}

async function loadMoreDocuments() {
  if (!docsHasMore.value || docsLoading.value || docsLoadingMore.value) return;
  docsLoadingMore.value = true;
  try {
    await fetchDocumentsPage(docsPageNumber.value + 1, true);
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "加载更多失败");
  } finally {
    docsLoadingMore.value = false;
  }
}

async function refreshGlobal() {
  await Promise.all([loadGlobalBases(), loadDocuments()]);
}

async function onBaseCreated(kb: KnowledgeBase) {
  await loadGlobalBases();
  selectedBaseId.value = kb.id;
}

async function handleUpload(options: UploadRequestOptions) {
  const file = options.file as File;
  if (!selectedBaseId.value) return;

  uploading.value = true;
  try {
    assertKnowledgeFileValid(file);
    const contentType = resolveKnowledgeContentType(file);
    const upload = await createKnowledgeAdminGlobalUploadUrlApi({
      knowledge_base_id: selectedBaseId.value,
      folder_id: null,
      original_name: file.name,
      content_type: contentType,
      size_bytes: file.size,
    });
    await putKnowledgeFileToUploadUrl(
      upload.upload_url,
      file,
      upload.headers ?? { "Content-Type": contentType }
    );
    const document = await confirmKnowledgeAdminGlobalUploadApi({
      document_id: upload.document.id,
      size_bytes: file.size,
      content_type: contentType,
    });
    watchDocument(document.id);
    ElMessage.success(`已上传：${file.name}（解析中）`);
    await loadDocuments();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "上传失败");
  } finally {
    uploading.value = false;
  }
}

async function handleReprocess(row: KnowledgeGlobalDocument) {
  reprocessId.value = row.id;
  try {
    await reprocessKnowledgeAdminGlobalDocumentApi(row.id);
    watchDocument(row.id);
    ElMessage.success("已重新提交处理");
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "重处理失败");
  } finally {
    reprocessId.value = "";
  }
}

async function handleDelete(row: KnowledgeGlobalDocument) {
  try {
    await ElMessageBox.confirm(`确认删除全局文档「${row.name}」？此操作不可恢复。`, "删除文档", {
      type: "warning",
      confirmButtonText: "删除",
      cancelButtonText: "取消",
    });
    await deleteKnowledgeAdminGlobalDocumentApi(row.id);
    ElMessage.success("已删除");
    await loadDocuments();
  } catch (error) {
    if (error === "cancel" || error === "close") return;
    ElMessage.error(error instanceof Error ? error.message : "删除失败");
  }
}

onMounted(async () => {
  await Promise.all([refreshGovernance(), refreshGlobal()]);
});

onBeforeUnmount(() => {
  dispose();
});
</script>

<style scoped lang="scss">
@use "../styles/shared";

.kb-admin {
  width: 100%;
  max-width: none;
}

.kb-admin__load-more {
  display: flex;
  justify-content: center;
  padding: 10px 0 4px;
}

.kb-admin__metrics,
.kb-admin__scan,
.kb-admin__ops {
  padding: 0;
}

.kb-admin__section-head {
  display: flex;
  gap: 16px;
  align-items: flex-start;
  justify-content: space-between;
  padding: 14px 16px 0;

  h3 {
    margin: 0;
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary);
  }

  &--pad {
    padding-bottom: 12px;
    border-bottom: 1px solid var(--admin-panel-border);
  }
}

.kb-admin__hint {
  margin: 4px 0 0;
  font-size: 12px;
  color: var(--text-tertiary);
}

.kb-admin__metric-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 10px;
  width: 100%;
  padding: 12px 16px 16px;
}

.kb-admin__metric {
  display: flex;
  flex-direction: column;
  gap: 6px;
  width: 100%;
  min-width: 0;
  min-height: 76px;
  padding: 12px 14px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);

  &:first-child {
    background: var(--color-primary-light);
    border-color: var(--color-primary-border);

    .kb-admin__metric-value {
      color: var(--color-primary-active);
    }
  }
}

.kb-admin__metric-label {
  font-size: 12px;
  color: var(--text-tertiary);
}

.kb-admin__metric-value {
  font-size: 20px;
  font-weight: 650;
  line-height: 1.2;
  color: var(--text-primary);
  letter-spacing: -0.02em;
}

.kb-admin__row {
  display: grid;
  grid-template-columns: 1.2fr 1fr;
  gap: 12px;
  width: 100%;
}

.kb-admin__scan-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  width: 100%;
  padding: 12px 16px 16px;
}

.kb-admin__scan-item {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  font-size: 13px;
  color: var(--text-secondary);
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);

  strong {
    font-size: 16px;
    color: var(--text-primary);
  }
}

.kb-admin__warn {
  color: var(--color-error) !important;
}

.kb-admin__ops-form {
  padding: 8px 16px 16px;
}

.kb-admin__ops-line {
  display: flex;
  gap: 8px;
  width: 100%;
}

.kb-admin__toolbar {
  display: flex;
  flex-shrink: 0;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.kb-admin__base-select {
  width: 220px;
}

@media (max-width: 1100px) {
  .kb-admin__metric-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .kb-admin__row {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .kb-admin__metric-grid,
  .kb-admin__scan-grid {
    grid-template-columns: 1fr;
  }

  .kb-admin__section-head--pad {
    flex-direction: column;
  }

  .kb-admin__base-select {
    width: 100%;
  }
}
</style>
