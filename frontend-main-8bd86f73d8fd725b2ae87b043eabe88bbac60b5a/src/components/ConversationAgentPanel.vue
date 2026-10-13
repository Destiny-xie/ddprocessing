<template>
  <div
    class="task-agent-panel"
    :class="{
      'task-agent-panel--collapsed': collapsed && !expanded,
      'task-agent-panel--expanded': expanded,
      'task-agent-panel--resizing': resizing,
    }"
    :style="panelStyle"
  >
    <header class="task-agent-panel__header">
      <div class="task-agent-panel__title-row">
        <span class="task-agent-panel__badge">
          <el-icon><MagicStick /></el-icon>
        </span>
        <div v-show="!collapsed || expanded" class="task-agent-panel__title-block">
          <h2 class="task-agent-panel__title">{{ agentTitle }}</h2>
          <span v-if="boundProfessionalAgentName" class="task-agent-panel__bound">
            {{ boundProfessionalAgentName }}
          </span>
        </div>
        <el-popover
          v-if="conversationId && (!collapsed || expanded)"
          v-model:visible="tokenUsageVisible"
          placement="bottom-end"
          :width="240"
          trigger="manual"
          popper-class="task-agent-panel__token-popover"
        >
          <template #reference>
            <button
              type="button"
              class="task-agent-panel__token-btn"
              :disabled="tokenUsageLoading"
              @click="handleShowTokenUsage"
            >
              <el-icon v-if="tokenUsageLoading" class="task-agent-panel__token-btn-icon--spin">
                <Loading />
              </el-icon>
              <el-icon v-else><Odometer /></el-icon>
              Token
            </button>
          </template>
          <div v-if="tokenUsage" class="task-agent-panel__token-stats">
            <p class="task-agent-panel__token-stats-title">Token 用量</p>
            <dl class="task-agent-panel__token-stats-list">
              <div class="task-agent-panel__token-stats-item">
                <dt>输入</dt>
                <dd>{{ formatTokenCount(tokenUsage.prompt_tokens) }}</dd>
              </div>
              <div class="task-agent-panel__token-stats-item">
                <dt>输出</dt>
                <dd>{{ formatTokenCount(tokenUsage.completion_tokens) }}</dd>
              </div>
              <div
                class="task-agent-panel__token-stats-item task-agent-panel__token-stats-item--total"
              >
                <dt>合计</dt>
                <dd>{{ formatTokenCount(tokenUsage.total_tokens) }}</dd>
              </div>
              <div class="task-agent-panel__token-stats-item">
                <dt>运行次数</dt>
                <dd>{{ tokenUsage.run_count }}</dd>
              </div>
            </dl>
          </div>
          <p v-else class="task-agent-panel__token-empty">暂无 Token 用量数据</p>
        </el-popover>
        <button
          v-if="!expanded"
          type="button"
          class="task-agent-panel__collapse-btn"
          :aria-label="collapsed ? '展开智能体' : '收起智能体'"
          @click="collapsed = !collapsed"
        >
          <el-icon>
            <component :is="collapsed ? DArrowRight : DArrowLeft" />
          </el-icon>
        </button>
      </div>
    </header>

    <div v-show="!collapsed || expanded" ref="feedRef" class="task-agent-panel__feed">
      <div v-if="!messages.length && !uploading && !loading" class="task-agent-panel__empty">
        <el-icon class="task-agent-panel__empty-icon"><ChatDotRound /></el-icon>
        <p>你的地质任务是什么？描述目标后，智能体将主动规划下一步</p>
      </div>

      <div
        v-for="msg in messages"
        :key="msg.id"
        class="task-agent-panel__message"
        :class="`task-agent-panel__message--${msg.role}`"
      >
        <div v-if="msg.role === 'assistant'" class="task-agent-panel__avatar">
          <el-icon><MagicStick /></el-icon>
        </div>
        <div class="task-agent-panel__message-main">
          <div class="task-agent-panel__bubble">
            <template v-if="msg.messageType === 'confirm' && getConfirmPayload(msg)">
              <HarnessConfirmationCard
                class="task-agent-panel__confirm-card"
                :payload="getConfirmPayload(msg)!"
                :description="getConfirmDescription(msg)"
                :loading="confirmingId === getConfirmPayload(msg)!.confirmationId"
                @confirm="emit('confirm', $event)"
                @reject="emit('reject', $event)"
              />
            </template>
            <template v-else-if="msg.role === 'user'">
              <p v-if="msg.content" class="task-agent-panel__text">{{ msg.content }}</p>
              <ul v-if="getUserAttachmentNames(msg).length" class="task-agent-panel__user-files">
                <li
                  v-for="name in getUserAttachmentNames(msg)"
                  :key="name"
                  class="task-agent-panel__user-file"
                >
                  <el-icon><Paperclip /></el-icon>
                  <span>{{ name }}</span>
                </li>
              </ul>
            </template>
            <template v-else>
              <ConversationAgentAssistantContent :msg="msg" />
              <span v-if="shouldShowTypingDots(msg)" class="task-agent-panel__typing">
                <span />
                <span />
                <span />
              </span>
            </template>
          </div>
          <time v-if="msg.createdAt" class="task-agent-panel__time" :datetime="msg.createdAt">
            {{ formatMessageTime(msg.createdAt) }}
          </time>
        </div>
      </div>

      <!-- 对话结束后的推荐追问 -->
      <div
        v-if="recommendedQuestions.length && !sending && !loading && !uploading"
        class="task-agent-panel__recommended"
      >
        <div class="task-agent-panel__recommended-header">
          <span class="task-agent-panel__recommended-dot" aria-hidden="true" />
          <p class="task-agent-panel__recommended-label">推荐追问</p>
        </div>
        <div class="task-agent-panel__recommended-list">
          <button
            v-for="(item, index) in recommendedQuestions"
            :key="item.id"
            type="button"
            class="task-agent-panel__recommended-item"
            :style="{ '--rec-delay': `${index * 60}ms` }"
            @click="handleRecommendedClick(item.prompt)"
          >
            <span class="task-agent-panel__recommended-index">{{ index + 1 }}</span>
            <span class="task-agent-panel__recommended-text">{{ item.label }}</span>
            <el-icon class="task-agent-panel__recommended-arrow"><ArrowRight /></el-icon>
          </button>
        </div>
      </div>

      <!-- 等待 SSE 首包或流式回复中：三点打字指示，替代整页 loading -->
      <div
        v-if="showTypingIndicator"
        class="task-agent-panel__message task-agent-panel__message--assistant"
      >
        <div class="task-agent-panel__avatar">
          <el-icon><MagicStick /></el-icon>
        </div>
        <div class="task-agent-panel__bubble task-agent-panel__bubble--typing">
          <span class="task-agent-panel__typing">
            <span />
            <span />
            <span />
          </span>
        </div>
      </div>

      <!-- 会话创建 / 恢复中 -->
      <div
        v-if="loading && !uploading"
        class="task-agent-panel__message task-agent-panel__message--assistant"
      >
        <div class="task-agent-panel__avatar">
          <el-icon><MagicStick /></el-icon>
        </div>
        <div class="task-agent-panel__bubble task-agent-panel__bubble--uploading">
          <div class="task-agent-panel__upload-status">
            <el-icon class="task-agent-panel__upload-icon"><Loading /></el-icon>
            <div>
              <p class="task-agent-panel__upload-title">正在准备会话…</p>
            </div>
          </div>
        </div>
      </div>

      <!-- 文件上传中：用户侧进度提示 -->
      <div v-if="uploading" class="task-agent-panel__message task-agent-panel__message--user">
        <div class="task-agent-panel__bubble task-agent-panel__bubble--uploading">
          <div class="task-agent-panel__upload-status">
            <el-icon class="task-agent-panel__upload-icon"><Loading /></el-icon>
            <div>
              <p class="task-agent-panel__upload-title">正在上传文件…</p>
              <p v-if="uploadingFileName" class="task-agent-panel__upload-filename">
                {{ uploadingFileName }}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-show="!collapsed || expanded" class="task-agent-panel__files">
      <button
        type="button"
        class="task-agent-panel__files-all"
        @click="emit('open-conversation-files')"
      >
        <el-icon><Paperclip /></el-icon>
        会话文件
        <el-icon class="task-agent-panel__files-all-arrow"><ArrowRight /></el-icon>
      </button>
    </div>

    <footer v-show="!collapsed || expanded" class="task-agent-panel__composer">
      <TiptapComposer
        placeholder="描述任务或确认下一步操作"
        show-upload
        :uploading="uploading"
        :disabled="sending || loading || uploading"
        :attachments="pendingAttachments"
        :uploading-files="uploadingFiles"
        :can-send-without-text="pendingAttachments.length > 0"
        :can-stop="sending"
        @send="handleSend"
        @stop="emit('stop')"
        @upload="emit('upload', $event)"
        @remove-attachment="emit('remove-attachment', $event)"
      />
    </footer>

    <div
      v-if="canResize"
      class="task-agent-panel__resizer"
      role="separator"
      aria-orientation="vertical"
      aria-label="拖拽调整智能体面板宽度"
      title="拖拽调整宽度，双击恢复默认"
      :aria-valuenow="panelWidth"
      :aria-valuemin="MIN_PANEL_WIDTH"
      :aria-valuemax="maxPanelWidth"
      @pointerdown="onResizeStart"
      @dblclick="resetPanelWidth"
    >
      <span class="task-agent-panel__resizer-grip" aria-hidden="true">
        <i />
        <i />
        <i />
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import {
  ArrowRight,
  ChatDotRound,
  DArrowLeft,
  DArrowRight,
  Loading,
  MagicStick,
  Odometer,
  Paperclip,
} from "@element-plus/icons-vue";
import { useDebounceFn, useEventListener, useLocalStorage, useWindowSize } from "@vueuse/core";
import ConversationAgentAssistantContent from "@/components/ConversationAgentAssistantContent.vue";
import HarnessConfirmationCard from "@/components/HarnessConfirmationCard.vue";
import TiptapComposer from "@/components/TiptapComposer.vue";
import type {
  AgentMessage,
  BoundProfessionalAgent,
  ConversationTokenUsage,
  RecommendedQuestion,
} from "@/types/conversation";
import { parseConfirmPayload } from "@/types/confirmation";
import { formatMessageTime } from "@/utils/formatTime";

