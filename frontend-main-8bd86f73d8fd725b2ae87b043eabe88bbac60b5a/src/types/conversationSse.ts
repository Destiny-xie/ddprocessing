/** POST /portal/conversation/send-message-v2 SSE v2 事件 payload */

export type AgentPhase = "execution" | "final";

/** 输出事件公共字段（thinking / message / tool.*） */
export interface StreamOutputBase {
  run_id: string;
  sequence: number;
  message_id: string;
  step_id: string;
  phase: AgentPhase;
  source_message_id?: string;
}

// ── Agent 运行阶段（含 run_id + sequence） ──────────────────────────────

export interface SseV2RunStarted {
  run_id: string;
  sequence: number;
  protocol_version: string;
  conversation_id: string;
  message_id: string;
  status: string;
}

export interface SseV2ThinkingDelta extends StreamOutputBase {
  delta: string;
}

export interface SseV2MessageDelta extends StreamOutputBase {
  role: string;
  delta: string;
}

export interface SseV2ToolStarted extends StreamOutputBase {
  tool_call_id: string;
  name: string;
  arguments: Record<string, unknown>;
  status: "running";
}

export interface SseV2ToolCompleted extends StreamOutputBase {
  tool_call_id: string;
  name: string;
  status: "success" | string;
  result: unknown;
  raw_result: string;
}

export interface SseV2ToolFailed extends StreamOutputBase {
  tool_call_id: string;
  name: string;
  status: "failed" | string;
  result: unknown;
  raw_result: string;
}

export interface SseV2WorkflowProgressStep {
  title: string;
  status: "pending" | "in_progress" | "completed";
}

export interface SseV2WorkflowProgress {
  run_id: string;
  sequence: number;
  current_step: number;
  total_steps: number;
  completed_steps: number;
  current_step_title: string;
  status: "pending" | "in_progress" | "completed";
  steps: SseV2WorkflowProgressStep[];
}

export interface SseV2ArtifactUpdated {
  run_id: string;
  sequence: number;
  count: number;
  items: string[];
}

export interface SseV2WorkbenchUpdated {
  run_id: string;
  sequence: number;
  status: string;
  result_id: string;
  result_type: string;
  title: string;
  data: Record<string, unknown>;
}

export interface SseV2Extension {
  run_id: string;
  sequence: number;
  namespace: string;
  type: string;
  payload: Record<string, unknown>;
}

export interface SseV2RunCompleted {
  run_id?: string;
  sequence?: number;
  conversation_id?: string;
  status?: string;
  message?: string;
  prompt_tokens?: number | null;
  completion_tokens?: number | null;
  total_tokens?: number | null;
}

/** route.decided：路由决策（含专业绑定冲突） */
export interface SseV2RouteDecided {
  conversation_id: string;
  route: string;
  source_agent_id: string;
  target_agent_id: string;
  reason: string;
  requires_handoff: boolean;
  handoff_id: string | null;
  file_ids: string[];
  blocked_file_ids: string[];
  notice?: string;
}

export interface SseV2RunFailed {
  run_id?: string;
  sequence?: number;
  message?: string;
  error?: string;
}

// ── Handoff 控制事件（无 run_id / sequence，用 handoff_id 关联） ───────────

export interface SseV2WorkspaceOpen {
  protocol_version: string;
  workspace: string;
  page: string;
  project_id: string | null;
  conversation_id: string;
  handoff_id: string;
  target_agent_id: string;
  reason: string;
}

export interface SseV2HandoffCreated {
  handoff_id: string;
}

export interface SseV2HandoffReady {
  handoff_id: string;
}

export interface SseV2ConfirmationRequired {
  handoff_id?: string;
  confirmation_id?: string;
  confirmationId?: string;
  action?: string;
  title?: string;
  summary?: string;
  status?: string;
  params?: Record<string, unknown>;
  [key: string]: unknown;
}
