# 用户长期记忆 — 前端对接文档

> 后端已实现至"统一记忆上下文注入"阶段。本文档是前端对接所需的唯一接口契约。
> 所有接口只操作**当前登录用户**自己的记忆，请求体不接受 `user_id`。

## 1. 概念

- **全局记忆**：每个用户至多一份，跨项目生效（沟通偏好、输出习惯等）。
- **项目记忆**：每个用户在每个项目下至多一份，不向项目其他成员共享。
- 记忆是一份 **Markdown 文档**，不是条目列表。前端展示为可编辑文本。
- `source_type` 标记最近一次修改来源：`frontend`（前端编辑）/ `explicit`（对话中明确要求记住）/ `automatic`（后台自动）/ `migration`（旧数据迁移）。

## 2. 通用约定

### 2.1 基础路径

```
/api/v1/portal/memory
```

所有接口需 `Authorization: Bearer <access_token>`。

### 2.2 响应封装

所有 JSON 响应被中间件统一包裹为：

```json
{ "code": 200, "status": "success", "message": "成功", "data": <实际载荷> }
```

前端取 `data` 字段。详见下方各接口。

### 2.3 空状态约定（重要）

**无记忆时不返回 404**，返回 `200` + 空文档模型，降低前端分支复杂度：

```json
{
  "exists": false,
  "id": null,
  "scope": "user",
  "project_id": null,
  "content": "",
  "version": 0,
  "token_count": 0,
  "source_type": null,
  "source_message_id": null,
  "created_at": null,
  "updated_at": null
}
```

前端首次进入页面直接用此结构渲染空模板。

### 2.4 乐观锁（version）

记忆文档带 `version` 字段，从 1 开始递增；空状态为 0。

- **首次创建**：请求传 `expected_version = 0`。
- **更新**：请求传加载时拿到的 `version`。
- 成功后版本 +1。
- 版本不符（被其他会话改过）→ 冲突错误（见 §6）。

## 3. 全局记忆

### 3.1 获取全局记忆

```
GET /api/v1/portal/memory/global
```

响应 `data`（有记忆时）：

```json
{
  "exists": true,
  "id": "ec9e25ba-9a30-4b35-bf56-bdcfdd0aa111",
  "scope": "user",
  "project_id": null,
  "content": "## 沟通偏好\n\n- 默认使用中文回答。",
  "version": 3,
  "token_count": 24,
  "source_type": "frontend",
  "source_message_id": null,
  "created_at": "2026-07-28T10:00:00+08:00",
  "updated_at": "2026-07-28T11:00:00+08:00"
}
```

### 3.2 更新全局记忆

```
POST /api/v1/portal/memory/global/update
```

请求体：

```json
{ "content": "## 沟通偏好\n\n- 默认使用中文回答。", "expected_version": 3 }
```

- `content` 不能为空/纯空白。
- `source_type` 由服务端固定为 `frontend`。
- 响应 `data`：更新后的完整文档（同 3.1 结构）。

### 3.3 删除全局记忆

```
POST /api/v1/portal/memory/global/delete
```

请求体：

```json
{ "expected_version": 4 }
```

响应 `data`：

```json
{ "deleted": true, "scope": "user", "project_id": null }
```

- 软删除，立即停止注入。
- 重复删除幂等（已删除再删仍返回 `deleted: true`）。

## 4. 项目记忆

### 4.1 获取项目记忆列表

```
GET /api/v1/portal/memory/project/list
```

查询参数（沿用平台分页规范）：

| 参数 | 类型 | 说明 |
|---|---|---|
| `pageNumber` | int | 页码，从 1 起 |
| `pageSize` | int | 每页条数 |
| `limit` | int | 兼容旧分页 |
| `offset` | int | 兼容旧分页 |
| `project_status` | string? | 可选，按项目状态过滤 |
| `keyword` | string? | 可选，按项目名称/代号模糊搜索 |

响应 `data`（列表主体是**当前用户可访问的项目**，每个项目附带其个人记忆摘要）：

```json
{
  "infoLists": [
    {
      "project_id": "5a9713da-5fa4-4979-8a4e-69066bc1b111",
      "project_name": "西部测区",
      "project_code": "WEST-001",
      "project_status": "active",
      "has_memory": true,
      "memory_id": "22bdcc2d-c448-4788-aab4-f6dc0770f111",
      "memory_preview": "## 项目背景",
      "memory_version": 4,
      "memory_updated_at": "2026-07-28T11:00:00+08:00"
    },
    {
      "project_id": "bcb9466e-35b3-4e20-baae-eefeed69b222",
      "project_name": "东部测区",
      "project_code": "EAST-001",
      "project_status": "active",
      "has_memory": false,
      "memory_id": null,
      "memory_preview": null,
      "memory_version": 0,
      "memory_updated_at": null
    }
  ],
  "totalNumber": "2",
  "pageNumber": 1,
  "pageSize": 20
}
```

- `memory_preview` 为内容首行、截断 120 字符。
- 用户无权访问的项目不会出现在列表中。

### 4.2 获取项目记忆详情

```
GET /api/v1/portal/memory/project/detail?project_id=<uuid>
```

- 无记忆时返回空文档模型（`exists=false, version=0, scope="project"`），不返回 404。
- 无项目权限 → 错误（见 §6）。

### 4.3 更新项目记忆

```
POST /api/v1/portal/memory/project/update
```

请求体：

```json
{
  "project_id": "5a9713da-5fa4-4979-8a4e-69066bc1b111",
  "content": "## 项目背景\n\n- 当前项目使用 CGCS2000 坐标系。",
  "expected_version": 4
}
```

### 4.4 删除项目记忆

```
POST /api/v1/portal/memory/project/delete
```

请求体：

