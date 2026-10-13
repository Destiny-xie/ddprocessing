<template>
  <div class="task-home" :class="{ 'task-home--workspace': isWorkspace }">
    <!-- 落地页 Hero -->
    <Transition name="hero-fade">
      <section v-if="!isWorkspace" class="task-home__landing">
        <div class="task-home__landing-bg" aria-hidden="true" />

        <div class="task-home__hero">
          <h1 class="task-home__title">你的地质任务是什么？</h1>
          <p class="task-home__desc">
            {{ landingDesc }}
          </p>

          <div class="task-home__composer-wrap">
            <ComposerProjectPicker />
            <TiptapComposer
              ref="landingComposer"
              :placeholder="landingPlaceholder"
              show-upload
              :uploading="uploading"
              :disabled="sending || loading || uploading"
              :attachments="pendingAttachments"
              :uploading-files="uploadingFiles"
              :can-send-without-text="pendingAttachments.length > 0"
              :can-stop="sending && !!conversationId"
              @send="handleSend"
              @stop="handleStop"
              @upload="handleUpload"
              @remove-attachment="removePendingAttachment"
            />
          </div>

          <div class="task-home__agent-greeting" aria-label="智能体问候">
            <p class="task-home__agent-greeting-hello">{{ agentGreeting }}</p>
            <template v-if="suggestedTasks.length">
              <p class="task-home__agent-greeting-lead">今天可以从这些开始：</p>
              <ol class="task-home__agent-greeting-list">
                <li v-for="(item, index) in suggestedTasks" :key="item.id">
                  <button
                    type="button"
                    class="task-home__agent-greeting-item"
                    @click="applyChip(item.prompt)"
                  >
                    <span class="task-home__agent-greeting-index">{{ index + 1 }}</span>
                    <span class="task-home__agent-greeting-text">{{ item.label }}</span>
                    <el-icon class="task-home__agent-greeting-arrow"><ArrowRight /></el-icon>
                  </button>
                </li>
              </ol>
            </template>
          </div>
        </div>
      </section>
    </Transition>

    <!-- 工作台：左智能体 +（可选）右组件页；分栏仅 workspace.open / 历史 latest 有 data 时开启 -->
    <Transition name="workspace-slide">
      <section
        v-if="isWorkspace"
        class="task-home__workspace"
        :class="{ 'task-home__workspace--split': workbenchSplitOpen }"
      >
        <ConversationAgentPanel
          :messages="messages"
          :pending-attachments="pendingAttachments"
          :uploading="uploading"
          :uploading-file-name="uploadingFileName"
          :uploading-files="uploadingFiles"
          :sending="sending"
          :loading="loading"
          :confirming-id="confirmingId"
          :conversation-id="conversationId"
          :token-usage="tokenUsage"
          :token-usage-loading="tokenUsageLoading"
          :recommended-questions="recommendedQuestions"
          :bound-professional-agent="boundProfessionalAgent"
          :expanded="!workbenchSplitOpen"
          @send="handleAgentSend"
          @stop="handleStop"
          @upload="handleUpload"
          @remove-attachment="removePendingAttachment"
          @confirm="handleConfirm"
          @reject="handleReject"
          @open-conversation-files="openFilesDrawer"
          @show-token-usage="loadTokenUsage"
        />
        <div v-if="workbenchSplitOpen" class="task-home__workbench">
          <header class="task-home__workbench-header">
            <div class="task-home__workbench-header-main">
              <span class="task-home__workbench-label">工作台</span>
              <WorkbenchProgressBadge v-if="displayProgress" :progress="displayProgress" />
            </div>
            <button type="button" class="task-home__workbench-action" @click="openHistoryDrawer">
              <el-icon><Clock /></el-icon>
              历史
            </button>
          </header>
          <div
            class="task-home__workbench-body"
            :class="{ 'task-home__workbench-body--idle': !workbenchPage }"
          >
            <WorkbenchPageLayout
              v-if="workbenchPage"
              :page="workbenchPage"
              :reached-step="displayProgress?.currentStep"
              @action-click="handleActionClick"
              @step-click="handleStepClick"
            />
            <div v-else-if="workbenchLoading || loading" class="task-home__workbench-empty">
              <el-icon class="task-home__workbench-empty-icon"><Loading /></el-icon>
              <p>{{ loading ? "正在准备会话" : "正在加载处理结果" }}</p>
            </div>
            <div v-else-if="uploading" class="task-home__workbench-empty">
              <el-icon class="task-home__workbench-empty-icon"><Loading /></el-icon>
              <p>正在上传文件…</p>
              <span v-if="uploadingFileName">{{ uploadingFileName }}</span>
            </div>
            <div v-else class="task-home__workbench-empty task-home__workbench-empty--idle">
              <el-icon
                class="task-home__workbench-empty-icon task-home__workbench-empty-icon--idle"
              >
                <MagicStick />
              </el-icon>
              <p>发送指令或上传数据</p>
              <span>结构化结果会显示在这里</span>
            </div>
          </div>
        </div>
      </section>
    </Transition>

    <ArtifactPreviewDrawer
      :visible="artifactVisible"
      :loading="artifactLoading"
      :file-name="artifactFileName"
      :content="artifactContent"
      :unsafe="artifactUnsafe"
      @close="closeArtifactPreview()"
    />

    <WorkbenchHistoryDrawer
      :visible="historyVisible"
      :loading="historyLoading"
      :items="workbenchHistory"
      @close="historyVisible = false"
      @select="handleSelectHistory"
    />

    <ConversationFileDrawer
      :visible="filesVisible"
      :loading="filesLoading"
      :files="conversationFiles"
      @close="filesVisible = false"
      @download="handleDownloadConversationFile"
    />
  </div>