const agentTitle = "智能体";
const DEFAULT_PANEL_WIDTH = 380;
const MIN_PANEL_WIDTH = 280;
const MAX_PANEL_WIDTH_CAP = 720;

const props = withDefaults(
  defineProps<{
    messages: AgentMessage[];
    pendingAttachments?: Array<{ id: string; name: string }>;
    uploading?: boolean;
    uploadingFileName?: string | null;
    uploadingFiles?: Array<{ id: string; name: string }>;
    sending?: boolean;
    loading?: boolean;
    confirmingId?: string;
    conversationId?: string;
    tokenUsage?: ConversationTokenUsage | null;
    tokenUsageLoading?: boolean;
    recommendedQuestions?: RecommendedQuestion[];
    /** 会话已绑定的专业 Agent */
    boundProfessionalAgent?: BoundProfessionalAgent | null;
    /** 无右侧分栏时占满宽度，隐藏收起按钮 */
    expanded?: boolean;
  }>(),
  {
    pendingAttachments: () => [],
    tokenUsage: null,
    tokenUsageLoading: false,
    recommendedQuestions: () => [],
    boundProfessionalAgent: null,
    expanded: false,
    uploadingFiles: () => [],
  }
);

const boundProfessionalAgentName = computed(() => props.boundProfessionalAgent?.name?.trim() || "");

