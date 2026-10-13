<template>
  <section class="kb-qa">
    <div class="kb-qa__head">
      <div>
        <h2 class="kb-qa__title">知识库问答</h2>
        <p class="kb-qa__subtitle">基于所选知识库检索并生成带引用的回答</p>
      </div>
    </div>

    <div class="kb-qa__toolbar">
      <el-select
        v-model="selectedIds"
        multiple
        collapse-tags
        collapse-tags-tooltip
        filterable
        placeholder="选择知识库"
        class="kb-qa__select"
      >
        <el-option v-for="item in bases" :key="item.id" :label="item.name" :value="item.id" />
        <template v-if="hasMore" #footer>
          <div class="kb-qa__select-footer">
            <el-button text type="primary" :loading="loadingMore" @click.stop="emit('load-more')">
              加载更多
            </el-button>
          </div>
        </template>
      </el-select>
      <el-input
        v-model="query"
        type="textarea"
        :rows="3"
        maxlength="500"
        show-word-limit
        placeholder="输入问题，例如：数据清洗策略是什么？"
        @keydown.enter.exact.prevent="handleAsk"
      />
      <div class="kb-qa__actions">
        <el-button :loading="searching" :disabled="!canAsk" @click="handleSearch">仅检索</el-button>
        <el-button type="primary" :loading="asking" :disabled="!canAsk" @click="handleAsk">
          提问
        </el-button>
      </div>
    </div>

    <div v-loading="asking || searching" class="kb-qa__result">
      <div v-if="!result && !searchResult" class="kb-qa__empty">
        <el-icon class="kb-qa__empty-icon"><Search /></el-icon>
        <p class="kb-qa__empty-title">输入问题并选择知识库</p>
        <p class="kb-qa__empty-desc">系统将检索相关资料，生成带引用的回答</p>
      </div>

      <template v-else-if="result">
        <div class="kb-qa__answer-card">
          <div class="kb-qa__answer-head">
            <h3 class="kb-qa__section-title">回答</h3>
            <div class="kb-qa__feedback">
              <el-button
                text
                :type="feedback === 'good' ? 'primary' : 'default'"
                @click="handleFeedback('good')"
              >
                有用
              </el-button>
              <el-button
                text
                :type="feedback === 'bad' ? 'danger' : 'default'"
                @click="handleFeedback('bad')"
              >
                无用
              </el-button>
            </div>
          </div>
          <p class="kb-qa__answer" @click="onAnswerClick" v-html="renderedAnswer" />
        </div>

        <div class="kb-qa__citations">
          <h3 class="kb-qa__section-title">引用（{{ result.citations.length }}）</h3>
          <el-empty
            v-if="!result.citations.length"
            description="未检索到相关资料"
            :image-size="56"
          />
          <ol v-else class="kb-qa__citation-list">
            <li
              v-for="(item, index) in result.citations"
              :id="`kb-citation-${index + 1}`"
              :key="`${item.document_id}-${index}`"
              class="kb-qa__citation"
              :class="{ 'kb-qa__citation--active': activeCitation === index + 1 }"
            >
              <div class="kb-qa__citation-head">
                <span class="kb-qa__citation-index">[{{ index + 1 }}]</span>
                <span class="kb-qa__citation-name">{{ item.document_name }}</span>
                <span class="kb-qa__citation-score">score {{ item.score.toFixed(4) }}</span>
              </div>
              <p v-if="item.heading_path" class="kb-qa__citation-path">{{ item.heading_path }}</p>
              <p class="kb-qa__citation-snippet">{{ item.snippet }}</p>
              <p v-if="locationText(item)" class="kb-qa__citation-loc">{{ locationText(item) }}</p>
            </li>
          </ol>
        </div>

        <el-collapse v-if="result.trace?.length" class="kb-qa__trace">
          <el-collapse-item title="检索轨迹（调试）" name="trace">
            <div
              v-for="(step, idx) in result.trace"
              :key="`${step.document_id}-${idx}`"
              class="kb-qa__trace-step"
            >
              <p class="kb-qa__trace-doc">文档 {{ shortId(step.document_id) }}</p>
              <p class="kb-qa__trace-path">{{ formatTracePath(step.path) }}</p>
            </div>
          </el-collapse-item>
        </el-collapse>
      </template>

      <template v-else-if="searchResult">
        <div class="kb-qa__citations">
          <h3 class="kb-qa__section-title">检索证据（{{ searchResult.evidence.length }}）</h3>
          <el-empty
            v-if="!searchResult.evidence.length"
            description="未检索到相关资料"
            :image-size="56"
          />
          <ol v-else class="kb-qa__citation-list">
            <li
              v-for="(item, index) in searchResult.evidence"
              :key="`${item.document_id}-${index}`"
              class="kb-qa__citation"
            >
              <div class="kb-qa__citation-head">
                <span class="kb-qa__citation-index">[{{ index + 1 }}]</span>
                <span class="kb-qa__citation-name">{{ item.document_name }}</span>
                <span class="kb-qa__citation-score">score {{ item.score.toFixed(4) }}</span>
              </div>
              <p v-if="item.heading_path" class="kb-qa__citation-path">{{ item.heading_path }}</p>
              <p class="kb-qa__citation-snippet">{{ item.snippet }}</p>
              <p v-if="locationText(item)" class="kb-qa__citation-loc">{{ locationText(item) }}</p>
            </li>
          </ol>
        </div>

        <el-collapse v-if="searchResult.trace?.length" class="kb-qa__trace">
          <el-collapse-item title="检索轨迹（调试）" name="trace">
            <div
              v-for="(step, idx) in searchResult.trace"
              :key="`${step.document_id}-${idx}`"
              class="kb-qa__trace-step"
            >
              <p class="kb-qa__trace-doc">文档 {{ shortId(step.document_id) }}</p>
              <p class="kb-qa__trace-path">{{ formatTracePath(step.path) }}</p>
            </div>
          </el-collapse-item>
        </el-collapse>
      </template>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { answerKnowledgeApi, feedbackKnowledgeApi, searchKnowledgeApi } from "@/api/knowledge";