```json
{ "project_id": "5a9713da-5fa4-4979-8a4e-69066bc1b111", "expected_version": 5 }
```

响应 `data`：

```json
{ "deleted": true, "scope": "project", "project_id": "5a9713da-..." }
```

## 5. 记忆治理接口（revision / restore / compact）

### 5.1 获取修订历史

```
GET /api/v1/portal/memory/global/revisions
GET /api/v1/portal/memory/project/revisions?project_id=<uuid>
```

响应 `data`：

```json
{
  "infoLists": [
    {
      "id": "...",
      "version": 2,
      "content": "## 沟通偏好\n\n- 默认使用中文回答。\n- 先结论",
      "token_count": 30,
      "source_type": "frontend",
      "change_summary": null,
      "created_at": "2026-07-28T11:00:00+08:00",
      "created_by": null
    }
  ],
  "totalNumber": "2"
}
```

- 按 `version` 倒序返回。
- 无记忆时返回空列表（`totalNumber: "0"`）。
- 含完整 `content`，前端可据此做版本对比/预览。

### 5.2 恢复指定版本

```
POST /api/v1/portal/memory/global/restore
POST /api/v1/portal/memory/project/restore
```

请求体（全局）：

```json
{ "version": 1, "expected_version": 3 }
```

项目版多一个 `project_id`。规则：
- 把文档内容恢复为指定版本的 `content`，版本号 +1。
- `expected_version` 为当前版本（CAS）。
- 若指定版本与当前内容相同，不产生新版本。
- 版本不存在 → `memory_revision_not_found`。

响应 `data`：更新后的完整文档（同 §3.1 结构）。

### 5.3 压缩文档

```
POST /api/v1/portal/memory/global/compact
POST /api/v1/portal/memory/project/compact
```

请求体（全局）：

```json
{ "expected_version": 3 }
```

项目版多一个 `project_id`。规则：
- 确定性压缩：去重同 section 内相同行、丢弃空 section、折叠多余空行。
- 不改变事实含义，不调用 LLM（语义级压缩是后续增强）。
- 若内容已无可压缩，不产生新版本。
- 成功后版本 +1，产生新 revision。

响应 `data`：压缩后的完整文档。

## 6. 建议的页面结构

### 5.1 全局记忆页

- Markdown / 多行文本编辑器。
- 展示：当前 token 估算（`token_count`，上限 600）、最近更新时间、`source_type`。
- 保存按钮提交加载时的 `version`。
- 删除/清空按钮带二次确认。

### 5.2 项目记忆页

- 左侧/上方项目列表（来自 §4.1），展示是否有记忆 + 预览。
- 选中项目后加载详情（§4.2），支持编辑/保存/删除。
- 无记忆时显示空模板。

## 7. 错误处理（重要，需与后端确认）

### 7.1 当前实际行为

后端 `AppError` 异常经统一 handler 处理后，**所有业务错误都返回 HTTP 500**，响应体为：

```json
{ "code": 500, "status": "error", "message": "<具体错误描述>", "data": {} }
```

即：**HTTP 状态码无法区分 409/403/422/400**，错误码字符串也未进入响应体，前端只能依据 `message` 文本判断。

### 7.2 设计预期的错误码

设计文档定义了以下错误码（供前端逻辑判断参考，**当前未在响应体暴露**）：

| 错误码 | 设计 HTTP | 含义 |
|---|---:|---|
| `platform_memory_disabled` | 400 | 记忆功能未启用 |
| `memory_version_conflict` | 409 | 乐观锁版本不一致（被其他会话改过） |
| `memory_content_too_large` | 422 | 超 token 上限（全局 600 / 项目 1200） |
| `sensitive_memory_forbidden` | 400 | 含敏感信息（密码/密钥等） |
| `invalid_memory_content` | 422 | 内容为空 |
| `project_not_found` | 404 | 项目不存在 |
| `project_forbidden` | 403 | 无项目访问权限 |
| `invalid_memory_scope` | 400 | scope/project_id 组合非法 |

### 7.3 前端对接建议

1. **冲突处理（关键）**：保存时若失败，提示"记忆已被其他会话更新"，提供"重新加载"按钮（重新 GET 拿最新 `version` 再合并）。当前需靠 `message` 含"updated by another session"判断——**建议后端在响应体暴露 `error_code` 字段**，前端再做精确分支。
2. **超限**：保存超 token 时提示用户精简内容，展示当前 `token_count` 与上限。
3. **敏感拦截**：保存含敏感内容时提示"包含凭据/密钥，无法保存"，不展示被拦截的具体正文。
4. **无权限**：项目记忆接口失败时退回列表。

> 若需要前端按错误码精确分支（而非解析 message），需后端调整 `build_error_envelope`，将 `code`（错误码字符串）与 `details` 写入响应体。这属于平台级改动，建议单独立项。

## 8. 容量与字段说明

| 字段 | 说明 |
|---|---|
| `content` | Markdown 文档正文，前端可编辑 |
| `version` | 乐观锁版本，空状态 0，首次创建后 1，每次更新 +1 |
| `token_count` | 服务端估算 token 数（保守估算，CJK×1.5 + 其他÷4） |
| `source_type` | 最近修改来源，前端只读 |
| `source_message_id` | 对话来源消息 ID，前端一般为 null |
| `created_at` / `updated_at` | ISO 8601 带时区 |

容量上限（服务端强制）：

- 全局记忆：600 tokens
- 项目记忆：1200 tokens
- 超限保存会被拒绝（`memory_content_too_large`）

## 9. 功能开关

记忆功能受配置控制，未启用时所有接口返回错误（`platform_memory_disabled`）。前端可据此决定是否展示记忆入口。当前默认关闭，灰度开启中。前端建议：接口返回该错误时隐藏记忆相关 UI。
