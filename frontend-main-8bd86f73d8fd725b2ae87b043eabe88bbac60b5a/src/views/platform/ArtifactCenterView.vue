<template>
  <div class="artifact-center">
    <section class="artifact-center__list-panel">
      <div class="artifact-center__list-head">
        <h2 class="artifact-center__title">产物中心</h2>
        <p class="artifact-center__subtitle">按会话查看与下载产物</p>
        <el-select
          v-model="selectedConversationId"
          class="artifact-center__conversation-select"
          filterable
          clearable
          placeholder="选择会话"
          :loading="projectStore.conversationsLoading"
        >
          <el-option
            v-for="item in conversationOptions"
            :key="item.id"
            :label="item.label"
            :value="item.id"
          />
        </el-select>
        <p v-if="selectedConversationId" class="artifact-center__count">
          共 {{ artifacts.length }} 个产物
        </p>
      </div>

      <div v-if="!selectedConversationId" class="artifact-center__empty">请先在上方选择会话</div>
      <div v-else-if="!artifacts.length && !artifactsLoading" class="artifact-center__empty">
        该会话暂无产物
      </div>
      <ul v-else v-loading="artifactsLoading" class="artifact-center__artifact-list">
        <li
          v-for="item in artifacts"
          :key="item.filename"
          class="artifact-center__artifact-item"
          :class="{
            'artifact-center__artifact-item--active': selectedArtifact?.filename === item.filename,
          }"
        >
          <button type="button" class="artifact-center__artifact-btn" @click="selectArtifact(item)">
            <span
              class="artifact-center__artifact-badge"
              :class="`artifact-center__artifact-badge--${fileBadge(item.filename)}`"
            >
              {{ fileBadge(item.filename).toUpperCase() }}
            </span>
            <span class="artifact-center__artifact-info">
              <span class="artifact-center__artifact-name">{{ item.filename }}</span>
              <span class="artifact-center__artifact-ext">
                {{ artifactExtension(item.filename) || "文件" }}
              </span>
            </span>
          </button>
        </li>
      </ul>
    </section>

    <section class="artifact-center__detail">
      <div v-if="!selectedArtifact" class="artifact-center__empty">选择产物查看详情</div>
      <template v-else>
        <div class="artifact-center__detail-head">
          <h3 class="artifact-center__panel-title">{{ selectedArtifact.filename }}</h3>
          <div class="artifact-center__detail-actions">
            <el-button
              v-if="canPreviewSelected"
              type="primary"
              :loading="previewLoading"
              @click="handlePreview"
            >
              预览
            </el-button>
            <el-button @click="handleDownload">下载</el-button>
            <el-button text @click="openInNewTab">新窗口打开</el-button>
          </div>
        </div>

        <dl class="artifact-center__meta">
          <div class="artifact-center__meta-row">
            <dt>文件类型</dt>
            <dd>{{ artifactExtension(selectedArtifact.filename) || "未知" }}</dd>
          </div>
          <div class="artifact-center__meta-row">
            <dt>来源会话</dt>
            <dd>{{ selectedConversationTitle || "—" }}</dd>
          </div>
        </dl>

        <div v-loading="previewLoading" class="artifact-center__preview">
          <el-alert
            v-if="previewError"
            type="warning"
            :closable="false"
            show-icon
            :title="previewError"
            class="artifact-center__preview-alert"
          />
          <img
            v-else-if="previewImageUrl"
            :src="previewImageUrl"
            :alt="selectedArtifact.filename"
            class="artifact-center__preview-image"
          />
          <pre v-else-if="previewText" class="artifact-center__preview-text">{{ previewText }}</pre>
          <div v-else class="artifact-center__preview-placeholder">
            点击「预览」查看文件内容，或直接下载
          </div>
        </div>
      </template>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  artifactExtension,
  downloadArtifactUrl,
  fetchArtifactListApi,
  isImageArtifact,
  isTextArtifact,
} from "@/api/artifact";
import { useProjectStore } from "@/stores/project";
import type { ConversationArtifact } from "@/types/artifact";

const route = useRoute();
const router = useRouter();
const projectStore = useProjectStore();

const artifacts = ref<ConversationArtifact[]>([]);
const artifactsLoading = ref(false);
const selectedArtifact = ref<ConversationArtifact | null>(null);
const previewLoading = ref(false);
const previewText = ref("");
const previewImageUrl = ref("");
const previewError = ref("");

/** 页内选择会话；与 URL query 同步，便于从会话页带入当前会话 */
const selectedConversationId = computed({
  get: () => (typeof route.query.conversationId === "string" ? route.query.conversationId : ""),
  set: (conversationId: string) => {
    router.replace({
      name: "ArtifactCenter",
      query: conversationId ? { conversationId } : {},
    });
  },
});

const conversationOptions = computed(() =>
  projectStore.conversations.map((conversation) => {
    const title = conversation.title || "未命名会话";
    const project = conversation.project_id
      ? projectStore.projects.find((item) => item.id === conversation.project_id)
      : null;
    return {
      id: conversation.id,
      label: project ? `${title} · ${project.name}` : title,
    };
  })
);

const selectedConversationTitle = computed(() => {
  if (!selectedConversationId.value) return "";
  const option = conversationOptions.value.find((item) => item.id === selectedConversationId.value);
  return option?.label ?? "";
});

const canPreviewSelected = computed(() => {
  if (!selectedArtifact.value) return false;
  const filename = selectedArtifact.value.filename;
  return isTextArtifact(filename) || isImageArtifact(filename);
});