const emit = defineEmits<{
  send: [text: string];
  stop: [];
  upload: [file: File];
  "remove-attachment": [id: string];
  confirm: [confirmationId: string];
  reject: [confirmationId: string];
  "open-conversation-files": [];
  "show-token-usage": [];
}>();

const collapsed = useLocalStorage("conversation-agent-panel-collapsed", false);
const panelWidth = useLocalStorage("conversation-agent-panel-width", DEFAULT_PANEL_WIDTH);
const resizing = ref(false);
const tokenUsageVisible = ref(false);
const { width: windowWidth } = useWindowSize();

const maxPanelWidth = computed(() =>
  Math.max(MIN_PANEL_WIDTH, Math.min(MAX_PANEL_WIDTH_CAP, Math.floor(windowWidth.value * 0.55)))
);

const canResize = computed(() => !props.expanded && !collapsed.value);

const panelStyle = computed(() => {
  if (!canResize.value) return undefined;
  return { width: `${panelWidth.value}px` };
});

watch(
  () => props.conversationId,
  () => {
    tokenUsageVisible.value = false;
  }
);

watch(collapsed, (isCollapsed) => {
  if (isCollapsed) {
    tokenUsageVisible.value = false;
  }
});

watch(
  maxPanelWidth,
  (max) => {
    if (panelWidth.value > max) {
      panelWidth.value = max;
    } else if (panelWidth.value < MIN_PANEL_WIDTH) {
      panelWidth.value = MIN_PANEL_WIDTH;
    }
  },
  { immediate: true }
);

