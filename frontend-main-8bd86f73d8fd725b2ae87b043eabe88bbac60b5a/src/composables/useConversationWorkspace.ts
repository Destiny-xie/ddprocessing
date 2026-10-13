/**
 * 会话工作台核心状态
 *
 * 串联：会话恢复 → 上传/确认卡 → SSE v2 发消息 → Workbench 刷新。
 * 被 ConversationHomeView 消费。
 */
import { computed, ref } from "vue";
import { ElMessage } from "element-plus";
import { confirmAgentConfirmationApi, rejectAgentConfirmationApi } from "@/api/agent-confirmation";
import {
  createConversationApi,
  fetchAgentStateApi,
  fetchConversationDetailApi,
  fetchConversationStreamApi,
  fetchRecommendedQuestionsApi,
  resumeHandoffApi,
  sendMessageStreamV2Api,
  stopConversationApi,
} from "@/api/conversation";
import { createFileDownloadUrlApi, fetchFileListApi } from "@/api/file";
import { consumeConversationSseV2 } from "@/composables/useConversationSSE";
import {
  fetchWorkbenchLatestByConversationApi,
  fetchWorkbenchLatestByTypeApi,
  fetchWorkbenchListApi,
  fetchWorkbenchResultApi,
} from "@/api/workbench";
import { useFileUpload, type UploadingFile } from "@/composables/useFileUpload";
import { useProjectStore } from "@/stores/project";
import type {
  AgentMessage,
  BoundProfessionalAgent,
  ConversationMessage,
  ConversationTokenUsage,
  RecommendedQuestion,
} from "@/types/conversation";
import {
  appendAgentTextSegment,
  appendAgentThinkingSegment,
  appendAgentToolSegment,
  normalizeAgentMessages,
} from "@/types/conversation";
import {
  buildToolPayload,
  isToolResultPlaceholder,
  isUserFacingClarificationTool,
  parseToolPayload,
} from "@/types/tool";
import type {
  SseV2ConfirmationRequired,
  SseV2MessageDelta,
  SseV2RouteDecided,
  SseV2ThinkingDelta,
  SseV2ToolCompleted,
  SseV2ToolFailed,
  SseV2ToolStarted,
  SseV2WorkflowProgress,
  SseV2WorkspaceOpen,
} from "@/types/conversationSse";
import type { StoredFile } from "@/types/file";
import type { WorkbenchProgress, WorkbenchResultSummary } from "@/types/workbench";
import {
  parseConfirmPayload,
  type DataInspectionConfirmResult,
  type FileDomainConfirmResult,
  type ProjectCreateConfirmResult,
} from "@/types/confirmation";
import type { AgentChatMessage } from "@/types/agent";
import { ApiError } from "@/types/api";
import type { WorkbenchPageData, WorkbenchStepId } from "@/views/platform/workbench/types";
import { resolveStepResultType } from "@/views/platform/workbench/utils/stepResultType";
import { extractWorkbenchProgressFromPage, parseWorkbenchLatest } from "@/utils/workbench";

function mapConversationMessages(messages: ConversationMessage[]) {
  return normalizeAgentMessages(messages.map(toAgentMessage));
}

