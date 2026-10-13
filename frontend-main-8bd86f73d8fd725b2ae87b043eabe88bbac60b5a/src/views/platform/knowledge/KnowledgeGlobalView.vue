<template>
  <div class="kb-global">
    <section class="kb-global__list-panel">
      <div class="kb-global__head">
        <h2 class="kb-global__title">全局资料</h2>
        <p class="kb-global__subtitle">浏览平台资料并导入到个人知识库</p>
        <el-input
          v-model="keyword"
          clearable
          placeholder="搜索文档名称"
          class="kb-global__search"
        />
      </div>

      <div v-if="!filteredDocs.length && !loading" class="kb-global__empty">暂无全局文档</div>
      <ul v-else v-loading="loading" class="kb-global__list">
        <li
          v-for="item in filteredDocs"
          :key="item.id"
          class="kb-global__item"
          :class="{ 'kb-global__item--active': selected?.id === item.id }"
        >
          <button type="button" class="kb-global__btn" @click="selected = item">
            <span class="kb-global__badge" :class="`kb-global__badge--${item.file_type}`">
              {{ fileBadge(item.file_type) }}
            </span>
            <span class="kb-global__info">
              <span class="kb-global__name">{{ item.name }}</span>
              <span class="kb-global__meta">{{ item.knowledge_base_name }}</span>
            </span>
          </button>
        </li>
        <li v-if="docsHasMore && !keyword.trim()" class="kb-global__load-more">
          <el-button text type="primary" :loading="docsLoadingMore" @click="loadMoreDocs">
            加载更多
          </el-button>
        </li>
      </ul>
    </section>

    <section class="kb-global__detail">
      <div v-if="!selected" class="kb-global__empty">选择文档查看详情并导入</div>
      <template v-else>
        <div class="kb-global__detail-head">
          <h3 class="kb-global__panel-title">{{ selected.name }}</h3>
        </div>
        <dl class="kb-global__meta-list">
          <div class="kb-global__meta-row">
            <dt>来源库</dt>
            <dd>{{ selected.knowledge_base_name }}</dd>
          </div>
          <div class="kb-global__meta-row">
            <dt>类型</dt>
            <dd>{{ selected.file_type.toUpperCase() }}</dd>
          </div>
          <div class="kb-global__meta-row">
            <dt>创建时间</dt>
            <dd>{{ formatTime(selected.created_at) }}</dd>
          </div>
        </dl>

        <div class="kb-global__import">
          <h4 class="kb-global__section-title">导入到个人知识库</h4>
          <el-select
            v-model="targetKbId"
            filterable
            placeholder="选择目标知识库"
            class="kb-global__select"
          >
            <el-option v-for="item in bases" :key="item.id" :label="item.name" :value="item.id" />
            <template v-if="basesHasMore" #footer>
              <div class="kb-global__select-footer">
                <el-button
                  text
                  type="primary"
                  :loading="basesLoadingMore"
                  @click.stop="loadMoreBases"
                >
                  加载更多
                </el-button>
              </div>
            </template>
          </el-select>
          <div class="kb-global__import-actions">
            <el-button
              type="primary"
              :loading="importing === 'link'"
              :disabled="!targetKbId"
              @click="handleImport('link')"
            >
              引用导入（link）
            </el-button>
            <el-button
              :loading="importing === 'fork'"
              :disabled="!targetKbId"
              @click="handleImport('fork')"
            >
              复制导入（fork）
            </el-button>
          </div>
          <p class="kb-global__hint">
            link 即时可用并随全局更新同步；fork 会复制一份到个人库，可独立处理。
          </p>
          <p v-if="forkProgress" class="kb-global__fork-progress">{{ forkProgress }}</p>
        </div>

        <div class="kb-global__imports">
          <div class="kb-global__imports-head">
            <h4 class="kb-global__section-title">我的导入</h4>
            <el-button text type="primary" :loading="importsLoading" @click="() => loadImports()">
              刷新
            </el-button>
          </div>
          <el-empty
            v-if="!imports.length && !importsLoading"
            description="尚未导入任何全局文档"
            :image-size="56"
          />
          <ul v-else v-loading="importsLoading" class="kb-global__import-list">
            <li v-for="item in imports" :key="item.id" class="kb-global__import-item">
              <div>
                <p class="kb-global__import-id">{{ importDocName(item) }}</p>
                <p class="kb-global__import-mode">
                  {{ item.import_mode === "link" ? "引用" : "副本" }} ·
                  {{ formatTime(item.created_at) }}
                </p>
              </div>
              <el-button
                v-if="item.import_mode === 'link'"
                link
                type="danger"
                @click="handleUnimport(item)"
              >
                取消引用
              </el-button>
            </li>
          </ul>
          <div v-if="importsHasMore" class="kb-global__load-more">
            <el-button text type="primary" :loading="importsLoadingMore" @click="loadMoreImports">
              加载更多
            </el-button>
          </div>
        </div>
      </template>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import dayjs from "dayjs";