</template>

<script setup lang="ts">
/**
 * 会话首页：落地页 Hero + 工作台（左 Agent / 右 Workbench）。
 *
 * 路由 query.conversationId 进入已有会话；
 * query.draft=1 进入新建草稿；无参数时默认打开最近会话。
 */
import { computed, ref, useTemplateRef, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ArrowRight, Clock, Loading, MagicStick } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import ConversationAgentPanel from "@/components/ConversationAgentPanel.vue";
import ComposerProjectPicker from "@/components/ComposerProjectPicker.vue";
import TiptapComposer from "@/components/TiptapComposer.vue";
import ArtifactPreviewDrawer from "@/components/ArtifactPreviewDrawer.vue";
import ConversationFileDrawer from "@/views/platform/components/ConversationFileDrawer.vue";
import WorkbenchHistoryDrawer from "@/views/platform/components/WorkbenchHistoryDrawer.vue";
import { useConversationWorkspace } from "@/composables/useConversationWorkspace";
import { useArtifactPreview } from "@/composables/useArtifactPreview";
import { useProjectStore } from "@/stores/project";
import { useUserStore } from "@/stores/user";
import WorkbenchPageLayout from "@/views/platform/workbench/components/WorkbenchPageLayout.vue";
import WorkbenchProgressBadge from "@/views/platform/workbench/components/WorkbenchProgressBadge.vue";
import type { WorkbenchStepId } from "@/views/platform/workbench/types";
import { fetchRecommendedQuestionsApi } from "@/api/conversation";
import { ApiError } from "@/types/api";
import { isPendingDataInspection } from "@/types/confirmation";
import type { RecommendedQuestion } from "@/types/conversation";
import { domainLabels } from "@/config/domain";
import { resolveArtifactPathFromAction } from "@/utils/artifactAction";

const route = useRoute();
const router = useRouter();
const projectStore = useProjectStore();
const userStore = useUserStore();
const {
  conversationId,
  messages,
  workbenchPage,
  workbenchProgress,
  workflowProgress,
  loading,
  workbenchLoading,
  uploading,
  uploadingFileName,
  uploadingFiles,
  sending,
  confirmingId,
  conversationFiles,
  workbenchHistory,
  tokenUsage,
  tokenUsageLoading,
  workspaceOpened,
  workbenchSplitOpen,
  pendingAttachments,
  recommendedQuestions,
  boundProfessionalAgent,
  reset: resetWorkspace,
  enterDraftConversation,
  autoCreateAndSend,
  sendMessage,
  stopConversation,
  appendUserMessage,
  clearRecommendedQuestions,
  stageUpload,
  removePendingAttachment,
  resolvePendingFileIds,
  clearPendingAttachments,
  loadConversationById,
  loadConversationFiles,
  loadWorkbenchHistory,
  openWorkbenchResult,
  openWorkbenchStep,
  downloadConversationFile,
  confirmMessage,
  rejectMessage,
  loadTokenUsage,
} = useConversationWorkspace();