function clampPanelWidth(width: number) {
  return Math.min(maxPanelWidth.value, Math.max(MIN_PANEL_WIDTH, Math.round(width)));
}

function onResizeStart(event: PointerEvent) {
  if (!canResize.value || event.button !== 0) return;
  event.preventDefault();

  const startX = event.clientX;
  const startWidth = panelWidth.value;
  resizing.value = true;
  document.body.style.cursor = "col-resize";
  document.body.style.userSelect = "none";

  const stopMove = useEventListener(window, "pointermove", (moveEvent: PointerEvent) => {
    panelWidth.value = clampPanelWidth(startWidth + (moveEvent.clientX - startX));
  });

  const stopUp = useEventListener(window, "pointerup", () => {
    resizing.value = false;
    document.body.style.cursor = "";
    document.body.style.userSelect = "";
    stopMove();
    stopUp();
  });
}

function resetPanelWidth() {
  panelWidth.value = DEFAULT_PANEL_WIDTH;
}

function formatTokenCount(value: number) {
  return value.toLocaleString("zh-CN");
}

function handleShowTokenUsage() {
  emit("show-token-usage");
  tokenUsageVisible.value = true;
}

const feedRef = ref<HTMLElement | null>(null);

/**
 * sending 且当前没有正在流式的 assistant 气泡时显示三点指示。
 * 只看 streaming，不看历史 segments：handoff resume 前一轮可能已有内容，
 * 但新一轮首包前仍需要 loading，避免看起来卡住。
 */
const showTypingIndicator = computed(
  () => props.sending && !props.messages.some((msg) => msg.role === "assistant" && msg.streaming)
);

const scrollToBottom = useDebounceFn(async () => {
  await nextTick();
  if (feedRef.value) {
    feedRef.value.scrollTop = feedRef.value.scrollHeight;
  }
}, 50);

watch(
  () => props.messages.length,
  () => scrollToBottom(),
  { immediate: true }
);

watch(
  () => props.messages.at(-1)?.content,
  () => scrollToBottom()
);

watch(
  () =>
    props.messages
      .filter((msg) => msg.role === "assistant" && msg.streaming)
      .map((msg) =>
        msg.segments?.map((segment) => (segment.kind === "text" ? segment.text : "")).join("")
      )
      .join("|"),
  () => scrollToBottom()
);

watch(showTypingIndicator, (visible) => {
  if (visible) scrollToBottom();
});

watch(
  () => props.uploading,
  (visible) => {
    if (visible) scrollToBottom();
  }
);

watch(
  () => props.loading,
  (visible) => {
    if (visible) scrollToBottom();
  }
);

watch(
  () => props.recommendedQuestions.length,
  (count) => {
    if (count > 0) scrollToBottom();
  }
);

function getConfirmPayload(msg: AgentMessage) {
  return parseConfirmPayload(msg.payload);
}

function isThinkingLastSegment(msg: AgentMessage) {
  const last = msg.segments?.at(-1);
  return last?.kind === "thinking";
}

/** 文本正在流出时不显示三点，避免看起来像卡住 */
function shouldShowTypingDots(msg: AgentMessage) {
  if (!msg.streaming || isThinkingLastSegment(msg)) return false;
  const last = msg.segments?.at(-1);
  if (!last) return true;
  if (last.kind === "text" && last.text) return false;
  return true;
}

function getConfirmDescription(msg: AgentMessage) {
  const payload = getConfirmPayload(msg);
  if (!payload || payload.summary || payload.title) return "";
  const name = payload.params.original_name ?? payload.params.file_name;
  return name ? `文件：${String(name)}` : "";
}

function getUserAttachmentNames(msg: AgentMessage): string[] {
  const names = msg.payload?.attachment_names;
  return Array.isArray(names) ? names.map((item) => String(item)) : [];
}

function handleSend(text: string) {
  emit("send", text);
}

function handleRecommendedClick(prompt: string) {
  if (props.sending || props.loading || props.uploading) return;
  emit("send", prompt);
}
</script>

