# Agent Stream v2 分区增强版迁移差异说明

> 面向前端开发。本文只说明“旧版 v2”与“当前分区增强版 v2”的差异和迁移方式；完整接口流程请参考 [Agent Stream v2 前端接入说明](./frontend-agent-stream-v2.md)。

## 1. 版本定义与迁移结论

本文中的两个版本分别是：

- **旧版 v2**：输出事件主要依靠 `message_id` 和事件到达顺序聚合，执行步骤、最终思考和最终正文没有稳定的分区字段。
- **当前分区增强版 v2**：在原 v2 事件上新增 `step_id`、`phase` 和可选的 `source_message_id`，由后端统一划分执行过程、最终思考和最终正文。

这次没有新增 `/v3` 接口，`protocol_version` 仍为字符串 `"2"`。

从传输格式看，本次是**增量兼容**：URL、请求体、SSE 格式和原字段都没有删除。旧前端忽略新增字段后仍能读取事件。

从展示行为看，本次需要前端迁移：如果仍然按 `message_id` 加事件相邻顺序拼接，平台主 Agent 和 DeerFlow 专业 Agent 的思考、工具与正文仍可能混排。

前端迁移的核心只有一句话：

> 先用 `message_id` 定位一轮回复，再用 `phase` 决定展示区域，用 `step_id` 聚合同一步骤，用 `tool_call_id` 更新同一工具卡片。

## 2. 不变的接口

以下接口路径、请求方法和主要请求体均未改变。

| 场景 | 接口 | 本次是否变化 |
| --- | --- | --- |
| 发送消息 | `POST /api/v1/portal/conversation/send-message-v2` | 不变 |
| 继续专业 handoff | `POST /api/v1/portal/conversation/handoff/{handoff_id}/resume` | 不变 |
| 恢复进行中的流 | `GET /api/v1/portal/conversation/stream?conversation_id={conversation_id}` | 不变 |
| 获取聊天历史 | `GET /api/v1/portal/conversation/detail?conversation_id={conversation_id}` | 路径不变，历史消息 payload 增加分区字段 |
| 恢复 Agent 状态 | `GET /api/v1/portal/conversation/agent-state?conversation_id={conversation_id}` | 不变 |
| 停止运行 | `POST /api/v1/portal/conversation/stop` | 不变 |

发送消息请求仍为：

```json
{
  "conversation_id": "uuid",
  "content": "请处理这份航磁数据",
  "file_ids": ["uuid"]
}
```

以下 SSE 规则也没有改变：

- 每条业务事件仍使用 `data: {JSON}`。
- 流结尾仍发送 `data: [DONE]`，`[DONE]` 不能执行 `JSON.parse`。
- `run_id` 仍关联一次运行。
- `sequence` 仍在当前响应内单调递增，可用于排序和去重。
- `run.started.output_message_id` 仍是本轮 Agent 输出的聚合 ID。
- 本轮 `thinking.delta`、`message.delta` 和 `tool.*` 的 `message_id` 仍等于该 `output_message_id`。
- `tool_call_id` 仍用于配对 `tool.started` 与 `tool.completed/failed`。
- handoff、确认卡片、`workspace.open`、断点续传和停止流程均未改变。

## 3. 字段级差异

### 3.1 输出事件公共字段

旧版输出事件：

```ts
type LegacyOutputEvent = {
  run_id: string;
  sequence: number;
  message_id: string;
};
```

当前输出事件：

```ts
type AgentPhase = "execution" | "final";

type OutputEvent = {
  run_id: string;
  sequence: number;
  message_id: string;
  step_id: string;
  phase: AgentPhase;
  source_message_id?: string;
};
```

新增字段说明：

| 字段 | 是否必须接入 | 说明 | 前端用途 |
| --- | --- | --- | --- |
| `step_id` | 是 | 本轮回复内稳定的执行/回答步骤 ID | 聚合同一步骤的过程文字与工具事件 |
| `phase` | 是 | 只会是 `execution` 或 `final` | 决定渲染到执行区、最终思考区或正文区 |
| `source_message_id` | 否 | DeerFlow 等上游运行时的原始消息 ID | 仅诊断和辅助去重，不作为 UI 主键 |

这些字段会出现在以下输出事件的 `data` 中：

- `thinking.delta`
- `message.delta`
- `tool.started`
- `tool.completed`
- `tool.failed`

`run.*`、`workflow.progress`、`workbench.updated` 等事件不要求使用这三个字段进行消息分区。

### 3.2 事件语义差异