import type {
  KnowledgeAnswerResult,
  KnowledgeBase,
  KnowledgeQueryEvidence,
  KnowledgeSearchResult,
} from "@/types/knowledge";

const props = defineProps<{
  bases: KnowledgeBase[];
  defaultBaseIds?: string[];
  hasMore?: boolean;
  loadingMore?: boolean;
}>();

const emit = defineEmits<{
  "load-more": [];
}>();

const selectedIds = ref<string[]>([]);
const query = ref("");
const asking = ref(false);
const searching = ref(false);
const result = ref<KnowledgeAnswerResult | null>(null);
const searchResult = ref<KnowledgeSearchResult | null>(null);
const feedback = ref<"good" | "bad" | "">("");
const activeCitation = ref<number | null>(null);

watch(
  () => props.defaultBaseIds,
  (ids) => {
    if (ids?.length && !selectedIds.value.length) {
      selectedIds.value = [...ids];
    }
  },
  { immediate: true }
);

const canAsk = computed(() => selectedIds.value.length > 0 && query.value.trim().length > 0);

const renderedAnswer = computed(() => {
  if (!result.value) return "";
  const escaped = escapeHtml(result.value.answer);
  return escaped.replace(/\[(\d+)\]/g, (_match, num: string) => {
    const n = Number(num);
    return `<button type="button" class="kb-qa__cite-link" data-cite="${n}">[${n}]</button>`;
  });
});

function onAnswerClick(event: MouseEvent) {
  const target = event.target as HTMLElement | null;
  if (!target?.closest) return;
  const link = target.closest(".kb-qa__cite-link") as HTMLElement | null;
  if (!link) return;
  const n = Number(link.dataset.cite);
  if (!n) return;
  activeCitation.value = n;
  document
    .getElementById(`kb-citation-${n}`)
    ?.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function escapeHtml(text: string) {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function locationText(item: KnowledgeQueryEvidence) {
  if (item.page_start != null) {
    if (item.page_end != null && item.page_end !== item.page_start) {
      return `页码 ${item.page_start}-${item.page_end}`;
    }
    return `页码 ${item.page_start}`;
  }
  if (item.sheet_name) {
    const rows =
      item.row_start != null
        ? item.row_end != null && item.row_end !== item.row_start
          ? ` 行 ${item.row_start}-${item.row_end}`
          : ` 行 ${item.row_start}`
        : "";
    return `${item.sheet_name}${rows}`;
  }
  return "";
}

function shortId(id: string) {
  return id.slice(0, 8);
}

function formatTracePath(path: string[][]) {
  return path.map((segment) => segment.join(" / ")).join(" → ");
}

async function handleAsk() {
  if (!canAsk.value) return;
  asking.value = true;
  feedback.value = "";
  activeCitation.value = null;
  searchResult.value = null;
  try {
    result.value = await answerKnowledgeApi({
      knowledge_base_ids: selectedIds.value,
      query: query.value.trim(),
      top_k: 8,
    });
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "问答失败");
  } finally {
    asking.value = false;
  }
}

async function handleSearch() {
  if (!canAsk.value) return;
  searching.value = true;
  feedback.value = "";
  activeCitation.value = null;
  result.value = null;
  try {
    searchResult.value = await searchKnowledgeApi({
      knowledge_base_ids: selectedIds.value,
      query: query.value.trim(),
      top_k: 10,
    });
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "检索失败");
  } finally {
    searching.value = false;
  }
}