const {
  visible: artifactVisible,
  loading: artifactLoading,
  fileName: artifactFileName,
  content: artifactContent,
  unsafe: artifactUnsafe,
  preview: previewArtifact,
  download: downloadArtifact,
  close: closeArtifactPreview,
} = useArtifactPreview(() => conversationId.value);

/** SSE workflow.progress 优先；否则用 workbench latest 自带进度 */
const displayProgress = computed(() => {
  if (workflowProgress.value) {
    const wp = workflowProgress.value;
    return {
      currentStep: Math.max(0, wp.current_step - 1),
      totalSteps: wp.total_steps,
      completedSteps: wp.completed_steps,
      currentStepTitle: wp.current_step_title,
      status: wp.status,
      steps: wp.steps,
    };
  }
  return workbenchProgress.value;
});

// —— 页面本地 UI 状态（业务数据在 useConversationWorkspace）——
/**  false=落地页 Hero，true=对话工作台（右侧分栏另由 workbenchSplitOpen 控制） */
const isWorkspace = ref(false);
const historyVisible = ref(false);
const filesVisible = ref(false);
const historyLoading = ref(false);
const filesLoading = ref(false);
const landingComposerRef = useTemplateRef<InstanceType<typeof TiptapComposer>>("landingComposer");

const greetingName = computed(() => userStore.displayName || "朋友");
const agentGreeting = computed(() => `你好，${greetingName.value}`);

/** 主界面推荐问题（不传 conversation_id） */
const suggestedTasks = ref<RecommendedQuestion[]>([]);
let suggestedTasksRequestId = 0;

async function loadSuggestedTasks() {
  const requestId = ++suggestedTasksRequestId;
  try {
    const data = await fetchRecommendedQuestionsApi(undefined, 3);
    if (requestId !== suggestedTasksRequestId) return;
    suggestedTasks.value = data.questions;
  } catch {
    if (requestId !== suggestedTasksRequestId) return;
    suggestedTasks.value = [];
  }
}

const landingDesc =
  "描述你的地质目标，智能体将主动规划下一步，并协助推进异常解释、预测与成果产出。";
const landingPlaceholder = computed(
  () => `你好，${greetingName.value}，今天想推进哪项地质任务？也可上传${domainLabels.data}文件…`
);

/** 侧栏「新会话」：回落地页并清空 workspace 状态 */
function resetToLanding() {
  isWorkspace.value = false;
  resetWorkspace();
  landingComposerRef.value?.setContent("");
}

function buildWorkspaceQuery(conversationIdValue: string) {
  return { conversationId: conversationIdValue };
}

let openingConversationId = "";
let openingConversationPromise: Promise<void> | null = null;

/** 路由 ?conversationId= 进入：恢复指定会话 */
async function openConversationFromQuery(conversationIdValue: string) {
  // 正在发送 / 已有本地消息时不要重拉 detail，避免清空乐观用户气泡
  if (
    conversationId.value === conversationIdValue &&
    (messages.value.length > 0 || sending.value || loading.value || uploading.value)
  ) {
    isWorkspace.value = true;
    return;
  }
  if (openingConversationId === conversationIdValue && openingConversationPromise) {
    await openingConversationPromise;
    return;
  }

  openingConversationId = conversationIdValue;
  isWorkspace.value = true;
  openingConversationPromise = (async () => {
    try {
      await loadConversationById(conversationIdValue);
    } catch {
      isWorkspace.value = false;
      if (conversationId.value === conversationIdValue) {
        conversationId.value = "";
      }
    } finally {
      if (openingConversationId === conversationIdValue) {
        openingConversationId = "";
        openingConversationPromise = null;
      }
    }
  })();
  await openingConversationPromise;
}