| 事件 | 旧版 v2 | 当前分区增强版 v2 |
| --- | --- | --- |
| `thinking.delta` | 通常表示思考或工具轮过程文字，但没有明确分区 | `phase=execution` 表示执行说明；`phase=final` 表示最终回答前的独立思考 |
| `message.delta` | 可能在工具是否出现之前就发送，前端难以确认是否真是最终正文 | 只作为 `phase=final` 的最终正文发送 |
| `tool.started` | 只能通过事件顺序和 `tool_call_id` 判断位置 | 通过 `step_id + phase=execution` 明确归入执行步骤 |
| `tool.completed/failed` | 按 `tool_call_id` 配对，但步骤归属不明确 | 与开始事件具有相同 `step_id`，按 `tool_call_id` 原位更新 |
| 同一轮的多个步骤 | 共用 `message_id`，只能猜测边界 | 共用 `message_id`，但用不同 `step_id` 划分步骤 |
| 主 Agent 与专业 Agent | 两套上游事件形态会暴露给聚合逻辑 | 后端归一为同一套 `phase + step_id` 语义 |

### 3.3 `message_id` 的职责没有改变

同一次运行的所有输出事件仍共用一个 `message_id`。它表示的是**一轮 Agent 回复**，不是一个执行步骤，也不是一个工具调用。

前端不要：

- 为每个 `step_id` 新建一条聊天消息；
- 用 `message_id` 区分多个工具；
- 用 `source_message_id` 替代 `message_id`；
- 仅根据相邻事件是否相同来推断步骤边界。

正确的键关系是：

```text
message_id                         一轮聊天回复
└── step_id                        回复内的一个执行/回答步骤
    └── tool_call_id               步骤内的一次工具调用
```

## 4. 为什么旧版会展示混乱

旧版只有一个聚合级 `message_id`。如果上游先输出文字、随后才形成工具调用，前端可能已经把这段文字追加到了最终正文；后端也无法在事件发送后再把它改成执行过程。

DeerFlow 还可能在一轮运行中产生多条 AI 消息、思考片段和工具事件。旧版丢失这些消息的步骤边界后，前端只能依赖到达顺序，容易出现：

- 工具卡片插入正文中间；
- 执行说明被当成最终回复；
- 最终思考与前面的执行思考合并；
- 工具开始和结束显示成两张卡片；
- 刷新后的历史布局与实时流布局不一致。

当前版本由后端先完成分区，再输出统一事件：

- 平台主 Agent：以一次模型执行轮次生成稳定的 `step_id`；确认本轮是否调用工具后再决定 `execution` 或 `final`。
- DeerFlow 专业 Agent：以上游 AI 消息为步骤边界，过滤历史回放消息，补全工具参数，再转换成统一事件。
- 前端不需要判断当前由哪个 Agent 或 provider 执行。

注意：同一步骤中的 `tool.started` 可能早于 `thinking.delta` 到达。分组必须依赖 `step_id`，不能依赖“思考一定先于工具”的顺序假设。

## 5. 新旧事件示例

### 5.1 旧版：只能根据顺序猜测

下面的事件都具有相同 `message_id`，但没有明确步骤与阶段：

```text
message.delta    "我先加载数据"
tool.started     load_aeromagnetic_data
thinking.delta  "数据加载完成，开始检查"
tool.completed   load_aeromagnetic_data
message.delta    "检查完成，以下是结果……"
```

前端无法可靠判断第一段文字应该属于执行区还是正文区。

### 5.2 当前版本：后端明确分区

```text
thinking.delta   phase=execution  step_id=step-1  "我先加载数据"
tool.started     phase=execution  step_id=step-1  tool_call_id=call-1
tool.completed   phase=execution  step_id=step-1  tool_call_id=call-1

thinking.delta   phase=final      step_id=step-2  "数据检查完成，整理结论"
message.delta    phase=final      step_id=step-2  "检查完成，以下是结果……"
```

渲染结果应为三个互相独立的区域：

1. 执行步骤：`phase=execution` 的思考与工具。
2. 最终思考：`thinking.delta + phase=final`。
3. 最终正文：`message.delta + phase=final`。

### 5.3 当前事件 JSON 示例

执行说明：

```json
{
  "event": "thinking.delta",
  "data": {
    "run_id": "run-uuid",
    "sequence": 3,
    "message_id": "output-message-uuid",
    "step_id": "deerflow:ai-message-uuid",
    "phase": "execution",
    "source_message_id": "ai-message-uuid",
    "delta": "正在加载航磁数据"
  }
}
```

工具开始：

```json
{
  "event": "tool.started",
  "data": {
    "run_id": "run-uuid",
    "sequence": 4,
    "message_id": "output-message-uuid",
    "step_id": "deerflow:ai-message-uuid",
    "phase": "execution",
    "tool_call_id": "call-uuid",
    "name": "load_aeromagnetic_data",
    "arguments": {"file_id": "file-uuid"},
    "status": "running"
  }
}
```