<style scoped lang="scss">
.task-agent-panel {
  position: relative;
  display: flex;
  flex-shrink: 0;
  flex-direction: column;
  width: 380px;
  height: 100%;
  background: var(--surface-bg);
  border-right: 1px solid var(--border-default);
  transition: width var(--transition-base);

  &--resizing {
    user-select: none;
    transition: none;
  }

  &--collapsed {
    width: 52px;

    .task-agent-panel__header {
      padding: 12px 8px;
    }

    .task-agent-panel__title-row {
      flex-direction: column;
      gap: 8px;
    }

    .task-agent-panel__collapse-btn {
      width: 100%;
    }
  }

  &--expanded {
    flex: 1;
    width: 100%;
    min-width: 0;
    border-right: none;

    .task-agent-panel__feed,
    .task-agent-panel__files,
    .task-agent-panel__composer {
      width: 100%;
      max-width: 800px;
      margin-inline: auto;
    }

    .task-agent-panel__header {
      display: flex;
      justify-content: center;

      .task-agent-panel__title-row {
        width: 100%;
        max-width: 800px;
      }
    }
  }
}

.task-agent-panel__resizer {
  position: absolute;
  top: 0;
  right: -5px;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 10px;
  height: 100%;
  touch-action: none;
  cursor: col-resize;

  &::before {
    position: absolute;
    top: 0;
    right: 4px;
    width: 1px;
    height: 100%;
    content: "";
    background: transparent;
    transition: background var(--transition-fast);
  }

  &:hover::before,
  .task-agent-panel--resizing &::before {
    background: var(--color-primary);
  }

  &:hover .task-agent-panel__resizer-grip,
  .task-agent-panel--resizing & .task-agent-panel__resizer-grip {
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);
    box-shadow: 0 1px 4px rgb(0 0 0 / 6%);

    i {
      background: var(--color-primary);
    }
  }

  @media (max-width: 768px) {
    display: none;
  }
}

.task-agent-panel__resizer-grip {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  align-items: center;
  justify-content: center;
  width: 10px;
  height: 28px;
  pointer-events: none;
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: 999px;
  transition:
    background var(--transition-fast),
    border-color var(--transition-fast),
    box-shadow var(--transition-fast);

  i {
    display: block;
    width: 3px;
    height: 3px;
    background: var(--text-quaternary);
    border-radius: 50%;
    transition: background var(--transition-fast);
  }
}

.task-agent-panel__header {
  flex-shrink: 0;
  padding: 16px 18px;
  border-bottom: 1px solid var(--border-muted);
}

.task-agent-panel__title-row {
  display: flex;
  gap: 10px;
  align-items: center;
}

.task-agent-panel__collapse-btn {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  font-size: 13px;
  color: var(--text-tertiary);
  cursor: pointer;
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  transition:
    color var(--transition-fast),
    border-color var(--transition-fast),
    background var(--transition-fast);

  &:hover {
    color: var(--color-primary);
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);
  }
}

.task-agent-panel__title-block {
  flex: 1;
  min-width: 0;
}

.task-agent-panel__bound {
  display: inline-flex;
  max-width: 100%;
  padding: 1px 8px;
  margin: 4px 0 0;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 11px;
  font-weight: 500;
  line-height: 1.4;
  color: var(--color-primary);
  white-space: nowrap;
  background: var(--color-primary-bg);
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-full);
}

.task-agent-panel__token-btn {
  display: inline-flex;
  flex-shrink: 0;
  gap: 4px;
  align-items: center;
  padding: 4px 8px;
  font-size: 11px;
  color: var(--text-secondary);
  cursor: pointer;
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  transition:
    color var(--transition-fast),
    border-color var(--transition-fast),
    background var(--transition-fast);

  &:hover:not(:disabled) {
    color: var(--color-primary);
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);
  }

  &:disabled {
    cursor: default;
    opacity: 0.7;
  }
}

.task-agent-panel__token-btn-icon--spin {
  animation: spin 1s linear infinite;
}

.task-agent-panel__token-stats-title {
  margin: 0 0 10px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.task-agent-panel__token-stats-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 0;
}

.task-agent-panel__token-stats-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;

  dt {
    margin: 0;
    color: var(--text-tertiary);
  }

  dd {
    margin: 0;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
    color: var(--text-primary);
  }

  &--total {
    padding-top: 8px;
    border-top: 1px solid var(--border-muted);

    dd {
      color: var(--color-primary);
    }
  }
}