function fileBadge(filename: string) {
  const ext = artifactExtension(filename);
  if (["pdf"].includes(ext)) return "pdf";
  if (["png", "jpg", "jpeg", "gif", "webp"].includes(ext)) return "img";
  if (["csv", "xls", "xlsx"].includes(ext)) return "csv";
  if (["txt", "md", "log", "json"].includes(ext)) return "txt";
  return "file";
}

function resetPreview() {
  previewText.value = "";
  previewImageUrl.value = "";
  previewError.value = "";
}

function selectArtifact(item: ConversationArtifact) {
  selectedArtifact.value = item;
  resetPreview();
}

async function loadArtifacts(conversationId: string) {
  artifactsLoading.value = true;
  selectedArtifact.value = null;
  resetPreview();
  try {
    artifacts.value = await fetchArtifactListApi(conversationId);
    if (artifacts.value.length === 1) {
      selectedArtifact.value = artifacts.value[0];
    }
  } catch {
    artifacts.value = [];
    ElMessage.error("产物列表加载失败");
  } finally {
    artifactsLoading.value = false;
  }
}

async function handlePreview() {
  const artifact = selectedArtifact.value;
  if (!artifact) return;

  previewLoading.value = true;
  resetPreview();

  try {
    if (isImageArtifact(artifact.filename)) {
      previewImageUrl.value = artifact.url;
      return;
    }

    if (isTextArtifact(artifact.filename)) {
      const response = await fetch(artifact.url);
      if (!response.ok) {
        previewError.value = "预览失败，请尝试下载后查看";
        return;
      }
      previewText.value = await response.text();
      return;
    }

    previewError.value = "该文件类型不支持内嵌预览，请下载后查看";
  } catch {
    previewError.value = "预览失败，请尝试下载或新窗口打开";
  } finally {
    previewLoading.value = false;
  }
}

function handleDownload() {
  const artifact = selectedArtifact.value;
  if (!artifact) return;
  downloadArtifactUrl(artifact.url, artifact.filename);
}

function openInNewTab() {
  const artifact = selectedArtifact.value;
  if (!artifact) return;
  window.open(artifact.url, "_blank", "noopener,noreferrer");
}

watch(
  selectedConversationId,
  (conversationId) => {
    if (conversationId) {
      loadArtifacts(conversationId);
    } else {
      artifacts.value = [];
      selectedArtifact.value = null;
      resetPreview();
    }
  },
  { immediate: true }
);
</script>

<style scoped lang="scss">
.artifact-center {
  display: grid;
  grid-template-columns: minmax(280px, 340px) minmax(0, 1fr);
  gap: 0;
  height: 100%;
  overflow: hidden;
  background: var(--bg-page);
}

.artifact-center__list-panel,
.artifact-center__detail {
  display: flex;
  flex-direction: column;
  min-height: 0;
  background: var(--surface-bg);
  border-right: 1px solid var(--border-default);
}

.artifact-center__detail {
  border-right: none;
}

.artifact-center__list-head,
.artifact-center__detail-head {
  flex-shrink: 0;
  padding: 14px 16px 12px;
  border-bottom: 1px solid var(--border-default);
}

.artifact-center__title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.artifact-center__subtitle {
  margin: 4px 0 10px;
  font-size: 12px;
  color: var(--text-tertiary);
}

.artifact-center__conversation-select {
  width: 100%;
}

.artifact-center__count {
  margin: 10px 0 0;
  font-size: 12px;
  color: var(--text-tertiary);
}

.artifact-center__panel-title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.artifact-center__artifact-list,
.artifact-center__preview {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

.artifact-center__artifact-list {
  padding: 8px 12px;
  margin: 0;
  list-style: none;
}

.artifact-center__artifact-btn {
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
  transition: background var(--transition-fast);

  &:hover {
    background: var(--bg-subtle);
  }
}

.artifact-center__artifact-item--active .artifact-center__artifact-btn {
  background: var(--color-primary-bg);
}

.artifact-center__artifact-badge {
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

  &--img {
    background: #8b5cf6;
  }

  &--csv {
    background: var(--color-success);
  }

  &--txt {
    background: var(--color-primary);
  }

  &--file {
    background: var(--text-tertiary);
  }
}

.artifact-center__artifact-info {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.artifact-center__artifact-name {
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  white-space: nowrap;
}

.artifact-center__artifact-ext {
  font-size: 11px;
  color: var(--text-tertiary);
}

.artifact-center__detail-head {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
}

.artifact-center__detail-actions {
  display: flex;
  flex-shrink: 0;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: flex-end;
}

.artifact-center__meta {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 20px;
  padding: 12px 16px;
  margin: 0;
  border-bottom: 1px solid var(--border-default);
}

.artifact-center__meta-row {
  display: grid;
  grid-template-columns: 64px 1fr;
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

.artifact-center__preview {
  padding: 16px;
}

.artifact-center__preview-alert {
  margin-bottom: 12px;
}

.artifact-center__preview-image {
  display: block;
  max-width: 100%;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.artifact-center__preview-text {
  padding: 12px;
  margin: 0;
  overflow: auto;
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-primary);
  overflow-wrap: break-word;
  white-space: pre-wrap;
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.artifact-center__preview-placeholder,
.artifact-center__empty {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  padding: 32px 20px;
  font-size: 13px;
  color: var(--text-tertiary);
  text-align: center;
}
</style>