/** 后端 message 统一为面板结构 */
function toAgentMessage(msg: ConversationMessage | AgentChatMessage): AgentMessage {
  const messageType = msg.messageType ?? msg.message_type;
  const tool = parseToolPayload(msg.payload ?? undefined);
  let content = msg.content;
  const isToolRole = msg.role === "tool";

  if (tool) {
    if (isUserFacingClarificationTool(tool.name) && tool.message) {
      content = tool.message;
    } else if (isToolResultPlaceholder(content, tool.name)) {
      content = "";
    }
  } else if (isToolResultPlaceholder(content)) {
    content = "";
  }

  const createdAt = "created_at" in msg ? msg.created_at : undefined;

  if (tool && isUserFacingClarificationTool(tool.name)) {
    return {
      id: "id" in msg ? msg.id : `local-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
      role: "assistant",
      content,
      messageType,
      payload: msg.payload ?? undefined,
      createdAt,
    };
  }

  const agentMessage: AgentMessage = {
    id: "id" in msg ? msg.id : `local-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    role: isToolRole ? "tool" : (msg.role as "user" | "assistant"),
    content: isToolRole ? "" : content,
    messageType,
    payload: msg.payload ?? undefined,
    createdAt,
  };

  return agentMessage;
}

/** 落地页（尚无会话）上传用的 slot key */
const DRAFT_UPLOAD_KEY = "__draft__";

export function useConversationWorkspace() {
  const projectStore = useProjectStore();
  const { isUploadingFor, getUploadingFileName, getUploadingFiles, uploadConversationFile } =
    useFileUpload();

  const conversationId = ref("");
  const messages = ref<AgentMessage[]>([]);
  const workbenchPage = ref<WorkbenchPageData | null>(null);
  const workbenchProgress = ref<WorkbenchProgress | null>(null);
  const loading = ref(false);
  const workbenchLoading = ref(false);
  const confirmingId = ref("");
  /** 正在发送 / 消费 SSE 的会话 id 集合（支持后台继续跑，UI 只展示当前会话） */
  const sendingConversationIds = ref(new Set<string>());
  const currentRunId = ref("");
  const conversationFiles = ref<StoredFile[]>([]);
  const workbenchHistory = ref<WorkbenchResultSummary[]>([]);
  const tokenUsage = ref<ConversationTokenUsage | null>(null);
  const tokenUsageLoading = ref(false);
  /** v2 handoff_id，来自 handoff.created 事件，用于后续 resume */
  const handoffId = ref("");
  /** v2 workflow.progress 快照 */
  const workflowProgress = ref<SseV2WorkflowProgress | null>(null);
  /** v2 workspace.open，resume 流第一条，ConversationHomeView 监听并切换视图 */
  const workspaceOpened = ref<SseV2WorkspaceOpen | null>(null);
  /**
   * 是否展示左对话 / 右 Workbench 分栏。
   * - 实时流：仅 `workspace.open` 打开
   * - 历史会话：`workbench/latest` 有 page 时打开
   */
  const workbenchSplitOpen = ref(false);
  /**
   * 输入区暂存附件：选文件即上传落库，点发送时再带 file_ids。
   * localFile 仅作为历史兜底，stageUpload 不再产生该字段。
   */
  const pendingAttachments = ref<Array<{ id: string; name: string; localFile?: File }>>([]);
  /** 对话结束后的推荐追问 */
  const recommendedQuestions = ref<RecommendedQuestion[]>([]);
  /** 当前会话已绑定的专业 Agent；未绑定为 null */
  const boundProfessionalAgent = ref<BoundProfessionalAgent | null>(null);
  let recommendedQuestionsRequestId = 0;
  /** 按会话隔离的 SSE AbortController；切会话不中断其他会话的流 */
  const sseControllers = new Map<string, AbortController>();
  /**
   * 历史会话重连并正在消费执行流的会话集合。
   * 仅锁定对应会话的发消息与 resume（与 sendMessage 内主动 resume 区分）。
   */
  const streamLockedConversationIds = new Set<string>();

  /** 当前会话是否处于上传中（其他会话后台上传不影响当前 UI）；落地页检查 draft slot */
  const uploading = computed(() => isUploadingFor(conversationId.value || DRAFT_UPLOAD_KEY));
  const uploadingFileName = computed(() =>
    getUploadingFileName(conversationId.value || DRAFT_UPLOAD_KEY)
  );
  /** 当前会话上传中的文件列表，供输入区附件区渲染 loading 占位 */
  const uploadingFiles = computed<UploadingFile[]>(() =>
    getUploadingFiles(conversationId.value || DRAFT_UPLOAD_KEY)
  );
  /** 当前会话是否处于发送中 */
  const sending = computed(() => sendingConversationIds.value.has(conversationId.value));

  function markSending(targetConversationId: string, active: boolean) {
    const next = new Set(sendingConversationIds.value);
    if (active) next.add(targetConversationId);
    else next.delete(targetConversationId);
    sendingConversationIds.value = next;
  }

  /** 中断指定会话（或不传则全部）的 SSE；切会话时不要调用全部中断 */
  function abortSse(targetConversationId?: string) {
    if (targetConversationId) {
      const controller = sseControllers.get(targetConversationId);
      if (controller) {
        controller.abort();
        sseControllers.delete(targetConversationId);
      }
      return;
    }
    for (const controller of sseControllers.values()) {
      controller.abort();
    }
    sseControllers.clear();
  }

  /** 启动某会话的新 SSE（仅替换该会话的旧流） */
  function beginSse(targetConversationId: string): AbortController {
    abortSse(targetConversationId);
    const controller = new AbortController();
    sseControllers.set(targetConversationId, controller);
    return controller;
  }

  function releaseSse(targetConversationId: string, controller: AbortController) {
    if (sseControllers.get(targetConversationId) === controller) {
      sseControllers.delete(targetConversationId);
    }
  }

  /**
   * 中断当前会话处理：先通知后端停止，再 abort 本地 SSE。
   * 适用于 send-message / resume / 历史流重连。
   */
  async function stopConversation(targetConversationId?: string) {
    const id = targetConversationId ?? conversationId.value;
    if (!id) return false;
    if (!sendingConversationIds.value.has(id) && !sseControllers.has(id)) {
      return false;
    }

    try {
      await stopConversationApi({ conversation_id: id });
    } catch (error) {
      if (!(error instanceof Error && error.name === "AbortError")) {
        const message =
          error instanceof ApiError && error.message.trim() ? error.message : "中断失败";
        ElMessage.error(message);
        return false;
      }
    }

    streamLockedConversationIds.delete(id);
    abortSse(id);
    return true;
  }

  /** 清空工作台视图状态，回到落地页；不中断后台进行中的上传 / SSE */
  function reset() {
    conversationId.value = "";
    messages.value = [];
    workbenchPage.value = null;
    workbenchProgress.value = null;
    loading.value = false;
    workbenchLoading.value = false;
    confirmingId.value = "";
    currentRunId.value = "";
    conversationFiles.value = [];
    workbenchHistory.value = [];
    tokenUsage.value = null;
    tokenUsageLoading.value = false;
    handoffId.value = "";
    workflowProgress.value = null;
    workspaceOpened.value = null;
    workbenchSplitOpen.value = false;
    pendingAttachments.value = [];
    boundProfessionalAgent.value = null;
    clearRecommendedQuestions();
  }

  /** 从详情 / agent-state 同步绑定信息 */
  function applyBoundProfessionalAgent(agent: BoundProfessionalAgent | null | undefined) {
    boundProfessionalAgent.value = agent ?? null;
  }

  /** 会话级附件，供「会话文件」抽屉 */
  async function loadConversationFiles() {
    if (!conversationId.value) {
      conversationFiles.value = [];
      return;
    }
    try {
      conversationFiles.value = await fetchFileListApi(conversationId.value);
    } catch {
      conversationFiles.value = [];
    }
  }

  /** 当前会话下全部 Workbench 结果摘要，供「历史结果」抽屉 */
  async function loadWorkbenchHistory() {
    if (!conversationId.value) {
      workbenchHistory.value = [];
      return;
    }
    try {
      workbenchHistory.value = await fetchWorkbenchListApi(conversationId.value);
    } catch {
      workbenchHistory.value = [];
    }
  }

  /** 进度只前进不回退，避免回看历史步骤时后续步骤变 pending 无法再点 */
  function applyWorkbenchProgress(next: WorkbenchProgress | null) {
    if (!next) return;
    const prev = workbenchProgress.value;
    if (!prev || next.currentStep >= prev.currentStep) {
      workbenchProgress.value = next;
    }
  }

  /** 从历史抽屉选中某条 result，拉完整 JSON 渲染右侧 */
  async function openWorkbenchResult(resultId: string) {
    workbenchLoading.value = true;
    try {
      const page = await fetchWorkbenchResultApi(resultId);
      workbenchPage.value = page;
      applyWorkbenchProgress(extractWorkbenchProgressFromPage(page));
    } finally {
      workbenchLoading.value = false;
    }
  }

  /** 点击步骤条已完成步骤，按 result_type 拉取对应结果页 */
  async function openWorkbenchStep(stepId: WorkbenchStepId) {
    const resultType = resolveStepResultType(stepId);
    if (!resultType || !conversationId.value) return;

    workbenchLoading.value = true;
    try {
      const latest = await fetchWorkbenchLatestByTypeApi({
        conversationId: conversationId.value,
        resultType,
      });
      if (latest.page) {
        applyWorkbenchLatest(latest);
        return;
      }

      await loadWorkbenchHistory();
      const match = workbenchHistory.value.find((item) => item.result_type === resultType);
      if (match) {
        const page = await fetchWorkbenchResultApi(match.id);
        workbenchPage.value = page;
        applyWorkbenchProgress(extractWorkbenchProgressFromPage(page));
        return;
      }

      ElMessage.warning("该步骤暂无处理结果");
    } finally {
      workbenchLoading.value = false;
    }
  }

  /** 写入 latest 接口或 SSE 返回的 Workbench 页面与流水线进度 */
  function applyWorkbenchLatest(result: {
    page: WorkbenchPageData | null;
    progress: WorkbenchProgress | null;
  }) {
    workbenchPage.value = result.page;
    applyWorkbenchProgress(result.progress);
  }

  /**
   * 加载右侧 Workbench：按 conversation_id 取 latest。
   * @param openSplitIfData 历史恢复时：data 有 page 则打开分栏；实时刷新不传，避免绕过 workspace.open
   */
  async function loadWorkbench(
    conversationIdValue: string,
    options: { openSplitIfData?: boolean } = {}
  ) {
    workbenchLoading.value = true;
    try {
      const latest = await fetchWorkbenchLatestByConversationApi(conversationIdValue);
      applyWorkbenchLatest(latest);
      if (options.openSplitIfData) {
        workbenchSplitOpen.value = Boolean(latest.page);
      }
    } catch (error) {
      workbenchPage.value = null;
      workbenchProgress.value = null;
      if (options.openSplitIfData) {
        workbenchSplitOpen.value = false;
      }
      if (error instanceof ApiError && !error.message.includes("not found")) {
        throw error;
      }
    } finally {
      workbenchLoading.value = false;
    }
  }

  /**
   * 从 agent-state 合并待确认卡、进度、handoff。
   * 不自动 resume：先探测 GET /stream，有执行中流时由回放接管，否则再 resume。
   * @returns handoff 是否已 ready（且本会话未切换），供调用方决定是否 resume
   */
  async function restoreAgentState(id: string): Promise<boolean> {
    try {
      const state = await fetchAgentStateApi(id);
      if (conversationId.value !== id) return false;

      if (state.bound_professional_agent !== undefined) {
        applyBoundProfessionalAgent(state.bound_professional_agent);
      }
      if (state.handoff?.id) {
        handoffId.value = state.handoff.id;
      }
      if (state.workflow_progress) {
        workflowProgress.value = state.workflow_progress;
      }
      // agent-state.workbench 可能是 `{ page_data }` 包装；无完整 page 时不覆盖 latest
      if (state.workbench) {
        const latest = parseWorkbenchLatest(state.workbench);
        if (latest.page) {
          applyWorkbenchLatest(latest);
          workbenchSplitOpen.value = true;
        } else if (latest.progress) {
          applyWorkbenchProgress(latest.progress);
        }
      }
      const pendingConfirmations = state.pending_confirmations ?? [];
      for (const pending of pendingConfirmations) {
        const confirmMsg = buildConfirmMessageFromState(pending);
        if (!confirmMsg) continue;
        const exists = messages.value.some(
          (msg) => msg.payload?.confirmationId === confirmMsg.payload?.confirmationId
        );
        if (!exists) messages.value.push(confirmMsg);
      }

      if (state.handoff?.status === "ready" && state.handoff.id) {
        handoffId.value = state.handoff.id;
        return conversationId.value === id;
      }
      return false;
    } catch {
      // agent-state 不影响主流程，忽略错误
      return false;
    }
  }

  /**
   * 探测并消费进行中的会话流（GET /stream）。
   * - 204：无执行中流，返回 false
   * - 200：消费回放 SSE，期间锁定发送与 resume，返回 true
   * @param options.skipFinalWorkbench 流结束后跳过 loadWorkbench（loadConversationById
   *   已在前面预加载过 latest，且流期间 onWorkbenchUpdated 已实时更新，避免重复请求）
   */
  async function reconnectActiveStream(
    id: string,
    options: { skipFinalWorkbench?: boolean } = {}
  ): Promise<boolean> {
    // 若该会话已有本地发起的发送流在跑，不再重复拉 /stream
    if (sseControllers.has(id)) {
      return true;
    }

    const controller = beginSse(id);
    const requestConversationId = id;
    const isStaleStream = () => conversationId.value !== requestConversationId;

    let response: Response | null;
    try {
      response = await fetchConversationStreamApi(id, controller.signal);
    } catch (error) {
      releaseSse(id, controller);
      if (error instanceof Error && error.name === "AbortError") {
        return false;
      }
      // 重连失败不打断已恢复的历史消息
      return false;
    }

    if (!response) {
      releaseSse(id, controller);
      return false;
    }

    if (isStaleStream()) {
      // 已切走：放行请求继续在后台消费（服务端仍写库），本地不再挂接 UI
      releaseSse(id, controller);
      void response.body?.cancel();
      return false;
    }

    streamLockedConversationIds.add(id);
    markSending(id, true);
    clearRecommendedQuestions();

    let streamFailed = false;
    let pendingResume = false;
    let shouldLoadRecommendations = false;

    const { handlers, markAllStreamingDone } = buildAgentRunHandlers(
      isStaleStream,
      () => {
        streamFailed = true;
      },
      () => {},
      { replay: true }
    );

    try {
      await consumeConversationSseV2(response, {
        ...handlers,
        onHandoffReady: (data) => {
          if (isStaleStream()) return;
          handoffId.value = data.handoff_id;
          pendingResume = true;
        },
      });

      // 回放流结束后再 resume；消费期间由 streamLockedConversationIds 禁止
      if (pendingResume && !isStaleStream()) {
        streamLockedConversationIds.delete(id);
        await resumeHandoff(id);
      }

      shouldLoadRecommendations = !streamFailed && !pendingResume;
      return true;
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") {
        return true;
      }
      const message =
        error instanceof ApiError && error.message.trim() ? error.message : "恢复执行流失败";
      ElMessage.error(message);
      return true;
    } finally {
      markAllStreamingDone();
      streamLockedConversationIds.delete(id);
      releaseSse(id, controller);
      markSending(id, false);
      if (conversationId.value === requestConversationId && !pendingResume) {
        if (!options.skipFinalWorkbench) {
          await loadWorkbench(conversationId.value);
        }
        if (shouldLoadRecommendations) {
          await loadRecommendedQuestions();
        }
      }
    }
  }

  /** 按 conversation_id 恢复：历史消息 → Workbench → agent-state → 探测执行中流 */
  async function loadConversationById(id: string) {
    // 切会话不中断原会话的上传 / SSE；仅切换本地视图状态
    confirmingId.value = "";
    loading.value = false;
    conversationId.value = id;
    handoffId.value = "";
    workflowProgress.value = null;
    workspaceOpened.value = null;
    workbenchSplitOpen.value = false;
    pendingAttachments.value = [];
    boundProfessionalAgent.value = null;
    clearRecommendedQuestions();

    const detail = await fetchConversationDetailApi(id);
    if (conversationId.value !== id) return;
    messages.value = mapConversationMessages(detail.messages);
    tokenUsage.value = detail.token_usage ?? null;
    applyBoundProfessionalAgent(detail.conversation.bound_professional_agent);
    conversationFiles.value = [];
    workbenchHistory.value = [];

    const ownerProjectId = detail.conversation.project_id ?? "";
    if (ownerProjectId !== projectStore.currentProjectId) {
      await projectStore.setCurrentProject(ownerProjectId);
    }

    // 历史会话：latest 有 data 才分栏
    await loadWorkbench(id, { openSplitIfData: true });
    if (conversationId.value !== id) return;

    const shouldResumeHandoff = await restoreAgentState(id);
    if (conversationId.value !== id) return;

    const hadActiveStream = await reconnectActiveStream(id, { skipFinalWorkbench: true });
    if (conversationId.value !== id) return;

    // 无执行中流且 handoff 已 ready 时，按原逻辑继续 resume。
    // 必须仍在该会话：切走后 conversationId.value 已变，resumeHandoff 内部
    // 依赖它定位目标会话，否则会用本会话的 handoffId 错误驱动切走后的会话。
    // 切回时 loadConversationById 会重新走一遍恢复流程，再次触发 resume。
    if (!hadActiveStream && shouldResumeHandoff && conversationId.value === id) {
      await resumeHandoff(id, { skipFinalWorkbench: true });
      return;
    }

    // 空闲会话：切会话时已 clearRecommendedQuestions，需重新拉取推荐追问。
    // 有执行中流 / resume 时由各自 finally 在结束后拉取，此处不重复请求。
    if (!hadActiveStream && conversationId.value === id) {
      await loadRecommendedQuestions();
    }
  }

  /** 在当前 conversationId 不变的前提下重拉服务端最新态（全量，用于首次恢复） */
  async function refreshConversation() {
    if (!conversationId.value) return;
    await loadConversationById(conversationId.value);
  }

  /**
   * 发消息 / 确认卡 / 拒绝卡后的轻量同步：只刷消息列表 + Workbench，
   * 不重复请求附件和历史（它们没有变化）。
   */
  async function refreshAfterInteraction() {
    if (!conversationId.value) return;
    const detail = await fetchConversationDetailApi(conversationId.value);
    messages.value = mapConversationMessages(detail.messages);
    tokenUsage.value = detail.token_usage ?? null;
    await loadWorkbench(conversationId.value);
  }

  /** 点击「Token 用量」时拉取最新统计 */
  async function loadTokenUsage() {
    if (!conversationId.value) return;
    tokenUsageLoading.value = true;
    try {
      const detail = await fetchConversationDetailApi(conversationId.value);
      tokenUsage.value = detail.token_usage ?? null;
    } catch (error) {
      const message = error instanceof ApiError ? error.message : "Token 用量加载失败";
      ElMessage.error(message);
    } finally {
      tokenUsageLoading.value = false;
    }
  }

  /** 进入「待创建会话」草稿态：不调接口，等首条消息再创建 */
  function enterDraftConversation() {
    // 切走不中断原会话后台请求
    confirmingId.value = "";
    conversationId.value = "";
    messages.value = [];
    workbenchPage.value = null;
    workbenchProgress.value = null;
    conversationFiles.value = [];
    workbenchHistory.value = [];
    workbenchLoading.value = false;
    loading.value = false;
    currentRunId.value = "";
    handoffId.value = "";
    workflowProgress.value = null;
    workspaceOpened.value = null;
    workbenchSplitOpen.value = false;
    pendingAttachments.value = [];
    boundProfessionalAgent.value = null;
    clearRecommendedQuestions();
  }

  function clearRecommendedQuestions() {
    recommendedQuestionsRequestId += 1;
    recommendedQuestions.value = [];
  }

  /**
   * 对话轮次结束后拉取推荐追问；失败静默，不打断主流程。
   * awaiting_confirmation / awaiting_processing / awaiting_upload 返回空列表属正常，直接隐藏即可。
   */
  async function loadRecommendedQuestions() {
    const id = conversationId.value;
    if (!id) {
      recommendedQuestions.value = [];
      return;
    }

    const requestId = ++recommendedQuestionsRequestId;
    try {
      const data = await fetchRecommendedQuestionsApi(id, 3);
      if (requestId !== recommendedQuestionsRequestId || conversationId.value !== id) return;
      recommendedQuestions.value = data.questions;
    } catch {
      if (requestId !== recommendedQuestionsRequestId || conversationId.value !== id) return;
      recommendedQuestions.value = [];
    }
  }

  function clearPendingAttachments() {
    pendingAttachments.value = [];
  }

  function removePendingAttachment(id: string) {
    pendingAttachments.value = pendingAttachments.value.filter((item) => item.id !== id);
  }

  /**
   * 选择文件：立即三步上传落库（后端不要求 conversation_id），上传中禁止发送。
   * - 工作台已有会话 → 按该会话 slot 上传
   * - 落地页尚无会话 → 按 draft slot 上传，创建会话后这些 file_id 直接用于首条消息
   */
  async function stageUpload(file: File) {
    const ownerConversationId = conversationId.value || DRAFT_UPLOAD_KEY;
    const stored = await uploadFile(file, ownerConversationId);
    if (!stored) return false;
    // 上传期间用户可能已切走：切会话会清空 pendingAttachments，此处仅写回原视图
    const currentKey = conversationId.value || DRAFT_UPLOAD_KEY;
    if (currentKey === ownerConversationId) {
      pendingAttachments.value = [
        ...pendingAttachments.value.filter((item) => item.name !== file.name),
        { id: stored.id, name: stored.original_name },
      ];
    }
    return true;
  }

  /** 将暂存中的本地 File 落库，返回本轮应提交的 file_ids */
  async function resolvePendingFileIds(targetConversationId?: string): Promise<string[] | null> {
    const ownerConversationId = targetConversationId ?? conversationId.value;
    const snapshot = [...pendingAttachments.value];
    const fileIds: string[] = [];
    for (const item of snapshot) {
      if (item.localFile) {
        const stored = await uploadFile(item.localFile, ownerConversationId);
        if (!stored) return null;
        fileIds.push(stored.id);
      } else {
        fileIds.push(item.id);
      }
    }
    return fileIds;
  }

  /**
   * 落地页首次发消息：创建会话 → 落库暂存附件 → send-message-v2（带 file_ids）。
   * 只静默调用 createConversationApi；项目创建由后端通过 SSE confirmation.required 提示。
   * onCreated：会话一创建就回调（用于立刻写入 URL，避免被默认会话逻辑抢走）。
   */
  async function autoCreateAndSend(
    text: string,
    attachmentNames: string[] = [],
    onCreated?: (conversationId: string) => void | Promise<void>
  ) {
    const trimmed = text.trim();
    const stagedName = attachmentNames[0] || pendingAttachments.value[0]?.name;

    let createdConversationId = "";
    loading.value = true;
    try {
      const title = trimmed.slice(0, 50) || stagedName?.slice(0, 50) || "新会话";
      const conversation = await createConversationApi({
        project_id: projectStore.currentProjectId || undefined,
        title,
      });
      createdConversationId = conversation.id;
      conversationId.value = conversation.id;
      messages.value = [];
      workbenchPage.value = null;
      workbenchProgress.value = null;
      workbenchSplitOpen.value = false;
      workspaceOpened.value = null;
      workbenchHistory.value = [];
      boundProfessionalAgent.value = null;
      await onCreated?.(conversation.id);
    } catch (error) {
      const message = error instanceof ApiError ? error.message : "创建会话失败";
      ElMessage.error(message);
      return false;
    } finally {
      loading.value = false;
    }

    // 先展示用户气泡，再上传文件，避免长时间只有 AI 侧 loading
    if (conversationId.value === createdConversationId && (trimmed || attachmentNames.length)) {
      appendUserMessage(trimmed, attachmentNames);
    }

    const fileIds = await resolvePendingFileIds(createdConversationId);
    if (fileIds === null) return false;

    // 仍在本会话：清空输入区附件；已切走则本地附件状态已随切会话清空
    if (conversationId.value === createdConversationId) {
      clearPendingAttachments();
    }

    let ok = true;
    if (trimmed || fileIds.length) {
      // 即使已切走会话，也继续对原会话发消息（后台跑完，回来可 refresh）
      ok = await sendMessage(trimmed, fileIds, attachmentNames, {
        skipOptimistic: true,
        conversationId: createdConversationId,
      });
    }
    await projectStore.fetchConversations();
    return ok;
  }

  /** 乐观插入用户气泡（尚未创建会话 / 不走 SSE 的场景） */
  function appendUserMessage(text: string, attachmentNames: string[] = []) {
    messages.value.push({
      id: `local-user-${Date.now()}`,
      role: "user",
      content: text,
      createdAt: new Date().toISOString(),
      payload: attachmentNames.length ? { attachment_names: attachmentNames } : undefined,
    });
  }

  /**
   * 将 v2 confirmation.required 事件构建为确认卡消息。
   * confirmationId 对应现有 confirmation 接口所需的 ID。
   */
  function buildConfirmMessageFromV2(data: SseV2ConfirmationRequired): AgentMessage | null {
    const confirmationId = data.confirmation_id ?? data.confirmationId;
    const action = data.action;
    if (!confirmationId || !action) return null;

    return {
      id: `confirm-${confirmationId}`,
      role: "assistant",
      content: String(data.title ?? ""),
      messageType: "confirm",
      createdAt: new Date().toISOString(),
      payload: {
        confirmationId: String(confirmationId),
        action,
        status: String(data.status ?? "pending"),
        params: (data.params as Record<string, unknown>) ?? {},
        title: data.title ? String(data.title) : undefined,
        summary: data.summary ? String(data.summary) : undefined,
      },
    };
  }

  /**
   * 从 agent-state.pending_confirmations 恢复确认卡。
   * 兼容 SSE 事件形态（confirmation_id + params）与 AgentConfirmation 形态（id + payload）。
   */
  function buildConfirmMessageFromState(item: Record<string, unknown>): AgentMessage | null {
    const fromV2 = buildConfirmMessageFromV2(item as SseV2ConfirmationRequired);
    if (fromV2) return fromV2;

    const confirmationId = item.id;
    const action = item.action;
    if (!confirmationId || !action) return null;

    const params =
      item.params && typeof item.params === "object"
        ? (item.params as Record<string, unknown>)
        : item.payload && typeof item.payload === "object"
          ? (item.payload as Record<string, unknown>)
          : {};

    return {
      id: `confirm-${String(confirmationId)}`,
      role: "assistant",
      content: String(item.title ?? ""),
      messageType: "confirm",
      createdAt: item.created_at ? String(item.created_at) : new Date().toISOString(),
      payload: {
        confirmationId: String(confirmationId),
        action,
        status: String(item.status ?? "pending"),
        params,
        title: item.title ? String(item.title) : undefined,
        summary: item.summary ? String(item.summary) : undefined,
      },
    };
  }

  /**
   * 构建 v2 SSE 流的消息处理回调。
   * sendMessage / resumeHandoff / 历史流重连共用同一套 handler 逻辑。
   * @param options.replay 完整回放时：首次触达已有 message_id 会清空内容再接增量，避免与历史重复拼接
   */
  function buildAgentRunHandlers(
    isStaleStream: () => boolean,
    onStreamFailed: () => void,
    onStreamEnded: () => void,
    options: { replay?: boolean } = {}
  ) {
    /** sseMessageId → 本地 AgentMessage.id */
    const messageMap = new Map<string, string>();
    /** toolCallId → 本地 AgentMessage.id */
    const toolOwnerMap = new Map<string, string>();
    const replay = options.replay === true;

    /** 按 SSE message_id 取或创建对应的 AgentMessage 代理对象 */
    const getOrCreateAgentMessage = (sseMessageId: string): AgentMessage => {
      const localId = messageMap.get(sseMessageId);
      if (localId) {
        const existing = messages.value.find((item) => item.id === localId);
        if (existing) return existing;
      }

      // 回放：优先复用历史消息 id（与 SSE message_id 一致时）
      const historical =
        messages.value.find((item) => item.id === sseMessageId) ??
        messages.value.find((item) => item.id === `stream-${sseMessageId}`);
      if (historical) {
        if (replay && !messageMap.has(sseMessageId)) {
          historical.content = "";
          historical.segments = [];
          historical.streaming = true;
        }
        messageMap.set(sseMessageId, historical.id);
        return historical;
      }

      const newLocalId = `stream-${sseMessageId}`;
      messageMap.set(sseMessageId, newLocalId);
      messages.value.push({
        id: newLocalId,
        role: "assistant",
        content: "",
        streaming: true,
        createdAt: new Date().toISOString(),
        segments: [],
      });
      const created = messages.value.find((item) => item.id === newLocalId);
      if (!created) throw new Error("Failed to create assistant message");
      return created;
    };

    const findMessageByToolCallId = (toolCallId: string): AgentMessage | undefined => {
      const localId = toolOwnerMap.get(toolCallId);
      if (localId) return messages.value.find((item) => item.id === localId);
      return undefined;
    };

    const markAllStreamingDone = () => {
      for (const localId of messageMap.values()) {
        const msg = messages.value.find((item) => item.id === localId);
        if (!msg) continue;
        msg.streaming = false;
        // 流已结束时收口仍为 running/pending 的工具，避免 cot 图标继续转
        if (!msg.segments?.length) continue;
        let changed = false;
        const nextSegments = msg.segments.map((segment) => {
          if (segment.kind !== "tool") return segment;
          const status = segment.tool.status.toLowerCase();
          if (status !== "running" && status !== "pending") return segment;
          changed = true;
          return {
            kind: "tool" as const,
            stepId: segment.stepId,
            phase: segment.phase,
            tool: { ...segment.tool, status: "completed" },
          };
        });
        if (changed) msg.segments = nextSegments;
      }
    };

    return {
      handlers: {
        onRunStarted: (data: { run_id: string }) => {
          if (isStaleStream()) return;
          currentRunId.value = data.run_id;
        },
        onThinkingDelta: (data: SseV2ThinkingDelta) => {
          if (isStaleStream()) return;
          appendAgentThinkingSegment(getOrCreateAgentMessage(data.message_id), data.delta, {
            stepId: data.step_id,
            phase: data.phase,
          });
        },
        onMessageDelta: (data: SseV2MessageDelta) => {
          if (isStaleStream()) return;
          if (data.phase !== "final") return;
          appendAgentTextSegment(getOrCreateAgentMessage(data.message_id), data.delta);
        },
        onToolStarted: (data: SseV2ToolStarted) => {
          if (isStaleStream()) return;
          const msg = getOrCreateAgentMessage(data.message_id);
          toolOwnerMap.set(data.tool_call_id, msg.id);
          appendAgentToolSegment(
            msg,
            buildToolPayload({
              name: data.name,
              status: "running",
              tool_call_id: data.tool_call_id,
              arguments: data.arguments,
            }),
            { stepId: data.step_id, phase: data.phase }
          );
        },
        onToolCompleted: (data: SseV2ToolCompleted) => {
          if (isStaleStream()) return;
          let msg = findMessageByToolCallId(data.tool_call_id);
          if (!msg) {
            msg = getOrCreateAgentMessage(data.message_id);
            toolOwnerMap.set(data.tool_call_id, msg.id);
          }
          const resultText =
            typeof data.result === "string"
              ? data.result
              : data.result != null
                ? JSON.stringify(data.result)
                : "";
          appendAgentToolSegment(
            msg,
            buildToolPayload({
              name: data.name,
              status: data.status,
              tool_call_id: data.tool_call_id,
              message: resultText,
            }),
            { stepId: data.step_id, phase: data.phase }
          );
        },
        onToolFailed: (data: SseV2ToolFailed) => {
          if (isStaleStream()) return;
          let msg = findMessageByToolCallId(data.tool_call_id);
          if (!msg) {
            msg = getOrCreateAgentMessage(data.message_id);
            toolOwnerMap.set(data.tool_call_id, msg.id);
          }
          const resultText =
            typeof data.result === "string"
              ? data.result
              : data.result != null
                ? JSON.stringify(data.result)
                : "";
          appendAgentToolSegment(
            msg,
            buildToolPayload({
              name: data.name,
              status: "failed",
              tool_call_id: data.tool_call_id,
              message: resultText,
            }),
            { stepId: data.step_id, phase: data.phase }
          );
        },
        onWorkflowProgress: (data: SseV2WorkflowProgress) => {
          if (isStaleStream()) return;
          workflowProgress.value = data;
        },
        onWorkbenchUpdated: (data: { data: Record<string, unknown> }) => {
          if (isStaleStream()) return;
          applyWorkbenchLatest(parseWorkbenchLatest(data.data));
        },
        onWorkspaceOpen: (data: SseV2WorkspaceOpen) => {
          if (isStaleStream()) return;
          workspaceOpened.value = data;
          // 实时流：仅 workspace.open 打开左右分栏
          workbenchSplitOpen.value = true;
          if (data.conversation_id) conversationId.value = data.conversation_id;
          if (data.project_id) {
            void projectStore.setCurrentProject(data.project_id);
          }
        },
        onHandoffCreated: (data: { handoff_id: string }) => {
          if (isStaleStream()) return;
          handoffId.value = data.handoff_id;
        },
        onConfirmationRequired: (data: SseV2ConfirmationRequired) => {
          if (isStaleStream()) return;
          const confirmMsg = buildConfirmMessageFromV2(data);
          if (!confirmMsg) return;
          const exists = messages.value.some(
            (item) => item.payload?.confirmationId === confirmMsg.payload?.confirmationId
          );
          if (!exists) messages.value.push(confirmMsg);
        },
        onHandoffReady: () => {
          // handoff.ready 由 sendMessage 在流结束后再 resume，此处不处理
        },
        onRouteDecided: (data: SseV2RouteDecided) => {
          if (isStaleStream()) return;
          if (data.reason !== "professional_binding_conflict") return;
          // 冲突不会创建 handoff，展示后端 notice 并引导新建会话
          ElMessage.warning(
            data.notice?.trim() ||
              "本会话已绑定其他专业智能体，无法切换到其他专业。如需切换请新建会话。"
          );
        },
        onRunCompleted: (data: {
          prompt_tokens?: number | null;
          completion_tokens?: number | null;
          total_tokens?: number | null;
        }) => {
          if (isStaleStream()) return;
          if (data.prompt_tokens != null || data.total_tokens != null) {
            tokenUsage.value = {
              prompt_tokens: data.prompt_tokens ?? 0,
              completion_tokens: data.completion_tokens ?? 0,
              total_tokens: data.total_tokens ?? 0,
              run_count: (tokenUsage.value?.run_count ?? 0) + 1,
            };
          }
          markAllStreamingDone();
        },
        onRunFailed: () => {
          if (isStaleStream()) return;
          onStreamFailed();
          markAllStreamingDone();
        },
        onError: (message: string) => {
          onStreamFailed();
          if (isStaleStream()) return;
          ElMessage.error(message?.trim() || "发送失败，检查网络后重试");
        },
        onEnd: () => {
          if (isStaleStream()) return;
          markAllStreamingDone();
          onStreamEnded();
        },
      },
      markAllStreamingDone,
    };
  }

  /** SSE v2：按 message_id 聚合消息，支持多轮 tool call + 最终正文 */
  async function sendMessage(
    text: string,
    fileIds: string[] = [],
    attachmentNames: string[] = [],
    options: { skipOptimistic?: boolean; conversationId?: string } = {}
  ) {
    const requestConversationId = options.conversationId ?? conversationId.value;
    if (!requestConversationId) {
      ElMessage.warning("会话尚未连接");
      return false;
    }
    if (streamLockedConversationIds.has(requestConversationId)) {
      ElMessage.warning("当前任务仍在执行");
      return false;
    }

    const controller = beginSse(requestConversationId);
    markSending(requestConversationId, true);
    const viewingRequest = () => conversationId.value === requestConversationId;
    if (viewingRequest()) {
      workflowProgress.value = null;
      clearRecommendedQuestions();
      if (!options.skipOptimistic) {
        appendUserMessage(text, attachmentNames);
      }
    }

    const isStaleStream = () => conversationId.value !== requestConversationId;
    let streamFailed = false;
    /** handoff.ready 后等当前流正常结束后再 resume，避免 abort 打断 send-message-v2 */
    let pendingResume = false;
    /** 仅本轮正常结束时拉推荐；abort / 失败不拉 */
    let shouldLoadRecommendations = false;

    const { handlers, markAllStreamingDone } = buildAgentRunHandlers(
      isStaleStream,
      () => {
        streamFailed = true;
      },
      () => {}
    );

    try {
      const response = await sendMessageStreamV2Api(
        {
          conversation_id: requestConversationId,
          content: text,
          file_ids: fileIds.length ? fileIds : undefined,
        },
        controller.signal
      );

      await consumeConversationSseV2(response, {
        ...handlers,
        onHandoffReady: (data) => {
          if (isStaleStream()) return;
          handoffId.value = data.handoff_id;
          pendingResume = true;
        },
      });

      // resumeHandoff 的 finally 会拉 workbench/latest，此处标记避免外层再拉一次
      if (pendingResume && !isStaleStream()) {
        await resumeHandoff(requestConversationId);
      }

      shouldLoadRecommendations = !streamFailed && !pendingResume;
      return !streamFailed;
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") {
        return false;
      }
      // HTTP/JSON 失败（非 SSE）必须提示，不因会话切换而吞掉
      const message =
        error instanceof ApiError && error.message.trim()
          ? error.message
          : "发送失败，检查网络后重试";
      ElMessage.error(message);
      return false;
    } finally {
      // 收口本流在 messageMap 内仍存在的消息（已切走时 messages 已换，自然 no-op）
      markAllStreamingDone();
      releaseSse(requestConversationId, controller);
      markSending(requestConversationId, false);
      // 仍在看该会话时刷新 Workbench / 推荐；后台完成则只刷新会话列表
      if (conversationId.value === requestConversationId) {
        if (!pendingResume) {
          await loadWorkbench(conversationId.value);
          if (shouldLoadRecommendations) {
            await loadRecommendedQuestions();
          }
        }
      } else if (!streamFailed) {
        void projectStore.fetchConversations();
      }
    }
  }

  /**
   * 用户确认后恢复 handoff SSE 流。
   * resume 流第一条为 workspace.open，后续为 Agent run 事件。
   * 首包前可能长时间无内容，需置 sending 以展示打字气泡。
   * 历史会话执行流回放期间禁止调用。
   * @param targetConversationId 显式指定目标会话；省略时取当前 conversationId.value。
   *   回放 / 发送流程调用时传入，避免 await 期间用户切会话导致共享 conversationId.value
   *   被改写，从而用旧 handoffId 错误驱动切走后的会话。
   * @param options.skipFinalWorkbench 流结束后跳过 loadWorkbench（loadConversationById
   *   已预加载且流期间实时更新，避免重复请求）；sendMessage 等场景仍需 finally 刷新
   */
  async function resumeHandoff(
    targetConversationId?: string,
    options: { skipFinalWorkbench?: boolean } = {}
  ) {
    const requestConversationId = targetConversationId ?? conversationId.value;
    if (!requestConversationId) return false;
    if (streamLockedConversationIds.has(requestConversationId)) return false;

    const currentHandoffId = handoffId.value;
    if (!currentHandoffId) return false;

    const controller = beginSse(requestConversationId);
    const isStaleStream = () => conversationId.value !== requestConversationId;
    markSending(requestConversationId, true);
    if (!isStaleStream()) {
      clearRecommendedQuestions();
    }

    const { handlers, markAllStreamingDone } = buildAgentRunHandlers(
      isStaleStream,
      () => {},
      () => {}
    );

    let resumeOk = false;
    try {
      const response = await resumeHandoffApi(currentHandoffId, controller.signal);
      await consumeConversationSseV2(response, handlers);
      resumeOk = true;
      return true;
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") {
        return false;
      }
      const message =
        error instanceof ApiError && error.message.trim() ? error.message : "工作台启动失败";
      ElMessage.error(message);
      return false;
    } finally {
      // 无论是否 stale，都收口本流消息，避免 streaming/running 工具图标一直转
      markAllStreamingDone();
      releaseSse(requestConversationId, controller);
      markSending(requestConversationId, false);
      if (conversationId.value === requestConversationId) {
        if (!options.skipFinalWorkbench) {
          await loadWorkbench(conversationId.value);
        }
        if (resumeOk) {
          // handoff 完成后刷新会话消息/绑定态、侧栏与推荐追问
          try {
            const detail = await fetchConversationDetailApi(requestConversationId);
            if (conversationId.value === requestConversationId) {
              messages.value = mapConversationMessages(detail.messages);
              tokenUsage.value = detail.token_usage ?? null;
              applyBoundProfessionalAgent(detail.conversation.bound_professional_agent);
            }
          } catch {
            // 会话详情刷新失败时仍尝试从 agent-state 同步绑定信息
            try {
              const state = await fetchAgentStateApi(requestConversationId);
              if (conversationId.value === requestConversationId) {
                applyBoundProfessionalAgent(state.bound_professional_agent);
              }
            } catch {
              // 绑定信息刷新失败不影响主流程
            }
          }
          void projectStore.fetchConversations();
          await loadRecommendedQuestions();
        }
      } else if (resumeOk) {
        void projectStore.fetchConversations();
      }
    }
  }

  /**
   * 三步上传落库，返回 StoredFile。
   * 无会话（落地页）时用 draft slot 上传，后端不要求 conversation_id。
   * 路由 / 确认卡由调用方再调 sendMessage(..., [file.id]) 触发。
   */
  async function uploadFile(file: File, targetConversationId?: string): Promise<StoredFile | null> {
    const slotKey = (targetConversationId ?? conversationId.value) || DRAFT_UPLOAD_KEY;
    // 真实会话 id 才传给后端；draft 占位 key 不作为 conversation_id
    const backendConversationId = slotKey === DRAFT_UPLOAD_KEY ? undefined : slotKey;

    try {
      return await uploadConversationFile({
        file,
        conversationId: slotKey,
        backendConversationId,
        projectId: projectStore.currentProjectId || null,
      });
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") {
        return null;
      }
      const message = error instanceof ApiError ? error.message : "文件上传失败";
      ElMessage.error(message);
      return null;
    }
  }

  /** 获取预签名 URL 并在新窗口打开 */
  async function downloadConversationFile(fileId: string) {
    try {
      const { download_url } = await createFileDownloadUrlApi(fileId);
      window.open(download_url, "_blank", "noopener");
    } catch (error) {
      const message = error instanceof ApiError ? error.message : "下载失败";
      ElMessage.error(message);
    }
  }

  /** 确认后按 action 分支处理 */
  async function confirmMessage(confirmationId: string) {
    const pendingMsg = messages.value.find(
      (item) => parseConfirmPayload(item.payload)?.confirmationId === confirmationId
    );
    const confirmAction = parseConfirmPayload(pendingMsg?.payload)?.action;

    confirmingId.value = confirmationId;
    try {
      const decision = await confirmAgentConfirmationApi(confirmationId, { comment: "确认" });
      ElMessage.success("操作已确认");

      if (confirmAction === "project.create") {
        const result = decision.result as ProjectCreateConfirmResult | null;
        const binding = result?.conversation_binding;
        if (binding?.status === "bound" && binding.project_id) {
          await projectStore.fetchProjects();
          await projectStore.setCurrentProject(binding.project_id);
        } else {
          await projectStore.fetchProjects();
        }
        await projectStore.fetchConversations();
        if (conversationId.value) {
          await refreshAfterInteraction();
        }
        return true;
      }

      if (confirmAction === "file.domain.confirm") {
        const result = decision.result as FileDomainConfirmResult | null;
        if (result?.handoff_id) {
          handoffId.value = result.handoff_id;
        }
        if (result?.handoff_status === "ready" && handoffId.value) {
          await resumeHandoff();
          return true;
        }
        if (conversationId.value) {
          await refreshAfterInteraction();
        }
        return true;
      }

      if (confirmAction === "data_inspection.confirm") {
        const result = decision.result as DataInspectionConfirmResult | null;
        if (result?.handoff_id) {
          handoffId.value = result.handoff_id;
        }
        // resume_ready + handoff_status=ready：隐藏推荐、消费 resume SSE、结束后刷新工作台/会话/推荐
        if (result?.resume_ready === true && result.handoff_status === "ready" && handoffId.value) {
          await resumeHandoff();
          return true;
        }
        if (conversationId.value) {
          await refreshAfterInteraction();
        }
        return true;
      }

      if (confirmAction === "algorithm.confirm") {
        if (conversationId.value) {
          await refreshAfterInteraction();
        }
        return true;
      }

      if (conversationId.value) {
        await refreshAfterInteraction();
      }
      return true;
    } catch (error) {
      const message = error instanceof ApiError ? error.message : "确认失败";
      ElMessage.error(message);
      return false;
    } finally {
      confirmingId.value = "";
    }
  }

  /** 拒绝确认卡并同步消息列表状态 */
  async function rejectMessage(confirmationId: string) {
    confirmingId.value = confirmationId;
    try {
      await rejectAgentConfirmationApi(confirmationId, { comment: "拒绝" });
      ElMessage.info("操作已拒绝");
      await refreshAfterInteraction();
      return true;
    } catch (error) {
      const message = error instanceof ApiError ? error.message : "操作失败";
      ElMessage.error(message);
      return false;
    } finally {
      confirmingId.value = "";
    }
  }

  return {
    // —— 响应式状态 ——
    conversationId,
    messages,
    workbenchPage,
    workbenchProgress,
    loading,
    workbenchLoading,
    uploading,
    uploadingFileName,
    uploadingFiles,
    confirmingId,
    sending,
    currentRunId,
    conversationFiles,
    workbenchHistory,
    tokenUsage,
    tokenUsageLoading,
    // —— v2 新增状态 ——
    handoffId,
    workflowProgress,
    workspaceOpened,
    workbenchSplitOpen,
    pendingAttachments,
    recommendedQuestions,
    boundProfessionalAgent,
    // —— 入口 / 生命周期 ——
    reset,
    enterDraftConversation,
    autoCreateAndSend,
    appendUserMessage,
    clearRecommendedQuestions,
    // —— 对话 / 上传 ——
    sendMessage,
    stopConversation,
    resumeHandoff,
    loadConversationById,
    refreshConversation,
    refreshAfterInteraction,
    stageUpload,
    removePendingAttachment,
    clearPendingAttachments,
    resolvePendingFileIds,
    uploadFile,
    loadConversationFiles,
    loadWorkbenchHistory,
    openWorkbenchResult,
    openWorkbenchStep,
    loadTokenUsage,
    // —— 文件 / 确认卡 ——
    downloadConversationFile,
    confirmMessage,
    rejectMessage,
  };
}
