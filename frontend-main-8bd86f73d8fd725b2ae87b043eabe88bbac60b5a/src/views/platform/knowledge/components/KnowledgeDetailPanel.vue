<template>
  <section class="kb-detail">
    <div v-if="!document" class="kb-detail__empty">选择文档查看详情</div>
    <template v-else>
      <div class="kb-detail__head">
        <h3 class="kb-detail__title">{{ document.name }}</h3>
        <el-tag :type="tagType" size="small" effect="plain">{{ statusLabel }}</el-tag>
      </div>

      <dl class="kb-detail__meta">
        <div class="kb-detail__meta-row">
          <dt>类型</dt>
          <dd>{{ document.file_type.toUpperCase() }}</dd>
        </div>
        <div class="kb-detail__meta-row">
          <dt>状态</dt>
          <dd>{{ statusLabel }}</dd>
        </div>
        <div v-if="activeVersion" class="kb-detail__meta-row">
          <dt>版本</dt>
          <dd>v{{ activeVersion.version }} · {{ activeVersion.status }}</dd>
        </div>
        <div v-if="activeVersion" class="kb-detail__meta-row">
          <dt>大小</dt>
          <dd>{{ formatSize(activeVersion.size_bytes) }}</dd>
        </div>
        <div v-if="progress != null" class="kb-detail__meta-row">
          <dt>进度</dt>
          <dd>
            <el-progress :percentage="progress" :status="progressStatus" />
          </dd>
        </div>
        <div v-if="errorMessage" class="kb-detail__meta-row">
          <dt>错误</dt>
          <dd class="kb-detail__error">{{ errorMessage }}</dd>
        </div>
        <div class="kb-detail__meta-row">
          <dt>创建</dt>
          <dd>{{ formatTime(document.created_at) }}</dd>
        </div>
        <div class="kb-detail__meta-row">
          <dt>更新</dt>
          <dd>{{ formatTime(document.updated_at) }}</dd>
        </div>
      </dl>

      <div class="kb-detail__tree-head">
        <h4 class="kb-detail__section-title">文档结构</h4>
        <el-button
          text
          type="primary"
          :disabled="!ready"
          :loading="treeLoading"
          @click="emit('load-tree')"
        >
          刷新
        </el-button>
      </div>

      <div v-loading="treeLoading" class="kb-detail__tree">
        <el-alert
          v-if="!ready"
          type="info"
          :closable="false"
          show-icon
          title="文档就绪后可查看解析结构"
        />
        <el-empty v-else-if="!treeNodes.length" description="暂无结构数据" :image-size="64" />
        <el-tree
          v-else
          :data="treeData"
          node-key="id"
          default-expand-all
          :props="{ label: 'title', children: 'children' }"
        >
          <template #default="{ data }">
            <span class="kb-detail__tree-node">
              <span>{{ data.title }}</span>
              <span v-if="data.page_start != null" class="kb-detail__tree-meta">
                p.{{ data.page_start
                }}{{
                  data.page_end != null && data.page_end !== data.page_start
                    ? `-${data.page_end}`
                    : ""
                }}
              </span>
            </span>
          </template>
        </el-tree>
      </div>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed } from "vue";
import dayjs from "dayjs";
import type {
  KnowledgeDocument,
  KnowledgeDocumentIngestionSummary,
  KnowledgeDocumentStatusResult,
  KnowledgeDocumentVersion,
  KnowledgeTreeNode,
} from "@/types/knowledge";
import {
  formatIngestionLabel,
  formatIngestionSummaryLabel,
  isIngestionFailed,
  isIngestionReady,
  isIngestionSummaryFailed,
  isIngestionSummaryReady,
} from "@/composables/useKnowledgeIngestion";

interface TreeItem extends KnowledgeTreeNode {
  children: TreeItem[];
}

const props = defineProps<{
  document: KnowledgeDocument | null;
  status: KnowledgeDocumentStatusResult | null;
  /** 列表项 ingestion，status 未返回前用于展示 */
  ingestion?: KnowledgeDocumentIngestionSummary | null;
  activeVersion?: KnowledgeDocumentVersion | null;
  treeNodes: KnowledgeTreeNode[];
  treeLoading?: boolean;
}>();

const emit = defineEmits<{
  "load-tree": [];
}>();

const statusLabel = computed(() => {
  if (props.status) return formatIngestionLabel(props.status);
  return formatIngestionSummaryLabel(props.ingestion);
});
const ready = computed(
  () => isIngestionReady(props.status) || isIngestionSummaryReady(props.ingestion)
);
const failed = computed(
  () => isIngestionFailed(props.status) || isIngestionSummaryFailed(props.ingestion)
);

const activeVersion = computed(() => props.activeVersion ?? props.status?.active_version ?? null);

const tagType = computed(() => {
  if (ready.value) return "success";
  if (failed.value) return "danger";
  return "warning";
});

const progress = computed(() => props.status?.job?.progress ?? props.ingestion?.progress ?? null);
const progressStatus = computed(() => {
  if (ready.value) return "success";
  if (failed.value) return "exception";
  return undefined;
});

const errorMessage = computed(
  () =>
    props.status?.job?.error_message ||
    props.status?.active_version?.error_message ||
    props.ingestion?.error_message ||
    ""
);

const treeData = computed(() => buildTree(props.treeNodes));

function buildTree(nodes: KnowledgeTreeNode[]): TreeItem[] {
  const map = new Map<string, TreeItem>();
  nodes.forEach((node) => {
    map.set(node.id, { ...node, children: [] });
  });
  const roots: TreeItem[] = [];
  map.forEach((node) => {
    if (node.parent_id && map.has(node.parent_id)) {
      map.get(node.parent_id)!.children.push(node);
    } else {
      roots.push(node);
    }
  });
  const sortRec = (list: TreeItem[]) => {
    list.sort((a, b) => a.sort_order - b.sort_order);
    list.forEach((item) => sortRec(item.children));
  };
  sortRec(roots);
  return roots;
}

function formatTime(value: string) {
  return dayjs(value).format("YYYY-MM-DD HH:mm");
}

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
</script>

<style scoped lang="scss">
.kb-detail {
  display: flex;
  flex-direction: column;
  width: 100%;
  min-width: 0;
  height: 100%;
  min-height: 0;
  background: var(--surface-bg);
}

.kb-detail__head {
  display: flex;
  flex-shrink: 0;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-default);
}

.kb-detail__title {
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
}

.kb-detail__meta {
  display: grid;
  gap: 12px;
  padding: 16px 20px;
  margin: 0;
  border-bottom: 1px solid var(--border-default);
}

.kb-detail__meta-row {
  display: grid;
  grid-template-columns: 56px 1fr;
  gap: 8px;
  font-size: 13px;

  dt {
    margin: 0;
    color: var(--text-tertiary);
  }

  dd {
    margin: 0;
    color: var(--text-primary);
    overflow-wrap: anywhere;
  }
}

.kb-detail__error {
  color: var(--color-error);
}

.kb-detail__tree-head {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: space-between;
  padding: 12px 20px 0;
}

.kb-detail__section-title {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.kb-detail__tree {
  flex: 1;
  min-height: 0;
  padding: 12px 20px 20px;
  overflow: auto;
}

.kb-detail__tree-node {
  display: flex;
  gap: 8px;
  align-items: baseline;
  font-size: 13px;
}

.kb-detail__tree-meta {
  font-size: 11px;
  color: var(--text-tertiary);
}

.kb-detail__empty {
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
