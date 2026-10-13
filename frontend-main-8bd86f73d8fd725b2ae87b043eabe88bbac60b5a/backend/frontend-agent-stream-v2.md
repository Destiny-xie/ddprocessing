# Agent Stream v2 前端接入说明

## 1. 对接结论

所有对话统一调用：

```http
POST /api/v1/portal/conversation/send-message-v2
Content-Type: application/json
Accept: text/event-stream
Authorization: Bearer <access-token>
```

```json
{
  "conversation_id": "uuid",
  "content": "请处理这份航磁数据",
  "file_ids": ["uuid"]
}
```

系统不再提供业务任务（Task）接口或 `task_id`。项目是可选归属，会话是消息与运行状态的主容器，专业处理通过 `handoff_id` 关联。

后端自动路由：

- 无文件或文件不匹配航磁规范：平台能力直接回答。
- 文件部分匹配：返回 `confirmation.required`，前端展示文件信息确认卡片。
- 文件完整匹配或确认完成：handoff 进入 `ready`。
- 前端调用 resume；收到 `workspace.open` 后跳转专业工作台。

## 2. handoff 流程

首次消息流：

```text
run.started
file.classified            # 本轮有文件时，每个文件一条
route.decided
handoff.created            # 进入专业路由时出现，立即保存 handoff_id
confirmation.required      # 仅部分匹配时出现
handoff.ready              # 完整匹配时直接出现
run.completed
```

部分匹配确认成功后，确认接口的 `result` 会返回：

```json
{
  "handoff_id": "uuid",
  "handoff_status": "ready"
}
```

确认卡片接口：

```http
POST /api/v1/portal/agent-confirmation/{confirmation_id}/confirm
POST /api/v1/portal/agent-confirmation/{confirmation_id}/reject
```

`confirmation.required` 不一定意味着要进入专业页面。前端先检查 `action`：

- `project.create`：确认后读取 `result.project` 和 `result.conversation_binding`，更新当前会话归属；继续使用原 `send-message-v2`，不要调用 resume。
- `file.domain.confirm`：确认结果的 `handoff_status=ready` 后才调用 resume。
- 页面跳转只以 `workspace.open` 为准。

handoff 就绪后继续同一轮专业处理：

```http
POST /api/v1/portal/conversation/handoff/{handoff_id}/resume
Accept: text/event-stream
Authorization: Bearer <access-token>
```

专业流第一条事件固定为：

```json
{
  "event": "workspace.open",
  "data": {
    "protocol_version": "2",
    "workspace": "professional",
    "page": "agent-workbench",
    "project_id": "uuid-or-null",
    "conversation_id": "uuid",
    "handoff_id": "uuid",
    "target_agent_id": "uuid",
    "reason": "confirmed_aeromagnetic_file_match"
  }
}
```

前端收到 `workspace.open` 后跳转专业页面，并继续消费同一个 SSE 响应。

## 3. v2 事件

| event | 用途 |
| --- | --- |
| `workspace.open` | 打开专业 Agent 工作台 |
| `agent.handoff.started/completed/failed` | 专业转接生命周期 |
| `run.started/completed/failed` | 单次 Agent 运行生命周期 |
| `thinking.delta` | 思考增量，按 `message_id` 聚合 |
| `message.delta` | 正文增量，按 `message_id` 聚合 |
| `tool.started/completed/failed` | 工具执行，按 `tool_call_id` 关联 |
| `workflow.progress` | 多步骤执行进度快照 |
| `artifact.updated` | 产物路径更新 |
| `workbench.updated` | 右侧工作台 JSON 更新，页面取 `data` 渲染 |
| `extension` | 未标准化的 DeerFlow 扩展事件，可仅记录 |

运行阶段事件都带 `run_id` 和本响应内单调递增的 `sequence`。handoff 控制事件使用 `handoff_id` 关联。

### workflow.progress

简单问答没有步骤清单时不发送。复杂流程在步骤生成和状态变化时发送：

```json
{
  "run_id": "uuid",
  "sequence": 5,
  "current_step": 2,
  "total_steps": 3,
  "completed_steps": 1,
  "current_step_title": "日变校正",
  "status": "in_progress",
  "steps": [
    {"title": "检查输入数据", "status": "completed"},
    {"title": "日变校正", "status": "in_progress"},
    {"title": "质量检查", "status": "pending"}
  ]
}
```

### workbench.updated

```json
{
  "run_id": "uuid",
  "sequence": 9,
  "status": "created",
  "result_id": "uuid",
  "result_type": "diurnal_correction",
  "title": "日变改正结果",
  "data": {}
}
```

`data` 遵循 `WORKBENCH_JSON_API.md`，折线、散点、等值线等均由前端使用结构化数据动态渲染。

## 4. 消息分区

- `thinking.delta` 和 `tool.*` 放入“执行步骤/思考”区域。
- `message.delta` 放入最终正文区域。
- delta 不直接创建新消息；分别按 `message_id`、`tool_call_id` 聚合。
- `message_id` 为 `null` 时，同流内所有 null 归为一组聚合。

工具结果消息 ID 可能不同于发起调用的 AI 消息 ID，因此工具关联只使用 `tool_call_id`。

## 5. 刷新恢复

```http
GET /api/v1/portal/conversation/agent-state?conversation_id={conversation_id}
```

该接口恢复活动文件、文件画像、待确认卡片（`pending_confirmations`）、最新 handoff、Agent sessions、runs、artifacts、workbench 和 `workflow_progress`。前端用 `pending_confirmations` 重建待确认卡；若 handoff 为 `ready`，使用 `handoff.id` 继续调用 resume。

聊天历史使用：

```http
GET /api/v1/portal/conversation/detail?conversation_id={conversation_id}
```

历史思考与工具信息位于 `messages[].payload.reasoning_content`、`tool_calls` 和 `tool_result`。
