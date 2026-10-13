# 前端对接文档：专业 Agent 绑定

> 所有接口需携带 `Authorization: Bearer <access-token>`。

---

## 1. 绑定规则

当专业 handoff 状态变为 `completed`（第二次 resume 成功执行完专业算法后），会话**永久绑定**该专业 Agent。

- 一个会话只能绑定一个专业 Agent，绑定后不可解绑，直到会话归档。
- 后续该会话的专业路由必须与已绑定 Agent 一致，否则触发冲突（见第 3 节）。
- 平台普通问答不受绑定影响。

---

## 2. 返回绑定信息的接口

以下接口均返回绑定信息，前端可直接展示已绑定的专业 Agent 名称、code 等：

| 接口 | 方法 | 路径 |
|------|------|------|
| 会话状态恢复 | GET | `/api/v1/portal/conversation/agent-state` |
| 会话列表 | GET | `/api/v1/portal/conversation/list` |
| 会话详情 | GET | `/api/v1/portal/conversation/detail` |
| 会话完整详情 | GET | `/api/v1/portal/conversation/detail/full` |
| 项目会话树 | GET | `/api/v1/portal/conversation/project-tree` |

### 2.1 字段结构

`conversation` 对象中增加两个字段：

```json
{
  "bound_professional_agent_id": "00000000-0000-0000-0000-000000000902",
  "bound_professional_agent": {
    "id": "00000000-0000-0000-0000-000000000902",
    "name": "航磁 Agent",
    "code": "aeromagnetic-agent",
    "description": null,
    "runtime_provider": "deerflow",
    "status": "active",
    "sort_order": 0,
    "archived_at": null,
    "created_at": "2026-07-18T10:00:00Z",
    "updated_at": "2026-07-18T10:00:00Z"
  }
}
```

**未绑定的会话两个字段均为 `null`：**

```json
{
  "bound_professional_agent_id": null,
  "bound_professional_agent": null
}
```

### 2.2 `agent-state` 响应

`agent-state` 接口的顶层也包含 `bound_professional_agent` 字段：

```json
{
  "protocol_version": "2",
  "conversation_id": "uuid",
  "current_agent": { ... },
  "bound_professional_agent": { ... },
  ...
}
```

### 2.3 前端展示建议

- **会话列表**：列表项右侧显示已绑定专业 Agent 的名称（如"航磁 Agent"），或显示一个绑定标记。
- **会话详情**：在会话标题下方展示"已绑定专业：航磁 Agent"。
- **判断逻辑**：`bound_professional_agent != null` 表示已绑定；`bound_professional_agent.id` 可用于跳转到 Agent 详情。

---

## 3. 绑定冲突处理

### 3.1 冲突场景

当会话已绑定专业 Agent A，用户发送文件消息后路由解析到专业 Agent B（与 A 不同），系统拒绝切换并回退到平台兜底响应。

### 3.2 SSE 事件

冲突时 SSE 流输出以下事件，**不创建 handoff**：

```
route.decided
run.completed
data: [DONE]
```

**`route.decided` 冲突响应：**

```json
{
  "conversation_id": "uuid",
  "route": "platform",
  "source_agent_id": "uuid",
  "target_agent_id": "uuid",
  "reason": "professional_binding_conflict",
  "requires_handoff": false,
  "handoff_id": null,
  "file_ids": ["uuid"],
  "blocked_file_ids": [],
  "notice": "本会话已绑定其他专业智能体，无法切换到其他专业。如需切换请新建会话。"
}
```

**`run.completed`：**

```json
{
  "conversation_id": "uuid",
  "status": "succeeded",
  "message": "本会话已绑定其他专业智能体，无法切换到其他专业。如需切换请新建会话。"
}
```

### 3.3 前端处理建议

- 收到 `route.decided.reason == "professional_binding_conflict"` 时，展示 `notice` 中的提示文案。
- 引导用户新建会话以使用其他专业 Agent。
- 此场景下不会出现 `handoff.ready` 事件，前端不应显示"开始处理"按钮。

---

## 4. 错误码

| 错误码 | 说明 |
|--------|------|
| `professional_binding_conflict` | 会话已绑定其他专业 Agent，拒绝切换 |
