# Composables 方法地图

> 平台核心业务逻辑集中在 `src/composables/`。接口细节见 `backend/frontend-integration-guide.md` 与 `backend/frontend-agent-stream-v2.md`。

---

## 阅读顺序建议

```
useConversationWorkspace  ← 编排中心，先读
useConversationSSE        ← SSE v2 事件分发
useFileUpload             ← 三步上传
useArtifactPreview        ← 产物预览/下载
usePermission             ← Admin RBAC
```

---

## useConversationWorkspace

**文件**：`src/composables/useConversationWorkspace.ts`  
**消费者**：`ConversationHomeView.vue`  
**职责**：管理 `conversationId` / 消息 / Workbench / handoff，串联上传、确认卡、SSE v2。

### 响应式状态

| 字段 | 说明 |
| --- | --- |
| `conversationId` | 当前会话 ID |
| `messages` | 左侧 Agent 面板消息 |
| `workbenchPage` | 右侧 Workbench JSON |
| `workbenchProgress` | latest 接口自带的流水线进度 |
| `workflowProgress` | SSE `workflow.progress` 快照 |
| `handoffId` | 专业路由 handoff |
| `workspaceOpened` | `workspace.open` 事件，驱动跳转专业视图 |
| `conversationFiles` | `/file/list?conversation_id=` 会话文件（打开抽屉时加载） |

### 入口场景

| 方法 | 触发场景 | 行为 |
| --- | --- | --- |
| `autoCreateAndSend(text, file?)` | 落地页 / draft 首条消息 | `conversation/create` → 上传 → `send-message-v2` |
| `enterDraftConversation()` | 侧栏「新会话」 | 清空本地状态，等首条消息再建会话 |
| `loadConversationById(id)` | 路由 `?conversationId=` | detail + workbench + agent-state 恢复 |

### 确认卡分支

| action | 确认后 |
| --- | --- |
| `project.create` | 读 `conversation_binding`，刷新项目/会话，不 resume |
| `file.domain.confirm` | `handoff_status=ready` 时 `resumeHandoff` |
| `data_inspection.confirm` | `resume_ready=true` 且 `handoff_status=ready` 时 `resumeHandoff`（无请求体）；处理中隐藏推荐并消费 SSE；完成后刷新工作台、会话与推荐 |
| `algorithm.confirm` | 刷新消息与 Workbench |

页面恢复时通过 `agent-state.pending_confirmations` 重建待确认卡。`recommended-questions` 在 `awaiting_confirmation` / `awaiting_processing` / `awaiting_upload` 返回空列表属正常。

---

## useConversationSSE

**文件**：`src/composables/useConversationSSE.ts`  
消费 `send-message-v2` / `handoff/{id}/resume` 的 SSE，按 v2 事件分发（含 `workflow.progress`、`workspace.open` 等）。

---

## useFileUpload

会话附件：`file_scope=conversation_upload`，参数为 `conversationId` + 可选 `projectId`，不传 `task_id`。

---

## ConversationHomeView 与 composable 的分工

| 层 | 职责 |
| --- | --- |
| `ConversationHomeView` | UI、路由 query（`conversationId` / `draft`）、落地页/工作台切换、抽屉 |
| `useConversationWorkspace` | 业务状态与 API |

路由名：`ConversationHome`（原 `TaskHome`）。