function hasWorkspaceRouteQuery() {
  const { conversationId: cid, draft } = route.query;
  return Boolean((typeof cid === "string" && cid) || draft === "1");
}

/** 当前路由 conversationId 是否属于当前项目的会话列表 */
function routeBelongsToCurrentConversations() {
  const conversationIdQuery =
    typeof route.query.conversationId === "string" ? route.query.conversationId : "";

  if (!conversationIdQuery && route.query.draft !== "1") {
    return true;
  }

  if (route.query.draft === "1") {
    return true;
  }

  if (conversationIdQuery) {
    return projectStore.scopedConversations.some((item) => item.id === conversationIdQuery);
  }

  return true;
}

/** 取最近更新的会话作为默认工作台入口 */
function resolveDefaultWorkspaceTarget() {
  const firstConversation = projectStore.scopedConversations[0];
  if (!firstConversation) return null;
  return { conversationId: firstConversation.id };
}

/**
 * 无路由参数进入首页时的默认行为：
 * - 当前作用域（某项目 / 无项目）无会话 → 落地页
 * - 有会话 → 默认打开最近会话
 */
async function tryEnterDefaultWorkspace() {
  if (hasWorkspaceRouteQuery()) return;
  // 首条消息创建会话后、URL 尚未带上 conversationId 时，禁止抢跳到「最近会话」覆盖气泡
  if (conversationId.value || sending.value || loading.value || uploading.value) return;
  if (
    !projectStore.initialized ||
    projectStore.projectsLoading ||
    projectStore.conversationsLoading
  ) {
    return;
  }

  const defaultTarget = resolveDefaultWorkspaceTarget();
  if (defaultTarget) {
    await router.replace({
      name: "ConversationHome",
      query: buildWorkspaceQuery(defaultTarget.conversationId),
    });
    return;
  }

  resetToLanding();
}

/**
 * 项目（含「无项目」）切换后同步右侧内容：
 * - 路由会话属于其他作用域但存在 → 对齐到该会话所属项目（侧栏点会话时）
 * - draft=1 → 保留草稿，不强制跳会话
 * - 路由会话不存在 → 清空并进入当前作用域默认态
 * - 无路由参数 → 按当前会话列表决定落地页或默认工作台
 */
async function syncWorkspaceWithCurrentProject() {
  if (
    !projectStore.initialized ||
    projectStore.projectsLoading ||
    projectStore.conversationsLoading
  ) {
    return;
  }

  if (hasWorkspaceRouteQuery() && !routeBelongsToCurrentConversations()) {
    const conversationIdQuery = route.query.conversationId;
    if (typeof conversationIdQuery === "string" && conversationIdQuery) {
      const found = projectStore.conversations.find((item) => item.id === conversationIdQuery);
      if (found) {
        const ownerProjectId = found.project_id ?? "";
        if (ownerProjectId !== projectStore.currentProjectId) {
          await projectStore.setCurrentProject(ownerProjectId);
        }
        return;
      }
      // 首条消息刚 create 的会话尚未进列表；本地已持有同一 id 或发送中，勿 reset 清空
      if (
        conversationId.value === conversationIdQuery ||
        sending.value ||
        loading.value ||
        uploading.value
      ) {
        return;
      }
    }

    if (route.query.draft === "1") {
      return;
    }

    resetToLanding();
    await router.replace({ name: "ConversationHome" });
    await tryEnterDefaultWorkspace();
    return;
  }

  if (!hasWorkspaceRouteQuery()) {
    // 进行中的首条发送已占用 conversationId，勿再自动打开其它会话
    if (conversationId.value || sending.value || loading.value || uploading.value) return;
    await tryEnterDefaultWorkspace();
  }
}

function enterDraftFromRoute() {
  enterDraftConversation();
  isWorkspace.value = false;
  historyVisible.value = false;
  filesVisible.value = false;
  landingComposerRef.value?.setContent("");
}