import {
  fetchKnowledgeGlobalDocumentListApi,
  fetchKnowledgeImportListApi,
  importKnowledgeGlobalDocumentApi,
  unimportKnowledgeGlobalDocumentApi,
} from "@/api/knowledge";
import { useKnowledgeBases } from "@/composables/useKnowledgeBases";
import {
  formatIngestionLabel,
  isIngestionFailed,
  isIngestionReady,
  useKnowledgeIngestion,
} from "@/composables/useKnowledgeIngestion";
import type {
  KnowledgeGlobalDocument,
  KnowledgeImport,
  KnowledgeImportMode,
} from "@/types/knowledge";
import { KNOWLEDGE_PAGE_SIZE } from "./constants";

const router = useRouter();
const {
  bases,
  loadingMore: basesLoadingMore,
  hasMore: basesHasMore,
  loadMore: loadMoreBases,
} = useKnowledgeBases();
const { waitUntilTerminal, dispose } = useKnowledgeIngestion();

const docs = ref<KnowledgeGlobalDocument[]>([]);
const loading = ref(false);
const docsLoadingMore = ref(false);
const docsPageNumber = ref(1);
const docsTotal = ref(0);
const keyword = ref("");
const selected = ref<KnowledgeGlobalDocument | null>(null);
const targetKbId = ref("");
const importing = ref<KnowledgeImportMode | "">("");
const forkProgress = ref("");
const imports = ref<KnowledgeImport[]>([]);
const importsLoading = ref(false);
const importsLoadingMore = ref(false);
const importsPageNumber = ref(1);
const importsTotal = ref(0);

const docsHasMore = computed(() => docs.value.length < docsTotal.value);
const importsHasMore = computed(() => imports.value.length < importsTotal.value);

const docNameById = computed(() => {
  const map = new Map<string, string>();
  for (const item of docs.value) {
    map.set(item.id, item.name);
  }
  return map;
});

const filteredDocs = computed(() => {
  const q = keyword.value.trim().toLowerCase();
  if (!q) return docs.value;
  return docs.value.filter(
    (item) =>
      item.name.toLowerCase().includes(q) || item.knowledge_base_name.toLowerCase().includes(q)
  );
});

function fileBadge(fileType: string) {
  if (fileType === "pdf") return "PDF";
  if (fileType === "docx") return "DOC";
  if (fileType === "xlsx") return "XLS";
  if (fileType === "image") return "IMG";
  return "FILE";
}

function formatTime(value: string) {
  return dayjs(value).format("YYYY-MM-DD HH:mm");
}

function importDocName(item: KnowledgeImport) {
  return (
    docNameById.value.get(item.source_document_id) ?? `文档 ${item.source_document_id.slice(0, 8)}`
  );
}