async function handleFeedback(value: "good" | "bad") {
  if (!result.value) return;
  feedback.value = value;
  try {
    await feedbackKnowledgeApi({
      query: result.value.query,
      answer: result.value.answer,
      feedback: value,
      evidence_count: result.value.citations.length,
    });
    ElMessage.success("已提交反馈");
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "反馈失败");
  }
}
</script>

<style scoped lang="scss">
.kb-qa {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  overflow: hidden;
  background: var(--surface-bg);
}

.kb-qa__head {
  flex-shrink: 0;
  padding: 20px 24px 12px;
  border-bottom: 1px solid var(--border-default);
}

.kb-qa__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.kb-qa__subtitle {
  margin: 6px 0 0;
  font-size: 13px;
  color: var(--text-secondary);
}

.kb-qa__toolbar {
  display: grid;
  flex-shrink: 0;
  gap: 12px;
  padding: 16px 24px;
  border-bottom: 1px solid var(--border-default);
}

.kb-qa__select {
  width: 100%;
  max-width: 480px;
}

.kb-qa__select-footer {
  display: flex;
  justify-content: center;
  padding: 4px 0;
}

.kb-qa__actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.kb-qa__result {
  flex: 1;
  min-height: 0;
  padding: 20px 24px;
  overflow: auto;
}

.kb-qa__empty {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: center;
  justify-content: center;
  min-height: 240px;
  padding: 40px 24px;
  margin: 8px 0;
  background: var(--bg-muted);
  border: 1px dashed var(--border-default);
  border-radius: var(--radius-lg);
}

.kb-qa__empty-icon {
  font-size: 40px;
  color: var(--color-primary);
  opacity: 0.55;
}

.kb-qa__empty-title {
  margin: 0;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-secondary);
}

.kb-qa__empty-desc {
  margin: 0;
  font-size: 13px;
  color: var(--text-tertiary);
}

.kb-qa__answer-card,
.kb-qa__citations {
  margin-bottom: 20px;
}

.kb-qa__answer-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.kb-qa__section-title {
  margin: 0 0 10px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.kb-qa__answer-head .kb-qa__section-title {
  margin-bottom: 0;
}

.kb-qa__answer {
  padding: 14px 16px;
  margin: 0;
  font-size: 14px;
  line-height: 1.7;
  color: var(--text-primary);
  white-space: pre-wrap;
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);

  :deep(.kb-qa__cite-link) {
    padding: 0 2px;
    font-weight: 600;
    color: var(--color-primary);
    cursor: pointer;
    background: transparent;
    border: none;
  }
}

.kb-qa__citation-list {
  padding: 0;
  margin: 0;
  list-style: none;
}

.kb-qa__citation {
  padding: 12px 14px;
  margin-bottom: 10px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);

  &--active {
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);
  }
}

.kb-qa__citation-head {
  display: flex;
  gap: 8px;
  align-items: baseline;
  margin-bottom: 6px;
}

.kb-qa__citation-index {
  font-weight: 700;
  color: var(--color-primary);
}

.kb-qa__citation-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  white-space: nowrap;
}

.kb-qa__citation-score {
  font-size: 11px;
  color: var(--text-tertiary);
}

.kb-qa__citation-path,
.kb-qa__citation-loc {
  margin: 0 0 6px;
  font-size: 12px;
  color: var(--text-tertiary);
}

.kb-qa__citation-snippet {
  margin: 0;
  font-size: 13px;
  line-height: 1.6;
  color: var(--text-secondary);
}

.kb-qa__trace {
  margin-bottom: 20px;
  border: none;

  :deep(.el-collapse-item__header) {
    font-size: 13px;
    color: var(--text-secondary);
  }
}

.kb-qa__trace-step {
  padding: 8px 0;
  border-bottom: 1px solid var(--border-default);

  &:last-child {
    border-bottom: none;
  }
}

.kb-qa__trace-doc {
  margin: 0 0 4px;
  font-size: 12px;
  font-weight: 500;
  color: var(--text-primary);
}

.kb-qa__trace-path {
  margin: 0;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-tertiary);
}
</style>