最终正文：

```json
{
  "event": "message.delta",
  "data": {
    "run_id": "run-uuid",
    "sequence": 12,
    "message_id": "output-message-uuid",
    "step_id": "deerflow:final-ai-message-uuid",
    "phase": "final",
    "role": "assistant",
    "delta": "数据加载完成，以下是数据概况……"
  }
}
```

## 6. 前端必须修改的内容

### 6.1 类型定义

建议把分区字段放进所有输出事件的公共基类：

```ts
type AgentPhase = "execution" | "final";

interface StreamOutputBase {
  run_id: string;
  sequence: number;
  message_id: string;
  step_id: string;
  phase: AgentPhase;
  source_message_id?: string;
}

interface ThinkingDeltaData extends StreamOutputBase {
  delta: string;
}

interface MessageDeltaData extends StreamOutputBase {
  role: "assistant";
  delta: string;
}

interface ToolStartedData extends StreamOutputBase {
  tool_call_id: string;
  name: string;
  arguments: unknown;
  status: "running";
}
```

`tool.completed` 和 `tool.failed` 也应继承 `StreamOutputBase`，并按现有接口保留结果或错误字段。

### 6.2 状态结构

推荐把一轮回复建模为：

```ts
type ReplyState = {
  messageId: string;
  executionOrder: string[];
  executionSteps: Record<string, {
    thinking: string;
    tools: Record<string, ToolState>;
  }>;
  finalThinking: string;
  finalContent: string;
};
```

如果界面需要统计“Thought for N seconds”，计时状态应挂在最终思考区域或该回复上，不要把 `phase=execution` 的持续时间合并进去。

### 6.3 reducer 分流规则

```ts
function reduceOutputEvent(state: ChatState, event: StreamEvent) {
  const data = event.data;
  const reply = getOrCreateReply(state, data.message_id);

  if (data.phase === "execution") {
    const step = getOrCreateExecutionStep(reply, data.step_id);

    if (event.event === "thinking.delta") {
      step.thinking += data.delta;
    } else if (event.event === "tool.started") {
      step.tools[data.tool_call_id] = createRunningTool(data);
    } else if (
      event.event === "tool.completed" ||
      event.event === "tool.failed"
    ) {
      step.tools[data.tool_call_id] = updateTool(
        step.tools[data.tool_call_id],
        data,
      );
    }
    return;
  }

  if (data.phase === "final" && event.event === "thinking.delta") {
    reply.finalThinking += data.delta;
    return;
  }

  if (data.phase === "final" && event.event === "message.delta") {
    reply.finalContent += data.delta;
  }
}
```

实现时还需要遵循：

- 使用 `sequence` 做事件排序或重复事件去重，但不要用它分组。
- `executionOrder` 只在首次看到某个 `step_id` 时追加，避免一个步骤重复出现。
- 同一 `tool_call_id` 的 started/completed/failed 原位更新，不新建第二张工具卡片。
- 即使结束事件先恢复、开始事件未在本地状态中，也要能创建占位工具状态再补全。
- `source_message_id` 缺失时不影响渲染。
- 不要根据 `runtime_provider`、Agent 名称或是否处于专业工作台选择不同 reducer。

### 6.4 展示结构

建议按以下顺序展示：

```text
Assistant Reply (message_id)
├── Execution Steps
│   ├── Step (step_id)
│   │   ├── Thinking / execution narration
│   │   └── Tool cards (tool_call_id)
│   └── Step (step_id)
├── Final Thought
└── Final Content
```

可折叠策略属于前端表现层，但数据归属必须由 `phase` 和 `step_id` 决定。

## 7. 历史恢复接口差异

接口路径不变：

```http
GET /api/v1/portal/conversation/detail?conversation_id={conversation_id}
```

旧版 `messages[].payload` 主要保留：

```json
{
  "reasoning_content": "...",
  "tool_calls": [],
  "tool_result": {}
}
```

当前版本会额外保留：

```json
{
  "stream_message_id": "output-message-uuid",
  "step_id": "step-id",
  "phase": "execution",
  "source_message_id": "optional-upstream-message-id",
  "reasoning_content": "...",
  "tool_calls": [],
  "tool_result": {}
}
```

恢复规则：

1. 使用 `payload.stream_message_id` 聚合一轮回复，对应实时流的 `message_id`。
2. 使用 `payload.step_id` 恢复执行步骤。
3. 使用 `payload.phase` 恢复执行区、最终思考区和正文区。
4. tool 消息使用 `tool_call_id` 与工具开始信息配对。
5. 实时 reducer 与历史恢复 normalizer 应产出同一种 `ReplyState`，避免刷新前后布局变化。