async function fetchDocsPage(page: number, append: boolean) {
  const data = await fetchKnowledgeGlobalDocumentListApi({
    pageNumber: page,
    pageSize: KNOWLEDGE_PAGE_SIZE,
  });
  docs.value = append ? [...docs.value, ...data.infoLists] : data.infoLists;
  docsPageNumber.value = data.pageNumber;
  docsTotal.value = Number(data.totalNumber);
  if (selected.value && !docs.value.some((item) => item.id === selected.value?.id)) {
    selected.value = null;
  }
}

async function loadDocs() {
  loading.value = true;
  try {
    await fetchDocsPage(1, false);
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "加载全局资料失败");
  } finally {
    loading.value = false;
  }
}

async function loadMoreDocs() {
  if (!docsHasMore.value || loading.value || docsLoadingMore.value) return;
  docsLoadingMore.value = true;
  try {
    await fetchDocsPage(docsPageNumber.value + 1, true);
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "加载更多失败");
  } finally {
    docsLoadingMore.value = false;
  }
}

async function fetchImportsPage(page: number, append: boolean) {
  const data = await fetchKnowledgeImportListApi({
    personal_kb_id: targetKbId.value || undefined,
    pageNumber: page,
    pageSize: KNOWLEDGE_PAGE_SIZE,
  });
  imports.value = append ? [...imports.value, ...data.infoLists] : data.infoLists;
  importsPageNumber.value = data.pageNumber;
  importsTotal.value = Number(data.totalNumber);
}

async function loadImports() {
  importsLoading.value = true;
  try {
    await fetchImportsPage(1, false);
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "加载导入列表失败");
  } finally {
    importsLoading.value = false;
  }
}

async function loadMoreImports() {
  if (!importsHasMore.value || importsLoading.value || importsLoadingMore.value) return;
  importsLoadingMore.value = true;
  try {
    await fetchImportsPage(importsPageNumber.value + 1, true);
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "加载更多失败");
  } finally {
    importsLoadingMore.value = false;
  }
}

async function handleImport(mode: KnowledgeImportMode) {
  if (!selected.value || !targetKbId.value) return;
  importing.value = mode;
  forkProgress.value = "";
  try {
    const result = await importKnowledgeGlobalDocumentApi({
      personal_kb_id: targetKbId.value,
      source_document_id: selected.value.id,
      mode,
    });
    if (result.already_imported) {
      ElMessage.info("该文档已导入过");
    } else if (mode === "link") {
      ElMessage.success("引用导入成功");
    } else if (result.document_id) {
      forkProgress.value = "复制导入已开始，正在解析索引…";
      const status = await waitUntilTerminal(result.document_id);
      if (isIngestionReady(status)) {
        forkProgress.value = "";
        ElMessage.success("复制导入已完成，可在我的知识库中使用");
        await router.push({ name: "KnowledgeManage" });
      } else if (isIngestionFailed(status)) {
        const msg = status.job?.error_message || status.active_version?.error_message || "处理失败";
        forkProgress.value = `处理失败：${msg}`;
        ElMessage.error(forkProgress.value);
      } else {
        forkProgress.value = `当前状态：${formatIngestionLabel(status)}`;
        ElMessage.warning("处理未完成，可在「我的知识库」中查看进度");
      }
    } else {
      ElMessage.success("复制导入已开始，请在我的知识库查看进度");
    }
    await loadImports();
  } catch (error) {
    forkProgress.value = "";
    ElMessage.error(error instanceof Error ? error.message : "导入失败");
  } finally {
    importing.value = "";
  }
}

async function handleUnimport(item: KnowledgeImport) {
  try {
    await ElMessageBox.confirm("确认取消对该全局文档的引用？", "取消引用", {
      type: "warning",
      confirmButtonText: "取消引用",
      cancelButtonText: "关闭",
    });
    await unimportKnowledgeGlobalDocumentApi({
      personal_kb_id: item.personal_kb_id,
      source_document_id: item.source_document_id,
    });
    ElMessage.success("已取消引用");
    await loadImports();
  } catch (error) {
    if (error === "cancel" || error === "close") return;
    ElMessage.error(error instanceof Error ? error.message : "操作失败");
  }
}

