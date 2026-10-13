/**
 * Agent 确认卡类型与工具函数
 *
 * messageType=confirm 时 payload 结构；data_inspection 未确认时禁止继续 SSE。
 */
export type ConfirmAction =
  | "project.create"
  | "file.domain.confirm"
  | "data_inspection.confirm"
  | "algorithm.confirm";

export interface ConfirmPayload {
  confirmationId: string;
  action: ConfirmAction;
  status: string;
  params: Record<string, unknown>;
  title?: string;
  summary?: string;
}

export interface ConfirmRiskMetric {
  label: string;
  value: string;
  hint?: string;
  theme?: string;
  icon?: string;
}

export function parsePythonLikeRiskItem(raw: string): ConfirmRiskMetric | null {
  try {
    const json = raw
      .replace(/'/g, '"')
      .replace(/\bTrue\b/g, "true")
      .replace(/\bFalse\b/g, "false")
      .replace(/\bNone\b/g, "null");
    const obj = JSON.parse(json) as Record<string, unknown>;
    if (!obj.label) return null;
    return {
      label: String(obj.label),
      value: String(obj.value ?? ""),
      hint: obj.hint ? String(obj.hint) : undefined,
      theme: obj.theme ? String(obj.theme) : undefined,
      icon: obj.icon ? String(obj.icon) : undefined,
    };
  } catch {
    return null;
  }
}

export function parseRiskItems(items: unknown) {
  if (!Array.isArray(items)) return { metrics: [] as ConfirmRiskMetric[], notes: [] as string[] };

  const metrics: ConfirmRiskMetric[] = [];
  const notes: string[] = [];

  for (const item of items) {
    if (typeof item === "string") {
      const trimmed = item.trim();
      if (trimmed.startsWith("{")) {
        const parsed = parsePythonLikeRiskItem(trimmed);
        if (parsed) metrics.push(parsed);
        else notes.push(item);
      } else {
        notes.push(item);
      }
      continue;
    }

    if (item && typeof item === "object" && "label" in item) {
      const record = item as Record<string, unknown>;
      metrics.push({
        label: String(record.label),
        value: String(record.value ?? ""),
        hint: record.hint ? String(record.hint) : undefined,
        theme: record.theme ? String(record.theme) : undefined,
        icon: record.icon ? String(record.icon) : undefined,
      });
    }
  }

  return { metrics, notes };
}

export function parseConfirmPayload(payload?: Record<string, unknown>): ConfirmPayload | null {
  const confirmationId = payload?.confirmationId ?? payload?.confirmation_id;
  const action = payload?.action;
  if (!confirmationId || !action) return null;

  return {
    confirmationId: String(confirmationId),
    action: action as ConfirmAction,
    status: String(payload.status ?? "pending"),
    params: (payload.params as Record<string, unknown>) ?? {},
    title: payload.title ? String(payload.title) : undefined,
    summary: payload.summary ? String(payload.summary) : undefined,
  };
}

/** GET /portal/agent-confirmation/{id} */
export interface AgentConfirmation {
  id: string;
  conversation_id: string | null;
  message_id: string | null;
  project_id: string | null;
  action: ConfirmAction;
  status: string;
  title: string;
  summary: string | null;
  payload: Record<string, unknown>;
  result_payload: Record<string, unknown> | null;
  error_code: string | null;
  error_message: string | null;
  responded_at: string | null;
  executed_at: string | null;
  expires_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConversationBindingResult {
  status: "bound" | "already_bound" | string;
  bound: boolean;
  conversation_id: string;
  project_id: string;
  requested_project_id?: string;
}

export interface ProjectCreateConfirmResult {
  resource_type?: string;
  project?: {
    id: string;
    name: string;
    code: string;
  };
  conversation_binding?: ConversationBindingResult;
  comment?: string | null;
}

export interface FileDomainConfirmResult {
  handoff_id?: string;
  handoff_status?: string;
  [key: string]: unknown;
}

/** data_inspection.confirm 确认成功后的 result */
export interface DataInspectionConfirmResult {
  handoff_id?: string;
  handoff_status?: string;
  /** true 且 handoff_status=ready 时调用 handoff resume 继续处理 */
  resume_ready?: boolean;
  [key: string]: unknown;
}

/** POST confirm / reject 响应 */
export interface AgentConfirmationDecisionResult {
  confirmation: AgentConfirmation;
  result: unknown;
}

export const CONFIRM_ACTION_LABELS: Record<ConfirmAction, string> = {
  "project.create": "创建项目确认",
  "file.domain.confirm": "文件领域确认",
  "data_inspection.confirm": "数据体检确认",
  "algorithm.confirm": "算法结果风险确认",
};

export const CONFIRM_STATUS_LABELS: Record<string, string> = {
  pending: "待确认",
  confirmed: "已确认",
  rejected: "已拒绝",
};

export function isPendingDataInspection(
  messages: { messageType?: string; payload?: Record<string, unknown> }[]
) {
  return messages.some((msg) => {
    const payload = parseConfirmPayload(msg.payload);
    return (
      msg.messageType === "confirm" &&
      payload?.action === "data_inspection.confirm" &&
      payload.status === "pending"
    );
  });
}
