import { reactive } from "vue";
import dayjs from "dayjs";

// ============================================================
// Agent 对话 · 演示驱动 store
//   上传文件 → 自动执行全流程 → 逐阶段输出报告
// ============================================================

export type AgentRole = "user" | "agent" | "sys";

export interface AgentChip {
  label: string;
  value: string;
  tone?: "ok" | "warn" | "hot" | "muted";
}

export interface AgentAction {
  label: string;
  path: string;
  tab?: string;
}

/** 对话内的人工确认选项 */
export interface AgentChoice {
  key: string;
  label: string;
  desc?: string;
}

export interface AgentMessage {
  id: string;
  role: AgentRole;
  text: string;
  time: string;
  /** agent 报告附带的结构化小标签（如 钻孔 59 / 样品 3679 …） */
  chips?: AgentChip[];
  /** agent 报告附带的"查看详情"动作按钮 */
  actions?: AgentAction[];
  /** agent 阶段标题（显示在气泡上方的小徽标） */
  stage?: string;
  tone?: "ok" | "warn" | "info";
  /** 是否来自本地文件上传 */
  fileName?: string;
  /** 需要用户在对话内确认的选项（一旦携带此字段即暂停等待选择） */
  choices?: AgentChoice[];
  /** 用户已选中的选项 key */
  pickedKey?: string;
  /** 选择 other 时用户填写的说明 */
  otherNote?: string;
}

export type AgentStatus = "idle" | "running";

const messages = reactive<AgentMessage[]>([]);

const state = reactive<{
  status: AgentStatus;
  /** 运行令牌：用于取消旧的一轮演示 */
  runToken: number;
  uploaded: boolean;
  uploadedName: string;
  /** 侧栏是否展开 */
  open: boolean;
}>({
  status: "idle",
  runToken: 0,
  uploaded: false,
  uploadedName: "",
  open: true,
});

function toggleOpen() {
  state.open = !state.open;
}

function uid(): string {
  return `m-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;
}

function now(): string {
  return dayjs().format("HH:mm:ss");
}

/** 追加一条消息；流式打字由 UI 层控制 */
function push(msg: Omit<AgentMessage, "id" | "time">): AgentMessage {
  const m: AgentMessage = { ...msg, id: uid(), time: now() };
  messages.push(m);
  return m;
}

function pushUser(text: string, fileName?: string) {
  return push({ role: "user", text, fileName });
}

function pushAgent(text: string, extra?: Partial<AgentMessage>) {
  return push({ role: "agent", text, ...extra });
}

function pushSys(text: string) {
  return push({ role: "sys", text });
}

function clear() {
  messages.splice(0, messages.length);
  state.status = "idle";
  state.uploaded = false;
  state.uploadedName = "";
}

/** 打字机效果：逐步写入某条 agent 消息的 text */
function updateText(id: string, text: string) {
  const m = messages.find((x) => x.id === id);
  if (m) m.text = text;
}

const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

export function useAgentStore() {
  return {
    messages,
    state,
    pushUser,
    pushAgent,
    pushSys,
    clear,
    toggleOpen,
    updateText,
    sleep,
  };
}