// 路由 query 驱动：恢复会话 / 草稿态 / 清理非法参数
watch(
  () => [route.query.conversationId, route.query.draft] as const,
  async ([newConversationId, draft], oldQuery) => {
    const previousConversationId = oldQuery?.[0];

    if (typeof newConversationId === "string" && newConversationId) {
      if (conversationId.value === newConversationId) return;
      await openConversationFromQuery(newConversationId);
      return;
    }

    if (draft === "1") {
      // 首条消息已创建会话但 URL 仍为 draft=1（勿清掉刚创建的会话）
      if (conversationId.value && typeof previousConversationId !== "string") {
        return;
      }
      // 从历史会话切到新会话，或再次进入草稿：重置到落地页
      enterDraftFromRoute();
      return;
    }

    if (route.query.conversationId || route.query.draft) {
      router.replace({ name: "ConversationHome" });
    }
  },
  { immediate: true }
);

// v2 workspace.open 事件：自动切换到工作台视图
watch(workspaceOpened, (val) => {
  if (!val) return;
  isWorkspace.value = true;
  if (val.conversation_id) {
    router.replace({
      name: "ConversationHome",
      query: buildWorkspaceQuery(val.conversation_id),
    });
  }
});

// 无路由参数时：等项目初始化后自动进入默认工作台
watch(
  () =>
    [
      projectStore.initialized,
      projectStore.projectsLoading,
      projectStore.conversationsLoading,
      projectStore.scopedConversations,
      projectStore.currentProjectId,
      route.query.conversationId,
      route.query.draft,
    ] as const,
  async () => {
    await syncWorkspaceWithCurrentProject();
  },
  { immediate: true }
);

function applyChip(text: string) {
  landingComposerRef.value?.setContent(text);
}

// 落地页展示时拉取推荐问题（不传对话 id）
watch(
  isWorkspace,
  (workspace) => {
    if (!workspace) {
      void loadSuggestedTasks();
    }
  },
  { immediate: true }
);

/**
 * 落地页 / 工作台统一发消息入口。
 * - 无会话（落地页 / draft）→ autoCreateAndSend（会落库暂存附件）
 * - 已在工作台 → sendMessage，带上 pendingAttachments 的 file_ids
 */
async function handleSend(text: string) {
  const trimmed = text.trim();
  if (
    (!trimmed && !pendingAttachments.value.length) ||
    sending.value ||
    loading.value ||
    uploading.value
  ) {
    return;
  }

  // 一点发送就清掉推荐，等本轮 SSE 结束后再拉
  clearRecommendedQuestions();

  try {
    if (!isWorkspace.value || !conversationId.value) {
      isWorkspace.value = true;
      const attachmentNames = pendingAttachments.value.map((item) => item.name);
      const ok = await autoCreateAndSend(trimmed, attachmentNames, async (id) => {
        await router.replace({
          name: "ConversationHome",
          query: buildWorkspaceQuery(id),
        });
      });
      if (!ok && !conversationId.value) {
        isWorkspace.value = false;
      }
      return;
    }

    if (isPendingDataInspection(messages.value)) {
      ElMessage.warning("请先确认数据检查结果");
      return;
    }

    const attachmentNames = pendingAttachments.value.map((item) => item.name);
    const requestConversationId = conversationId.value;
    // 先展示用户气泡，再上传，避免「发送后会话空白」
    appendUserMessage(trimmed, attachmentNames);
    const fileIds = await resolvePendingFileIds(requestConversationId);
    if (fileIds === null) return;

    // 仍在本会话：清空输入区附件（已切走则由切会话逻辑清过）
    if (conversationId.value === requestConversationId) {
      clearPendingAttachments();
    }
    // 即使已切走，也继续对原会话发消息
    await sendMessage(trimmed, fileIds, attachmentNames, {
      skipOptimistic: true,
      conversationId: requestConversationId,
    });
  } catch (error) {
    const message = error instanceof ApiError ? error.message : "操作失败";
    ElMessage.error(message);
  }
}

function handleAgentSend(text: string) {
  handleSend(text);
}

