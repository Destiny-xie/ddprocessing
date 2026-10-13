/**
 * 会话 SSE v2 流解析
 *
 * 消费以下接口返回的 text/event-stream，将各 event 按 v2 协议分发给 handlers：
 * - POST /portal/conversation/send-message-v2
 * - POST /portal/conversation/handoff/{id}/resume
 * - GET  /portal/conversation/stream（历史会话重连，后端完整回放当前执行流）
 *
 * 流以 `data: [DONE]` 或 body 读完结束，onEnd 保证只触发一次。
 */
import type {
  SseV2ArtifactUpdated,
  SseV2ConfirmationRequired,
  SseV2Extension,
  SseV2HandoffCreated,
  SseV2HandoffReady,
  SseV2MessageDelta,
  SseV2RouteDecided,
  SseV2RunCompleted,
  SseV2RunFailed,
  SseV2RunStarted,
  SseV2WorkflowProgress,
  SseV2ThinkingDelta,
  SseV2ToolCompleted,
  SseV2ToolFailed,
  SseV2ToolStarted,
  SseV2WorkbenchUpdated,
  SseV2WorkspaceOpen,
} from "@/types/conversationSse";
import { parseSseJson, readSseEvents } from "@/utils/sse";

/** consumeConversationSseV2 的回调集合，均为可选 */
export interface ConversationSseV2Handlers {
  /** run.started：本轮开始，初始化 run 容器 */
  onRunStarted?: (data: SseV2RunStarted) => void;
  /** thinking.delta：按 message_id + phase + step_id 分区聚合 */
  onThinkingDelta?: (data: SseV2ThinkingDelta) => void;
  /** message.delta：最终正文增量（phase=final） */
  onMessageDelta?: (data: SseV2MessageDelta) => void;
  /** tool.started：AI 发起工具调用 */
  onToolStarted?: (data: SseV2ToolStarted) => void;
  /** tool.completed：工具成功完成 */
  onToolCompleted?: (data: SseV2ToolCompleted) => void;
  /** tool.failed：工具执行失败 */
  onToolFailed?: (data: SseV2ToolFailed) => void;
  /** workflow.progress：多步骤执行进度快照 */
  onWorkflowProgress?: (data: SseV2WorkflowProgress) => void;
  /** artifact.updated：DeerFlow 产物路径更新 */
  onArtifactUpdated?: (data: SseV2ArtifactUpdated) => void;
  /** workbench.updated：平台已创建或更新右侧结果页 */
  onWorkbenchUpdated?: (data: SseV2WorkbenchUpdated) => void;
  /** extension：未纳入标准协议的 DeerFlow custom 事件，只记录不渲染 */
  onExtension?: (data: SseV2Extension) => void;
  /** run.completed：本轮成功结束，含 token 用量 */
  onRunCompleted?: (data: SseV2RunCompleted) => void;
  /** run.failed：本轮失败 */
  onRunFailed?: (data: SseV2RunFailed) => void;
  /** handoff.created：后端创建 handoff，保存 handoff_id */
  onHandoffCreated?: (data: SseV2HandoffCreated) => void;
  /** confirmation.required：需要用户确认，展示确认卡片 */
  onConfirmationRequired?: (data: SseV2ConfirmationRequired) => void;
  /** handoff.ready：无需确认或确认完成后可调用 resume */
  onHandoffReady?: (data: SseV2HandoffReady) => void;
  /** workspace.open：resume 流第一条，切换到专业 Agent 工作台 */
  onWorkspaceOpen?: (data: SseV2WorkspaceOpen) => void;
  /** route.decided：路由决策（含专业绑定冲突） */
  onRouteDecided?: (data: SseV2RouteDecided) => void;
  /** 流异常或 run.failed 时的错误文本 */
  onError?: (message: string) => void;
  /** 流正常结束（run.completed 或 body 读完） */
  onEnd?: () => void;
}

