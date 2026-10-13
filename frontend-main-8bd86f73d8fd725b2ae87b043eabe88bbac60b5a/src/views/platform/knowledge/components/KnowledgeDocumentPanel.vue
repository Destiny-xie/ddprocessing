<template>
  <section class="kb-docs">
    <div class="kb-docs__head">
      <div class="kb-docs__head-main">
        <h3 class="kb-docs__title">{{ title || "文档" }}</h3>
        <p class="kb-docs__count">共 {{ total }} 个文档</p>
      </div>
      <div class="kb-docs__actions">
        <el-upload
          :show-file-list="false"
          :disabled="!knowledgeBaseId || uploading"
          :http-request="handleUpload"
          accept=".pdf,.docx,.xlsx,.jpg,.jpeg,.png,.webp"
          multiple
        >
          <el-button type="primary" :disabled="!knowledgeBaseId" :loading="uploading">
            上传文档
          </el-button>
        </el-upload>
      </div>
    </div>

    <div v-if="!knowledgeBaseId" class="kb-docs__empty">请选择左侧知识库</div>
    <div v-else-if="!documents.length && !loading" class="kb-docs__empty">
      暂无文档，点击右上角上传
    </div>
    <div v-else v-loading="loading" class="kb-docs__table-wrap">
      <div class="kb-docs__table">
        <el-table
          ref="tableRef"
          :data="documents"
          row-key="id"
          highlight-current-row
          height="100%"
          @row-click="onRowClick"
        >
          <el-table-column label="名称" min-width="180">
            <template #default="{ row }">
              <div class="kb-docs__name-cell">
                <span class="kb-docs__badge" :class="`kb-docs__badge--${row.file_type}`">
                  {{ fileBadge(row.file_type) }}
                </span>
                <span class="kb-docs__name">{{ row.name }}</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <div class="kb-docs__status">
                <el-tag :type="statusTagType(row.ingestion)" size="small" effect="plain">
                  {{ statusLabel(row.ingestion) }}
                </el-tag>
                <el-progress
                  v-if="showProgress(row.ingestion)"
                  :percentage="row.ingestion.progress"
                  :stroke-width="4"
                  :show-text="false"
                />
              </div>
            </template>
          </el-table-column>
          <el-table-column label="更新时间" width="160">
            <template #default="{ row }">
              {{ formatTime(row.updated_at) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="140" fixed="right">
            <template #default="{ row }">
              <el-button
                link
                type="primary"
                :disabled="!canReprocess(row.ingestion)"
                @click.stop="emit('reprocess', row)"
              >
                重处理
              </el-button>
              <el-button link type="danger" @click.stop="emit('delete', row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
      <div v-if="hasMore" class="kb-docs__load-more">
        <el-button text type="primary" :loading="loadingMore" @click="emit('load-more')">
          加载更多
        </el-button>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import type { TableInstance, UploadRequestOptions } from "element-plus";
import dayjs from "dayjs";
import type {
  KnowledgeDocumentIngestionSummary,
  KnowledgeDocumentListItem,
} from "@/types/knowledge";
import {
  formatIngestionSummaryLabel,
  isIngestionSummaryFailed,
  isIngestionSummaryReady,
  isIngestionSummaryTerminal,
} from "@/composables/useKnowledgeIngestion";

const props = defineProps<{
  title?: string;
  knowledgeBaseId: string;
  documents: KnowledgeDocumentListItem[];
  selectedId?: string;
  total?: number;
  loading?: boolean;
  loadingMore?: boolean;
  hasMore?: boolean;
  uploading?: boolean;
}>();

const emit = defineEmits<{
  upload: [file: File];
  select: [doc: KnowledgeDocumentListItem | null];
  reprocess: [doc: KnowledgeDocumentListItem];
  delete: [doc: KnowledgeDocumentListItem];
  "load-more": [];
}>();

const tableRef = ref<TableInstance>();
const total = computed(() => props.total ?? props.documents.length);

watch(
  () => [props.selectedId, props.documents] as const,
  async ([selectedId, documents]) => {
    await nextTick();
    const row = selectedId ? (documents.find((item) => item.id === selectedId) ?? null) : null;
    tableRef.value?.setCurrentRow(row ?? undefined);
  },
  { immediate: true }
);

function fileBadge(fileType: string) {
  if (fileType === "pdf") return "PDF";
  if (fileType === "docx") return "DOC";
  if (fileType === "xlsx") return "XLS";
  if (fileType === "image") return "IMG";
  return "FILE";
}

function statusLabel(ingestion: KnowledgeDocumentIngestionSummary | null) {
  return formatIngestionSummaryLabel(ingestion);
}

function statusTagType(ingestion: KnowledgeDocumentIngestionSummary | null) {
  if (isIngestionSummaryReady(ingestion)) return "success";
  if (isIngestionSummaryFailed(ingestion)) return "danger";
  return "warning";
}

function showProgress(ingestion: KnowledgeDocumentIngestionSummary | null) {
  return Boolean(ingestion && !isIngestionSummaryTerminal(ingestion));
}

function canReprocess(ingestion: KnowledgeDocumentIngestionSummary | null) {
  return isIngestionSummaryReady(ingestion) || isIngestionSummaryFailed(ingestion);
}

function formatTime(value: string) {
  return dayjs(value).format("MM-DD HH:mm");
}

function onRowClick(row: KnowledgeDocumentListItem) {
  if (row.id === props.selectedId) return;
  emit("select", row);
}

function handleUpload(options: UploadRequestOptions) {
  emit("upload", options.file as File);
}
</script>

<style scoped lang="scss">
.kb-docs {
  display: flex;
  flex-direction: column;
  width: 100%;
  min-width: 0;
  height: 100%;
  min-height: 0;
  background: var(--surface-bg);
  border-right: 1px solid var(--border-default);
}

.kb-docs__head {
  display: flex;
  flex-shrink: 0;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-default);
}

.kb-docs__title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.kb-docs__count {
  margin: 4px 0 0;
  font-size: 12px;
  color: var(--text-tertiary);
}

.kb-docs__table-wrap {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  padding: 0 8px 8px;
}

.kb-docs__table {
  flex: 1;
  min-height: 0;
}

.kb-docs__load-more {
  display: flex;
  flex-shrink: 0;
  justify-content: center;
  padding: 8px 0 4px;
}

.kb-docs__name-cell {
  display: flex;
  gap: 8px;
  align-items: center;
  min-width: 0;
}

.kb-docs__status {
  display: flex;
  flex-direction: column;
  gap: 4px;
  align-items: flex-start;
  justify-content: center;
  min-width: 0;

  :deep(.el-progress) {
    width: 72px;
  }
}

.kb-docs__badge {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 22px;
  font-size: 10px;
  font-weight: 700;
  color: var(--text-inverse);
  border-radius: 4px;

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

.kb-docs__name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.kb-docs__empty {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  padding: 32px 24px;
  margin: 12px;
  font-size: 13px;
  color: var(--text-tertiary);
  background: var(--bg-muted);
  border: 1px dashed var(--border-default);
  border-radius: var(--radius-md);
}
</style>