.task-agent-panel__token-empty {
  margin: 0;
  font-size: 12px;
  color: var(--text-tertiary);
  text-align: center;
}

.task-agent-panel__badge {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  font-size: 18px;
  color: var(--color-primary);
  background: var(--color-primary-bg);
  border-radius: var(--radius-md);
}

.task-agent-panel__title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.task-agent-panel__feed {
  flex: 1;
  min-height: 0;
  padding: 16px;
  overflow-y: auto;
}

.task-agent-panel__empty {
  display: flex;
  flex-direction: column;
  gap: 8px;
  align-items: center;
  justify-content: center;
  height: 100%;
  font-size: 13px;
  color: var(--text-tertiary);
  text-align: center;
}

.task-agent-panel__empty-icon {
  font-size: 32px;
  color: var(--text-disabled);
}

.task-agent-panel__message {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;

  &--user {
    flex-direction: row-reverse;
  }
}

.task-agent-panel__processing {
  margin: 6px 0;
}

.task-agent-panel__avatar {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  font-size: 14px;
  color: var(--color-primary);
  background: var(--color-primary-bg);
  border-radius: var(--radius-full);
}

.task-agent-panel__message-main {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
  max-width: 88%;
}

.task-agent-panel__message--user .task-agent-panel__message-main {
  flex: 0 1 auto;
  align-items: flex-end;
}

.task-agent-panel__message--assistant .task-agent-panel__message-main {
  flex: 1;
  align-items: flex-start;
}

.task-agent-panel__bubble {
  min-width: 0;
  max-width: 100%;
  padding: 10px 14px;
  border-radius: var(--radius-lg);
}

.task-agent-panel__time {
  padding: 0 2px;
  font-size: 11px;
  line-height: 1.2;
  color: var(--text-quaternary);
}

.task-agent-panel__confirm-card {
  margin-top: 8px;
}

.task-agent-panel__message--user .task-agent-panel__bubble {
  color: var(--bubble-user-text);
  background: var(--bubble-user-bg);
  border-bottom-right-radius: 4px;
}

.task-agent-panel__message--assistant .task-agent-panel__bubble {
  width: 100%;
  color: var(--bubble-ai-text);
  background: var(--bubble-ai-bg);
  border: var(--bubble-ai-border);
  border-bottom-left-radius: 4px;
}

.task-agent-panel__bubble--typing {
  padding: 14px 16px;
}

.task-agent-panel__bubble--uploading {
  padding: 12px 14px;
}

.task-agent-panel__message--user .task-agent-panel__bubble--uploading {
  color: var(--bubble-user-text);
  background: var(--bubble-user-bg);

  .task-agent-panel__upload-title,
  .task-agent-panel__upload-icon {
    color: var(--bubble-user-text);
  }

  .task-agent-panel__upload-filename {
    color: inherit;
    opacity: 0.85;
  }
}

.task-agent-panel__message--assistant .task-agent-panel__bubble--uploading {
  background: var(--color-primary-bg);
  border: 1px solid var(--color-primary-border);
}