/**
 * 逐条读取 v2 SSE 并按 event 类型分发。
 * 流结束时保证 onEnd 只触发一次。
 */
export async function consumeConversationSseV2(
  response: Response,
  handlers: ConversationSseV2Handlers
) {
  let ended = false;
  const finish = () => {
    if (ended) return;
    ended = true;
    handlers.onEnd?.();
  };

  for await (const { event, data } of readSseEvents(response.body)) {
    switch (event) {
      case "run.started": {
        const parsed = parseSseJson<SseV2RunStarted>(data);
        if (parsed) handlers.onRunStarted?.(parsed);
        break;
      }

      case "thinking.delta": {
        const parsed = parseSseJson<SseV2ThinkingDelta>(data);
        if (parsed?.delta) handlers.onThinkingDelta?.(parsed);
        break;
      }

      case "message.delta": {
        const parsed = parseSseJson<SseV2MessageDelta>(data);
        if (parsed?.delta) handlers.onMessageDelta?.(parsed);
        break;
      }

      case "tool.started": {
        const parsed = parseSseJson<SseV2ToolStarted>(data);
        if (parsed) handlers.onToolStarted?.(parsed);
        break;
      }

      case "tool.completed": {
        const parsed = parseSseJson<SseV2ToolCompleted>(data);
        if (parsed) handlers.onToolCompleted?.(parsed);
        break;
      }

      case "tool.failed": {
        const parsed = parseSseJson<SseV2ToolFailed>(data);
        if (parsed) handlers.onToolFailed?.(parsed);
        break;
      }

      case "workflow.progress": {
        const parsed = parseSseJson<SseV2WorkflowProgress>(data);
        if (parsed) handlers.onWorkflowProgress?.(parsed);
        break;
      }

      case "artifact.updated": {
        const parsed = parseSseJson<SseV2ArtifactUpdated>(data);
        if (parsed) handlers.onArtifactUpdated?.(parsed);
        break;
      }

      case "workbench.updated": {
        const parsed = parseSseJson<SseV2WorkbenchUpdated>(data);
        if (parsed) handlers.onWorkbenchUpdated?.(parsed);
        break;
      }

      case "extension": {
        const parsed = parseSseJson<SseV2Extension>(data);
        if (parsed) handlers.onExtension?.(parsed);
        break;
      }

      case "run.completed": {
        const parsed = parseSseJson<SseV2RunCompleted>(data);
        if (parsed) handlers.onRunCompleted?.(parsed);
        finish();
        break;
      }

      case "run.failed": {
        const parsed = parseSseJson<SseV2RunFailed>(data);
        if (parsed) handlers.onRunFailed?.(parsed);
        handlers.onError?.(parsed?.message ?? parsed?.error ?? "运行失败");
        break;
      }

      case "handoff.created": {
        const parsed = parseSseJson<SseV2HandoffCreated>(data);
        if (parsed) handlers.onHandoffCreated?.(parsed);
        break;
      }

      case "confirmation.required": {
        const parsed = parseSseJson<SseV2ConfirmationRequired>(data);
        if (parsed) handlers.onConfirmationRequired?.(parsed);
        break;
      }

      case "handoff.ready": {
        const parsed = parseSseJson<SseV2HandoffReady>(data);
        if (parsed) handlers.onHandoffReady?.(parsed);
        break;
      }

      case "workspace.open": {
        const parsed = parseSseJson<SseV2WorkspaceOpen>(data);
        if (parsed) handlers.onWorkspaceOpen?.(parsed);
        break;
      }

      case "route.decided": {
        const parsed = parseSseJson<SseV2RouteDecided>(data);
        if (parsed) handlers.onRouteDecided?.(parsed);
        break;
      }

      case "file.classified":
      case "agent.handoff.started":
      case "agent.handoff.completed":
      case "agent.handoff.failed":
        break;

      default:
        break;
    }
  }

  finish();
}
