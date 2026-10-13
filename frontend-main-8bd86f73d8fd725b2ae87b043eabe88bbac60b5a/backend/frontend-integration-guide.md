# 前端接口对接指南

## 0. 本次前端改动清单

前端只需要处理以下变化：

1. 删除所有 Task 接口、`task_id` 和任务状态相关逻辑。
2. 创建会话时 `project_id` 保持可选；不传就是独立会话，并删除 `task_id`。
3. 对话统一调用 `POST /conversation/send-message-v2`。
4. 收到 `confirmation.required` 时按 `action` 渲染确认卡片。
5. `action=project.create` 确认成功后，后端自动把未归属项目的当前会话绑定到新项目；前端不调用额外绑定接口。
6. 只有收到 `workspace.open` 才跳转专业工作台。

### 0.1 旧版与当前版对照

| 对接项 | 旧版 | 当前版 | 前端改动 |
| --- | --- | --- | --- |
| 业务层级 | 项目 → Task → 会话 | 项目（可选）→ 会话 | 删除 Task 页面、状态和缓存 |
| 创建会话 | `project_id`、`task_id` 均可传 | 只保留可选 `project_id` | 删除请求和响应中的 `task_id` |
| 会话列表 | 可按 `project_id`、`task_id` 查询 | 只按 `project_id` 查询 | 删除 Task 筛选与任务会话树 |
| 对话创建资源 | 支持创建项目、创建 Task | 只支持创建项目 | 删除 Task 确认卡片 |
| 对话创建项目 | 确认后只创建项目 | 确认后创建项目，并自动绑定未归属项目的当前会话 | 读取 `result.conversation_binding` 更新页面状态 |
| 专业路由 | 创建或选择 Task 后进入专业 Agent | 文件匹配后直接创建 handoff 和专业 Agent session | 不再等待 Task 创建/选择 |
| 文件上传 | 可传 `task_id`，默认 `file_scope=task` | 不再传 `task_id`，会话附件使用 `conversation_upload` | 修改上传请求和文件类型定义 |
| handoff | 包含 `target_task_id` | 不再包含 `target_task_id` | 删除 handoff 中的 Task 关联 |
| 进度事件 | `task.progress` | `workflow.progress` | 修改 SSE 事件名和状态字段 |
| 状态恢复 | `task`、`task_progress` | `project`、`workflow_progress` | 更新 `agent-state` 类型与恢复逻辑 |
| Workbench | 可按 Task 关联结果 | 按会话关联结果，项目仅为可选归属 | 右侧页面继续使用 `conversation_id` 查询 |
| 专业页跳转 | 可能依赖 Task/路由状态 | 只以 `workspace.open` 为准 | 收到该事件后再跳转 |

### 0.2 必须删除的旧接口与字段

旧接口不再使用：

```text
/api/v1/portal/task/*
/api/v1/portal/conversation/task-tree
```

前端类型、请求参数和本地状态中删除：

```text
task_id
target_task_id
task
task_progress
```

对应替换关系：

```text
task.progress  -> workflow.progress
task_progress -> workflow_progress
file_scope=task -> file_scope=conversation_upload（会话附件）
```

## 1. 当前业务边界

后端已移除业务任务（Task）模型。前端不再调用 `/portal/task/*`，也不再保存或传递 `task_id`。

当前关系为：

```text
用户
 ├─ 项目（可选归属）
 └─ 会话
     ├─ 文件
     ├─ 消息 / runs
     ├─ handoff
     └─ Workbench 结果
```

普通能力和专业能力对用户仍表现为同一个助手；Agent 路由是后端内部行为。

## 2. 认证

除公共上传等明确公开接口外，请求统一携带：

```http
Authorization: Bearer <access-token>
```

登录：

```http
POST /api/v1/auth/login
```

## 3. 项目

```http
GET  /api/v1/portal/project/list
GET  /api/v1/portal/project/detail?project_id={id}
POST /api/v1/portal/project/create
POST /api/v1/portal/project/update
POST /api/v1/portal/project/archive
```

用户通过对话创建项目时，模型会发起 `request_project_create`，SSE 返回 `confirmation.required`；确认成功后才实际创建。若发起确认的会话尚未关联项目，后端会在同一事务中自动把该会话及其未归属项目的文件、Agent 会话和 Workbench 结果绑定到新项目，前端不需要再调用绑定接口。已经关联项目的会话不会被隐式迁移。

### 3.1 项目创建确认事件

`send-message-v2` 返回：

```text
event: confirmation.required
data: {
  "conversation_id": "conversation-uuid",
  "confirmation_id": "confirmation-uuid",
  "action": "project.create",
  "status": "pending",
  "title": "确认创建项目：杭州航磁项目",
  "summary": "项目编码：hangzhou-aero",
  "params": {
    "name": "杭州航磁项目",
    "code": "hangzhou-aero",
    "description": "项目说明"
  },
  "confirmEndpoint": "/api/v1/portal/agent-confirmation/confirmation-uuid/confirm",
  "rejectEndpoint": "/api/v1/portal/agent-confirmation/confirmation-uuid/reject"
}
```

前端使用 `confirmation_id` 作为卡片主键，通过 `action` 选择卡片类型；接口地址也可以直接使用事件返回的 `confirmEndpoint` 和 `rejectEndpoint`。

确认：