watch(targetKbId, () => {
  loadImports();
});

onMounted(async () => {
  await loadDocs();
  await loadImports();
});

onBeforeUnmount(() => {
  dispose();
});
</script>

<style scoped lang="scss">
.kb-global {
  display: grid;
  grid-template-columns: minmax(320px, 420px) minmax(0, 1fr);
  height: 100%;
  overflow: hidden;
}

.kb-global__list-panel,
.kb-global__detail {
  display: flex;
  flex-direction: column;
  min-height: 0;
  background: var(--surface-bg);
}

.kb-global__list-panel {
  border-right: 1px solid var(--border-default);
}

.kb-global__head,
.kb-global__detail-head {
  flex-shrink: 0;
  padding: 20px 20px 14px;
  border-bottom: 1px solid var(--border-default);
}

.kb-global__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.kb-global__subtitle {
  margin: 6px 0 12px;
  font-size: 13px;
  color: var(--text-secondary);
}

.kb-global__search {
  width: 100%;
}

.kb-global__list {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 4px;
  min-height: 0;
  padding: 8px 12px;
  margin: 0;
  overflow: auto;
  list-style: none;
}

.kb-global__item--active .kb-global__btn {
  background: var(--color-primary-bg);
}

.kb-global__btn {
  display: flex;
  gap: 10px;
  align-items: center;
  width: 100%;
  padding: 10px;
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-md);

  &:hover {
    background: var(--bg-subtle);
  }
}

.kb-global__badge {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  font-size: 10px;
  font-weight: 700;
  color: var(--text-inverse);
  border-radius: var(--radius-md);

  &--pdf {
    background: var(--color-error);
  }

  &--docx {
    background: var(--color-primary);
  }

  &--xlsx {
    background: var(--color-success);
  }

  &--image {
    background: #8b5cf6;
  }
}

.kb-global__info {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.kb-global__name {
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  white-space: nowrap;
}

.kb-global__meta {
  font-size: 11px;
  color: var(--text-tertiary);
}

.kb-global__panel-title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.kb-global__meta-list {
  display: grid;
  gap: 10px;
  padding: 16px 20px;
  margin: 0;
  border-bottom: 1px solid var(--border-default);
}

.kb-global__meta-row {
  display: grid;
  grid-template-columns: 72px 1fr;
  gap: 8px;
  font-size: 13px;

  dt {
    margin: 0;
    color: var(--text-tertiary);
  }

  dd {
    margin: 0;
    color: var(--text-primary);
  }
}

.kb-global__import,
.kb-global__imports {
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-default);
}

.kb-global__imports {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

.kb-global__section-title {
  margin: 0 0 12px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.kb-global__select {
  width: 100%;
  max-width: 360px;
  margin-bottom: 12px;
}

.kb-global__import-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 10px;
}

.kb-global__hint {
  margin: 0;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-tertiary);
}

.kb-global__fork-progress {
  margin: 8px 0 0;
  font-size: 12px;
  color: var(--color-primary);
}

.kb-global__imports-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.kb-global__imports-head .kb-global__section-title {
  margin-bottom: 0;
}

.kb-global__import-list {
  padding: 0;
  margin: 12px 0 0;
  list-style: none;
}

.kb-global__import-item {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  padding: 10px 0;
  border-bottom: 1px solid var(--border-default);
}

.kb-global__import-id {
  margin: 0;
  font-size: 13px;
  color: var(--text-primary);
}

.kb-global__import-mode {
  margin: 4px 0 0;
  font-size: 12px;
  color: var(--text-tertiary);
}

.kb-global__select-footer,
.kb-global__load-more {
  display: flex;
  justify-content: center;
  padding: 4px 0;
}

.kb-global__empty {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  padding: 32px 24px;
  margin: 12px;
  font-size: 13px;
  color: var(--text-tertiary);
  text-align: center;
  background: var(--bg-muted);
  border: 1px dashed var(--border-default);
  border-radius: var(--radius-md);
}
</style>