注意：数据库中升级前已经存在的旧消息不会凭空获得准确的步骤边界，因此前端仍需保留旧历史回退逻辑。

## 8. 兼容旧事件和旧历史

由于 `protocol_version` 仍为 `"2"`，前端不要只按版本号判断是否存在分区字段。建议逐事件进行能力检测：

```ts
const isPartitioned =
  typeof data.step_id === "string" &&
  (data.phase === "execution" || data.phase === "final");
```

缺少字段时可采用以下回退规则：

| 旧数据 | 建议回退 |
| --- | --- |
| 缺少 `step_id` | 使用 `${message_id}:legacy` 作为临时步骤 ID |
| `message.delta` 缺少 `phase` | 作为最终正文处理 |
| `thinking.delta` 缺少 `phase` | 作为执行思考处理 |
| `tool.*` 缺少 `phase` | 作为执行步骤处理 |
| 历史 assistant 消息包含 `tool_calls` | 作为执行步骤处理 |
| 历史最后一个不含工具的 assistant 消息 | 作为最终回答处理 |

旧版没有足够信息区分“最终思考”和“执行思考”，回退只能保证内容不丢失，无法百分之百还原新区块。

如果前后端同步发布，并且产品不要求继续恢复旧存量布局，可以简化回退逻辑；但不建议因为 `protocol_version === "2"` 就假定字段一定存在。

## 9. 前端改造清单

### 必须修改

- [ ] 输出事件 TypeScript 类型增加 `step_id`、`phase`、可选 `source_message_id`。
- [ ] reducer 从“按事件相邻顺序拼接”改为“`message_id → phase → step_id`”分流。
- [ ] `thinking.delta + execution` 渲染到执行步骤。
- [ ] `tool.* + execution` 渲染到对应步骤，并按 `tool_call_id` 原位更新。
- [ ] `thinking.delta + final` 渲染到独立最终思考区域。
- [ ] `message.delta + final` 只渲染到最终正文区域。
- [ ] 历史恢复读取 `stream_message_id`、`step_id` 和 `phase`。
- [ ] 保留缺少新增字段时的旧事件/旧历史回退。

### 不需要修改

- [ ] 不需要改发送消息 URL 或请求体。
- [ ] 不需要为 DeerFlow 新增一套 SSE parser。
- [ ] 不需要根据主 Agent/专业 Agent 分支渲染。
- [ ] 不需要修改 `[DONE]`、断点续传、停止和 handoff 的处理方式。
- [ ] 不需要把 `protocol_version` 改成 `"2.1"` 或 `"3"`。

## 10. 联调验收用例

前端完成迁移后至少验证以下场景：

| 场景 | 预期结果 |
| --- | --- |
| 平台主 Agent 普通回答 | `message.delta` 全部进入最终正文，不出现空执行步骤 |
| 平台主 Agent 调用一个工具 | 工具轮进入执行区，最后无工具轮进入最终正文；整体只有一轮聊天回复 |
| 平台主 Agent 连续调用多个工具 | 每个步骤按 `step_id` 排列，每个工具按 `tool_call_id` 更新，不重复卡片 |
| DeerFlow 多步骤处理 | 执行说明、工具、最终思考、最终正文彼此分开，不按 provider 特判 |
| 最终回答含思考 | `thinking.delta + final` 位于正文上方，不进入可折叠执行步骤 |
| 刷新页面 | 历史恢复后的步骤分组与实时流完成时一致 |
| 恢复旧会话 | 缺少分区字段时内容仍可显示，不因字段为空报错 |
| SSE 正常结束 | 收到 `[DONE]` 后关闭加载状态，行为与旧版一致 |
| 已完成会话重连 | stream 接口返回 `204` 时不创建新的空回复 |

建议联调时记录每条输出事件的以下字段，定位问题时足够复现分组过程：

```text
event, run_id, sequence, message_id, step_id, phase, tool_call_id
```

`source_message_id` 只在需要追踪 DeerFlow 上游消息时记录，不参与常规 UI 状态键设计。

## 11. 一句话对照

| 旧版写法 | 当前写法 |
| --- | --- |
| `message_id` 决定整轮内容，事件顺序决定放哪里 | `message_id` 决定整轮，`phase` 决定区域，`step_id` 决定步骤 |
| `thinking.delta` 全部混在一个思考区 | `execution` 与 `final` 思考分开 |
| `message.delta` 可能与工具过程混排 | `message.delta` 只表示最终正文 |
| 主 Agent、DeerFlow 可能需要不同判断 | 两者使用相同 reducer |
| 历史只恢复 reasoning/tool 内容 | 历史同时恢复 `stream_message_id + step_id + phase` |