/** 中断当前会话的 Agent / 工作流处理 */
function handleStop() {
  void stopConversation();
}

/** Workbench 内 action 按钮：artifact 预览/下载，或占位提示 */
function handleActionClick(id: string) {
  const artifactAction = resolveArtifactPathFromAction(id);
  if (artifactAction?.type === "preview") {
    previewArtifact(artifactAction.path);
    return;
  }
  if (artifactAction?.type === "download") {
    downloadArtifact(artifactAction.path);
    return;
  }
  ElMessage.info(`操作：${id}`);
}

/** 仅挂到输入区，不上传、不发消息；点发送时再落库 + send-message-v2 */
async function handleUpload(file: File) {
  await stageUpload(file);
}

/**
 * 确认卡通过后同步 URL。
 * v2：workspace.open 会更新 conversationId；project.create 保持当前会话。
 */
async function handleConfirm(confirmationId: string) {
  const ok = await confirmMessage(confirmationId);
  if (!ok) return;

  if (conversationId.value) {
    router.replace({
      name: "ConversationHome",
      query: buildWorkspaceQuery(conversationId.value),
    });
  }
}

async function openHistoryDrawer() {
  historyVisible.value = true;
  historyLoading.value = true;
  try {
    await loadWorkbenchHistory();
  } finally {
    historyLoading.value = false;
  }
}

async function openFilesDrawer() {
  filesVisible.value = true;
  filesLoading.value = true;
  try {
    await loadConversationFiles();
  } finally {
    filesLoading.value = false;
  }
}

async function handleDownloadConversationFile(fileId: string) {
  await downloadConversationFile(fileId);
}

async function handleSelectHistory(resultId: string) {
  historyVisible.value = false;
  await openWorkbenchResult(resultId);
}

async function handleStepClick(payload: { index: number; id: WorkbenchStepId }) {
  await openWorkbenchStep(payload.id);
}

async function handleReject(confirmationId: string) {
  await rejectMessage(confirmationId);
}
</script>

<style scoped lang="scss">
.task-home {
  width: 100%;
  height: 100%;
  overflow: hidden;
}

.task-home__landing {
  position: relative;
  display: flex;
  justify-content: center;
  height: 100%;
  padding: max(86px, 15vh) 40px 40px;
  overflow-y: auto;
  background: var(--content-bg);
}

.task-home__landing-bg {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: url("@/assets/img/agent-bg.png") center top / cover no-repeat;

  &::after {
    position: absolute;
    inset: 0;
    content: "";
    background: linear-gradient(
      180deg,
      rgba(255, 255, 255, 0.4) 0%,
      rgba(247, 248, 250, 0.82) 48%,
      var(--content-bg) 100%
    );
  }
}

.task-home__hero {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 800px;
  margin: 0 auto;
  text-align: center;
}

.task-home__title {
  margin: 0 0 8px;
  font-size: 32px;
  font-weight: 650;
  line-height: 1.25;
  color: var(--text-primary);
  letter-spacing: -0.03em;
}

.task-home__desc {
  max-width: 90%;
  margin: 0 auto 28px;
  font-size: 14px;
  line-height: 1.65;
  color: var(--text-secondary);
}

.task-home__composer-wrap {
  margin-bottom: 28px;
  text-align: left;

  :deep(.tiptap-composer) {
    padding: 14px 16px;
    background: var(--surface-bg);
    border: 1px solid var(--border-default);
    border-radius: var(--radius-xl);
    box-shadow: var(--surface-shadow-md);
  }

  :deep(.tiptap-composer.tiptap-composer--focused) {
    border-color: var(--input-border-focus);
    box-shadow: var(--input-shadow-focus), var(--surface-shadow-sm);
  }

  :deep(.tiptap-composer__content) {
    min-height: 72px;
    font-size: 15px;
  }

  :deep(.tiptap-composer__send) {
    width: 36px;
    height: 36px;
  }
}

.task-home__agent-greeting {
  padding: 0;
  text-align: left;
  background: transparent;
  border: none;
}