.task-agent-panel__upload-status {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.task-agent-panel__upload-icon {
  flex-shrink: 0;
  margin-top: 2px;
  font-size: 16px;
  color: var(--color-primary);
  animation: spin 1s linear infinite;
}

.task-agent-panel__upload-title {
  margin: 0;
  font-size: 13px;
  font-weight: 500;
  color: var(--color-primary);
}

.task-agent-panel__upload-filename {
  margin: 4px 0 0;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 12px;
  color: var(--text-secondary);
  white-space: nowrap;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.task-agent-panel__text {
  margin: 0;
  font-size: 13px;
  line-height: 1.6;
}

.task-agent-panel__message--user .task-agent-panel__text {
  white-space: pre-wrap;
}

.task-agent-panel__user-files {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 0;
  margin: 0;
  list-style: none;

  .task-agent-panel__text + & {
    margin-top: 8px;
  }
}

.task-agent-panel__user-file {
  display: flex;
  gap: 4px;
  align-items: center;
  font-size: 12px;
  opacity: 0.92;

  .el-icon {
    flex-shrink: 0;
    font-size: 12px;
  }

  span {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.task-agent-panel__typing {
  display: inline-flex;
  gap: 3px;
  margin-top: 6px;

  span {
    width: 5px;
    height: 5px;
    background: var(--text-tertiary);
    border-radius: 50%;
    animation: typing-bounce 1.2s ease-in-out infinite;

    &:nth-child(2) {
      animation-delay: 0.15s;
    }

    &:nth-child(3) {
      animation-delay: 0.3s;
    }
  }
}

@keyframes typing-bounce {
  0%,
  60%,
  100% {
    opacity: 0.4;
    transform: translateY(0);
  }

  30% {
    opacity: 1;
    transform: translateY(-4px);
  }
}

.task-agent-panel__composer {
  flex-shrink: 0;
  padding: 12px 14px 16px;
  border-top: 1px solid var(--border-muted);
}

.task-agent-panel__recommended {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 8px 0 4px;
  animation: recommended-in 280ms cubic-bezier(0.22, 1, 0.36, 1) both;
}

.task-agent-panel__recommended-header {
  display: flex;
  gap: 8px;
  align-items: center;
}

.task-agent-panel__recommended-dot {
  width: 6px;
  height: 6px;
  background: var(--color-primary);
  border-radius: var(--radius-full);
  box-shadow: 0 0 0 3px var(--color-primary-bg);
}

.task-agent-panel__recommended-label {
  margin: 0;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-tertiary);
  letter-spacing: 0.02em;
}

.task-agent-panel__recommended-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.task-agent-panel__recommended-item {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 11px 12px;
  text-align: left;
  cursor: pointer;
  background: linear-gradient(180deg, #ffffff 0%, var(--bg-muted) 100%);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
  box-shadow: var(--surface-shadow-sm);
  transition:
    border-color var(--transition-base),
    background var(--transition-base),
    box-shadow var(--transition-base),
    transform var(--transition-base);
  animation: recommended-item-in 320ms cubic-bezier(0.22, 1, 0.36, 1) both;
  animation-delay: var(--rec-delay, 0ms);

  &:hover {
    background: linear-gradient(180deg, #ffffff 0%, var(--color-primary-light) 100%);
    border-color: var(--color-primary-border);
    box-shadow: var(--surface-shadow-md);
    transform: translateY(-1px);

    .task-agent-panel__recommended-index {
      color: var(--color-primary);
      background: var(--color-primary-bg);
      border-color: var(--color-primary-border);
    }

    .task-agent-panel__recommended-text {
      color: var(--text-primary);
    }

    .task-agent-panel__recommended-arrow {
      color: var(--color-primary);
      opacity: 1;
      transform: translateX(2px);
    }
  }

  &:active {
    box-shadow: var(--surface-shadow-sm);
    transform: translateY(0);
  }
}

.task-agent-panel__recommended-index {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  margin-top: 1px;
  font-size: 11px;
  font-weight: 600;
  line-height: 1;
  color: var(--text-tertiary);
  background: var(--bg-subtle);
  border: 1px solid var(--border-muted);
  border-radius: var(--radius-full);
  transition:
    color var(--transition-fast),
    background var(--transition-fast),
    border-color var(--transition-fast);
}

.task-agent-panel__recommended-text {
  flex: 1;
  min-width: 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--text-secondary);
  transition: color var(--transition-fast);
}

.task-agent-panel__recommended-arrow {
  flex-shrink: 0;
  margin-top: 2px;
  font-size: 13px;
  color: var(--text-tertiary);
  opacity: 0.55;
  transition:
    color var(--transition-fast),
    opacity var(--transition-fast),
    transform var(--transition-fast);
}

@keyframes recommended-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes recommended-item-in {
  from {
    opacity: 0;
    transform: translateY(8px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.task-agent-panel__files {
  display: flex;
  flex-shrink: 0;
  justify-content: flex-end;
  padding: 10px 16px;
  border-top: 1px solid var(--border-muted);
}

.task-agent-panel__files-all {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  font-size: 12px;
  color: var(--text-secondary);
  cursor: pointer;
  background: transparent;
  border: none;
  transition: color var(--transition-fast);

  &:hover {
    color: var(--color-primary);

    .task-agent-panel__files-all-arrow {
      transform: translateX(2px);
    }
  }
}

.task-agent-panel__files-all-arrow {
  font-size: 12px;
  transition: transform var(--transition-fast);
}
</style>