```http
POST /api/v1/portal/agent-confirmation/{confirmation_id}/confirm
Content-Type: application/json

{}
```

确认成功时，响应 `data.result` 示例：

```json
{
  "resource_type": "project",
  "project": {
    "id": "project-uuid",
    "name": "杭州航磁项目",
    "code": "hangzhou-aero"
  },
  "conversation_binding": {
    "status": "bound",
    "bound": true,
    "conversation_id": "conversation-uuid",
    "project_id": "project-uuid"
  },
  "comment": null
}
```

前端收到 `conversation_binding.status=bound` 后：

- 更新当前会话的 `project_id`；
- 刷新项目列表和对应项目下的会话列表；
- 保持当前聊天页面，不调用 handoff resume；
- 后续消息继续使用原 `conversation_id` 调用 `send-message-v2`。

如果会话原本已有项目，后端不会隐式迁移，返回：

```json
{
  "status": "already_bound",
  "bound": false,
  "conversation_id": "conversation-uuid",
  "project_id": "current-project-uuid",
  "requested_project_id": "new-project-uuid"
}
```

此时新项目仍已创建，但当前会话继续归属于原项目。

## 4. 会话与消息

创建会话：

```http
POST /api/v1/portal/conversation/create
Content-Type: application/json

{
  "title": "航磁数据处理",
  "project_id": "uuid-or-null"
}
```

`project_id` 可省略。响应不包含 `task_id`。

独立会话：

```json
{
  "title": "普通问答"
}
```

项目会话：

```json
{
  "title": "杭州项目会话",
  "project_id": "project-uuid"
}
```

传入 `project_id` 时，项目必须存在且当前用户具有访问权限。

常用接口：

```http
GET  /api/v1/portal/conversation/list
GET  /api/v1/portal/conversation/detail?conversation_id={id}
POST /api/v1/portal/conversation/rename
POST /api/v1/portal/conversation/archive
POST /api/v1/portal/conversation/delete
POST /api/v1/portal/conversation/send-message-v2
```

新页面只接 `send-message-v2`。事件结构和聚合方式见 `frontend-agent-stream-v2.md`。

## 5. 文件

创建上传地址：

```http
POST /api/v1/portal/file/create-upload-url

{
  "conversation_id": "uuid",
  "project_id": "uuid-or-null",
  "original_name": "survey.csv",
  "content_type": "text/csv",
  "file_scope": "conversation_upload"
}
```

项目级文件使用 `file_scope=project` 并传 `project_id`；会话附件使用 `file_scope=conversation_upload` 并传 `conversation_id`。

上传流程：

```text
create-upload-url -> PUT 对象存储 -> confirm-upload
```

```http
POST /api/v1/portal/file/confirm-upload
POST /api/v1/portal/file/create-download-url
GET  /api/v1/portal/file/list?conversation_id={id}
GET  /api/v1/portal/file/detail?file_id={id}
POST /api/v1/portal/file/delete
```

`confirm-upload` 只完成上传确认和领域分类，不直接执行专业算法。文件随 `send-message-v2.file_ids` 进入本轮路由。

## 6. 航磁路由与确认

```text
普通文件           -> 平台回答
航磁完整匹配       -> handoff.ready
航磁部分匹配       -> 文件确认卡片 -> handoff ready
handoff resume     -> 专业页面和算法流
```

确认接口：

```http
POST /api/v1/portal/agent-confirmation/{confirmation_id}/confirm
POST /api/v1/portal/agent-confirmation/{confirmation_id}/reject
```

确认后的处理必须按 `action` 区分：

| action | 确认后处理 |
| --- | --- |
| `project.create` | 更新项目和会话归属，不调用 resume |
| `file.domain.confirm` | 当结果中的 `handoff_status=ready` 时调用 handoff resume |
| `data_inspection.confirm` | 当结果中 `resume_ready=true` 且 `handoff_status=ready` 时调用 handoff resume（无请求体）；处理中隐藏推荐并消费 SSE；完成后刷新工作台、会话状态与推荐问题 |
| `algorithm.confirm` | 更新确认卡片和 Workbench 状态 |

继续专业流：

```http
POST /api/v1/portal/conversation/handoff/{handoff_id}/resume
Accept: text/event-stream
```

`handoff_id` 从 `handoff.created` / `handoff.ready` 获取；刷新后从 `agent-state.handoff.id` 恢复。收到 resume SSE 的第一条 `workspace.open` 后跳转专业页面。

## 7. Workbench

```http
GET /api/v1/portal/workbench/latest?conversation_id={id}
GET /api/v1/portal/workbench/list?conversation_id={id}
GET /api/v1/portal/workbench/{result_id}
```

折线、对比折线、散点和等值线全部返回结构化 JSON，由前端动态渲染；完整契约见 `WORKBENCH_JSON_API.md`。

实时更新来自 SSE：

```text
workflow.progress
artifact.updated
workbench.updated
```

## 8. 页面刷新恢复

```http
GET /api/v1/portal/conversation/agent-state?conversation_id={id}
```

恢复字段包括活动文件、文件画像、待确认卡片（`pending_confirmations`）、handoff、Agent sessions、runs、artifacts、workbench 和 `workflow_progress`。这些数据均来自数据库，不会触发模型调用。前端用 `pending_confirmations` 重建待确认卡；若 handoff 为 `ready`，用 `handoff.id` 继续调用 resume。