.task-home__agent-greeting-hello {
  margin: 0 0 4px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.task-home__agent-greeting-lead {
  margin: 0 0 10px;
  font-size: 13px;
  color: var(--text-tertiary);
}

.task-home__agent-greeting-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 0;
  margin: 0;
  list-style: none;
}

.task-home__agent-greeting-item {
  display: flex;
  gap: 10px;
  align-items: center;
  width: 100%;
  padding: 9px 12px;
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  transition:
    border-color var(--transition-fast),
    background var(--transition-fast);

  &:hover {
    background: var(--surface-bg);
    border-color: var(--border-default);

    .task-home__agent-greeting-index {
      color: var(--color-primary);
      background: var(--color-primary-light);
      border-color: var(--color-primary-border);
    }

    .task-home__agent-greeting-text {
      color: var(--text-primary);
    }

    .task-home__agent-greeting-arrow {
      color: var(--color-primary);
      opacity: 1;
      transform: translateX(2px);
    }
  }
}

.task-home__agent-greeting-index {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  font-size: 11px;
  font-weight: 600;
  color: var(--text-tertiary);
  background: var(--bg-subtle);
  border: 1px solid var(--border-muted);
  border-radius: var(--radius-full);
  transition:
    color var(--transition-fast),
    background var(--transition-fast),
    border-color var(--transition-fast);
}

.task-home__agent-greeting-text {
  flex: 1;
  min-width: 0;
  font-size: 13px;
  line-height: 1.45;
  color: var(--text-secondary);
  transition: color var(--transition-fast);
}

.task-home__agent-greeting-arrow {
  flex-shrink: 0;
  font-size: 13px;
  color: var(--text-quaternary);
  opacity: 0.45;
  transition:
    color var(--transition-fast),
    opacity var(--transition-fast),
    transform var(--transition-fast);
}

.task-home__workspace {
  display: flex;
  width: 100%;
  height: 100%;
  overflow: hidden;
}

.task-home__workbench {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
  background: var(--bg-page);
}

.task-home__workbench-header {
  display: flex;
  flex-shrink: 0;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  height: 48px;
  padding: 0 16px;
  background: var(--surface-bg);
  border-bottom: 1px solid var(--border-default);
}

.task-home__workbench-header-main {
  display: flex;
  flex: 1;
  gap: 10px;
  align-items: center;
  min-width: 0;
}

.task-home__workbench-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
}

.task-home__workbench-action {
  display: inline-flex;
  flex-shrink: 0;
  gap: 4px;
  align-items: center;
  padding: 5px 10px;
  font-size: 12px;
  color: var(--text-secondary);
  cursor: pointer;
  background: transparent;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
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

.task-home__workbench-body {
  flex: 1;
  min-height: 0;
  padding: 16px;
  overflow-y: auto;

  &--idle {
    display: flex;
    padding: 0;
  }
}

.task-home__workbench-empty {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 8px;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: 200px;
  padding: 32px 24px;
  font-size: 14px;
  color: var(--text-tertiary);
  text-align: center;

  span {
    font-size: 12px;
    color: var(--text-quaternary);
  }
}

.task-home__workbench-empty-icon {
  font-size: 28px;
  color: var(--color-primary);
  animation: spin 1s linear infinite;

  &--idle {
    opacity: 0.6;
    animation: none;
  }
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.hero-fade-enter-active,
.hero-fade-leave-active {
  transition:
    opacity 0.3s ease,
    transform 0.3s ease;
}

.hero-fade-enter-from,
.hero-fade-leave-to {
  opacity: 0;
  transform: translateY(12px);
}

.workspace-slide-enter-active {
  transition:
    opacity 0.35s ease 0.1s,
    transform 0.35s ease 0.1s;
}

.workspace-slide-enter-from {
  opacity: 0;
  transform: translateX(16px);
}

@media (max-width: 768px) {
  .task-home__landing {
    padding: max(48px, 12vh) 16px 32px;
  }

  .task-home__title {
    font-size: 26px;
  }

  .task-home__desc {
    margin-bottom: 24px;
    font-size: 14px;
  }

  .task-home__workspace {
    flex-direction: column;
  }
}
</style>
