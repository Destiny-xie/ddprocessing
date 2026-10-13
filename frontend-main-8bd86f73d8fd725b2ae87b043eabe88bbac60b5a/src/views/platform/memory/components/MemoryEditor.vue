<template>
  <div class="memory-editor">
    <div class="memory-editor__toolbar">
      <div class="memory-editor__meta">
        <span v-if="document?.version" class="memory-editor__chip">v{{ document.version }}</span>
        <span v-if="sourceLabel" class="memory-editor__chip">{{ sourceLabel }}</span>
        <span v-if="document?.updated_at" class="memory-editor__time">
          更新于 {{ formatTime(document.updated_at) }}
        </span>
        <span v-if="dirty" class="memory-editor__dirty">未保存</span>
      </div>
      <div class="memory-editor__actions">
        <el-button text :disabled="!document?.exists || loading" @click="emit('open-revisions')">
          历史版本
        </el-button>
        <el-button
          text
          :disabled="!document?.exists || loading || saving || compacting"
          :loading="compacting"
          @click="emit('compact')"
        >
          压缩
        </el-button>
        <!-- 删除能力暂时隐藏 -->
        <!--
        <el-button
          text
          type="danger"
          :disabled="!document?.exists || loading || saving"
          @click="emit('delete')"
        >
          删除
        </el-button>
        -->
        <el-button v-if="conflict" type="warning" :disabled="loading" @click="emit('reload')">
          重新加载
        </el-button>
        <el-button type="primary" :loading="saving" :disabled="!canSave" @click="handleSave">
          保存
        </el-button>
      </div>
    </div>

    <el-alert
      v-if="conflict"
      type="warning"
      :closable="false"
      show-icon
      title="记忆已被其他会话更新，请重新加载后再编辑"
      class="memory-editor__alert"
    />

    <div v-loading="loading" class="memory-editor__body">
      <el-input
        v-model="draft"
        type="textarea"
        :rows="18"
        resize="none"
        class="memory-editor__textarea"
        :disabled="loading || conflict"
        :placeholder="placeholder"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import dayjs from "dayjs";
import type { UserMemoryDocument } from "@/types/memory";

const props = withDefaults(
  defineProps<{
    document: UserMemoryDocument | null;
    loading?: boolean;
    saving?: boolean;
    compacting?: boolean;
    conflict?: boolean;
    placeholder?: string;
  }>(),
  {
    loading: false,
    saving: false,
    compacting: false,
    conflict: false,
    placeholder: "用 Markdown 记录需要长期记住的偏好与上下文…",
  }
);

const emit = defineEmits<{
  save: [content: string];
  delete: [];
  compact: [];
  reload: [];
  "open-revisions": [];
}>();

const draft = ref("");

watch(
  () => props.document,
  (doc) => {
    draft.value = doc?.content ?? "";
  },
  { immediate: true }
);

const dirty = computed(() => (props.document?.content ?? "") !== draft.value);

const canSave = computed(() => {
  if (props.loading || props.saving || props.conflict) return false;
  if (!draft.value.trim()) return false;
  return dirty.value;
});

const SOURCE_LABELS: Record<string, string> = {
  frontend: "前端编辑",
  explicit: "对话记住",
  automatic: "自动提取",
  migration: "数据迁移",
};

const sourceLabel = computed(() => {
  const type = props.document?.source_type;
  if (!type) return "";
  return SOURCE_LABELS[type] ?? type;
});

function formatTime(value: string) {
  return dayjs(value).format("YYYY-MM-DD HH:mm");
}

function handleSave() {
  const content = draft.value.trim();
  if (!content) return;
  emit("save", draft.value);
}
</script>

<style scoped lang="scss">
.memory-editor {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.memory-editor__toolbar {
  display: flex;
  flex-shrink: 0;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  padding: 14px 20px;
  border-bottom: 1px solid var(--border-default);
}

.memory-editor__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  min-width: 0;
  font-size: 12px;
  color: var(--text-tertiary);
}

.memory-editor__chip {
  padding: 1px 8px;
  color: var(--text-secondary);
  background: var(--bg-subtle);
  border-radius: 999px;
}

.memory-editor__dirty {
  color: var(--color-primary);
}

.memory-editor__actions {
  display: flex;
  flex-shrink: 0;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
}

.memory-editor__alert {
  margin: 12px 20px 0;
}

.memory-editor__body {
  flex: 1;
  min-height: 0;
  padding: 16px 20px 20px;
}

.memory-editor__textarea {
  height: 100%;

  :deep(.el-textarea__inner) {
    height: 100% !important;
    min-height: 320px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 13px;
    line-height: 1.65;
    color: var(--text-primary);
    background: var(--bg-subtle);
    border-color: var(--border-default);
    border-radius: var(--radius-md);
  }
}
</style>
