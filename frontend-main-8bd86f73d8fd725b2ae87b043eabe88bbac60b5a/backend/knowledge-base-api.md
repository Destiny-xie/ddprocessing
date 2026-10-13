# 个人知识库 — 前端联调接口文档

> 所有接口基于现有平台鉴权与响应信封规范。知识库相关接口统一挂在 **portal** 下，超管治理接口挂在 **knowledge-admin** 下。

## 1. 通用约定

### 1.1 Base URL
```
/api/v1/portal/...
```
另存在 `/v1/portal/...` 别名（不在 OpenAPI 文档中）。下文路径均省略 `/api/v1/portal` 前缀。

### 1.2 鉴权
所有接口需登录。请求头携带：
```
Authorization: Bearer <access_token>
```
- `access_token` 由现有登录接口返回。
- 个人知识库：用户只能访问自己拥有的资源；超管（`super_admin`）可访问全部。
- 全局库浏览：所有登录用户可读；管理仅超管。

### 1.3 响应信封
所有 JSON 响应被统一包装：

**成功**
```json
{ "code": 200, "message": "成功", "status": "success", "data": <业务数据> }
```
**错误**（HTTP 状态码统一为 500，业务错误码在 `data.error_code`）
```json
{
  "code": 500,
  "message": "Knowledge base not found",
  "status": "error",
  "data": { "error_code": "knowledge_base_not_found", "details": {} }
}
```
前端判断成败用 `status === "success"`；区分错误类型用 `data.error_code`。

### 1.4 分页
列表接口（GET）支持两种分页参数（二选一）：
- `pageNumber=1&pageSize=20`（推荐）
- `limit=100&offset=0`（兼容旧版）

分页响应结构：
```json
{ "infoLists": [...], "totalNumber": "123", "pageNumber": 1, "pageSize": 20 }
```
> `totalNumber` 为字符串。

### 1.5 HTTP 方法
仅使用 `GET`（查询）和 `POST`（创建/动作）。查询参数走 query string，动作参数走 JSON body。

### 1.6 文件类型
PDF / DOCX / XLSX / JPG / JPEG / PNG / WebP。单文件上限默认 100MB。

---

## 2. 知识库与目录

### 2.1 知识库列表
`GET /knowledge-base/list`

| 参数 | 位置 | 说明 |
|---|---|---|
| include_archived | query | 是否含已归档，默认 false |
| pageNumber / pageSize | query | 分页 |

`data`：
```json
{ "infoLists": [KnowledgeBaseRead], "totalNumber": "1", "pageNumber": 1, "pageSize": 20 }
```

### 2.2 知识库详情
`GET /knowledge-base/detail?knowledge_base_id=<uuid>`

`data`: `KnowledgeBaseRead`

### 2.3 创建知识库
`POST /knowledge-base/create`
```json
{ "name": "我的资料库", "description": "可选", "scope": "personal" }
```
> `scope` 默认 `personal`；普通用户只能创建 `personal`。

`data`: `KnowledgeBaseRead`

**KnowledgeBaseRead**
```json
{
  "id": "uuid", "owner_user_id": "uuid", "name": "我的资料库",
  "description": null, "scope": "personal", "status": "active",
  "archived_at": null, "created_at": "...", "updated_at": "..."
}
```

### 2.4 更新知识库
`POST /knowledge-base/update`
```json
{ "knowledge_base_id": "uuid", "name": "新名称", "description": "新描述" }
```
`name`/`description` 可选。

### 2.5 归档知识库
`POST /knowledge-base/archive`
```json
{ "knowledge_base_id": "uuid" }
```
软归档（`status`→`archived`）。

### 2.6 目录（Folder）
| 接口 | 方法 | Body / Query |
|---|---|---|
| 目录列表 | GET | `/knowledge-folder/list?knowledge_base_id=<uuid>&parent_folder_id=<uuid|null>&recursive=false&include_archived=false` |
| 创建目录 | POST | `/knowledge-folder/create` `{knowledge_base_id, parent_folder_id?, name, sort_order}` |
| 更新目录 | POST | `/knowledge-folder/update` `{folder_id, parent_folder_id?, name?, sort_order?}` |
| 归档目录 | POST | `/knowledge-folder/archive` `{folder_id}` |
| 删除目录 | POST | `/knowledge-folder/delete` `{folder_id}` |

- `parent_folder_id` 为空表示根目录。
- 目录可多层嵌套；移动时会检测环路（`knowledge_folder_invalid_parent`）。

**KnowledgeFolderRead**
```json
{
  "id": "uuid", "knowledge_base_id": "uuid", "parent_folder_id": null,
  "name": "子目录", "sort_order": 0, "status": "active",
  "archived_at": null, "created_at": "...", "updated_at": "..."
}
```

---

## 3. 文档上传与生命周期

### 3.1 上传流程（两步式，直传对象存储）
```
1. POST /knowledge-document/create-upload-url  → 拿到 presigned PUT URL
2. 前端直接 PUT 文件到该 URL（不经过后端）
3. POST /knowledge-document/confirm-upload     → 后端校验、计算 sha256、创建摄取任务
```

#### 3.1.1 申请上传地址
`POST /knowledge-document/create-upload-url`
```json
{
  "knowledge_base_id": "uuid",
  "folder_id": "uuid 或 null",
  "original_name": "report.pdf",
  "content_type": "application/pdf",
  "size_bytes": 12345
}
```
`data`：
```json
{
  "document": KnowledgeDocumentRead,
  "version": KnowledgeDocumentVersionRead,
  "upload_url": "https://minio.../...?X-Amz-...",
  "expires_in_seconds": 900,
  "method": "PUT",
  "headers": { "Content-Type": "application/pdf" }
}
```
- 前端用 `PUT`（不是 POST）上传，带上 `headers`。
- 此刻文档 `status="active"`，版本 `status="pending_upload"`。

#### 3.1.2 确认上传
`POST /knowledge-document/confirm-upload`
```json
{ "document_id": "uuid", "sha256": "可选，前端算则校验", "size_bytes": 12345, "content_type": "application/pdf" }
```
- 后端会下载对象校验 magic bytes、计算 sha256、创建摄取任务并异步触发解析。
- `data`: `KnowledgeDocumentRead`（此时 `active_version_id` 仍可能为空，等摄取完成后才有）。

> 摄取是异步的，前端需轮询 `status` 接口直到 `job.status` 为 `ready` 或 `failed`。

### 3.2 文档列表
`GET /knowledge-document/list?knowledge_base_id=<uuid>&folder_id=<uuid|null>&recursive=false&include_archived=false&pageNumber=1&pageSize=20`

`data`: `{ infoLists: [KnowledgeDocumentListItemRead], totalNumber, pageNumber, pageSize }`

**KnowledgeDocumentRead**
```json
{
  "id": "uuid", "knowledge_base_id": "uuid", "folder_id": null,
  "owner_user_id": "uuid", "name": "report.pdf", "file_type": "pdf",
  "active_version_id": "uuid 或 null", "status": "active",
  "archived_at": null, "created_at": "...", "updated_at": "..."
}
```
`file_type`: `pdf` / `docx` / `xlsx` / `image`

每个列表项额外包含 `ingestion`，用于列表中的解析进度条：
```json
{
  "ingestion": {
    "status": "parsing", "stage": "parsing", "progress": 35,
    "error_code": null, "error_message": null
  }
}
```
`ingestion` 为 `null` 表示尚未创建解析任务。前端可每 2~3 秒刷新此列表接口，
在 `progress`（0–100）上绘制进度条；`status` 为 `ready`、`failed` 或 `cancelled` 时停止轮询。

### 3.3 文档详情
`GET /knowledge-document/detail?document_id=<uuid>`

`data`：
```json
{ "document": KnowledgeDocumentRead, "active_version": KnowledgeDocumentVersionRead | null }
```

**KnowledgeDocumentVersionRead**
```json
{
  "id": "uuid", "document_id": "uuid", "version": 1,
  "bucket": "...", "object_key": "...", "original_name": "report.pdf",
  "content_type": "application/pdf", "size_bytes": 12345, "sha256": "...",
  "file_type": "pdf", "status": "ready",
  "parser_version": "...", "tree_builder_version": "...",
  "chunker_version": "...", "embedding_model_version": "...",
  "error_code": null, "error_message": null,
  "created_at": "...", "updated_at": "..."
}
```
`version.status`: `pending_upload` / `uploaded` / `parsing` / `normalizing` / `tree_built` / `chunked` / `ready` / `failed`

### 3.4 摄取状态（轮询用）
`GET /knowledge-document/status?document_id=<uuid>`

`data`：
```json
{
  "document": KnowledgeDocumentRead,
  "active_version": KnowledgeDocumentVersionRead | null,
  "job": KnowledgeIngestionJobRead | null
}
```
**KnowledgeIngestionJobRead**
```json
{
  "id": "uuid", "document_id": "uuid", "document_version_id": "uuid",
  "status": "ready", "stage": "tree_building", "progress": 100,
  "attempt_count": 1, "max_retries": 3,
  "error_code": null, "error_message": null,
  "created_at": "...", "updated_at": "..."
}
```
`job.status`: `queued` / `parsing` / `normalizing` / `tree_building` / `chunking` / `embedding` / `indexing` / `verifying` / `ready` / `failed` / `cancelled`

前端轮询建议：上传确认后每 2~3s 轮询一次，`job.status === "ready"` 展示可用，`"failed"` 展示 `error_message`。
即使新版本尚未成为 `active_version`，该接口也会返回最新的 `job`，可用于单文档详情页轮询。

### 3.5 文档树
`GET /knowledge-document/tree?document_id=<uuid>`

`data`：
```json
{
  "document": KnowledgeDocumentRead,
  "nodes": [
    {
      "id": "节点id", "parent_id": "父节点id 或 null",
      "node_type": "document | section | leaf",
      "title": "第一章 概述", "level": 1, "sort_order": 0,
      "page_start": 1, "page_end": 3, "sheet_name": null,
      "row_start": null, "row_end": null,
      "summary": "可选摘要", "element_count": 5
    }
  ]
}
```
- `node_type`: `document`(根) / `section`(中间章节) / `leaf`(叶子，承载 chunk)
- 引用定位：PDF/图片用 `page_start/end`，Word 用 `title` 路径（前端可按 `parent_id` 拼接），Excel 用 `sheet_name` + `row_start/end`。

### 3.6 重新处理
`POST /knowledge-document/reprocess`
```json
{ "document_id": "uuid" }
```
`data`: `KnowledgeIngestionJobRead`（重新解析建树分块索引）

### 3.7 归档 / 删除
- 归档：`POST /knowledge-document/archive` `{document_id}` → `KnowledgeDocumentRead`
- 删除：`POST /knowledge-document/delete` `{document_id}` → `{"status":"ok"}`
  - 删除会清理 PostgreSQL、MinIO 原文件与产物、Milvus 向量。

---

## 4. 全局知识库（用户侧）

### 4.1 浏览全局库
`GET /knowledge-global/document/list?pageNumber=1&pageSize=20`

`data`: `{ infoLists: [KnowledgeGlobalDocumentRead], totalNumber, pageNumber, pageSize }`

**KnowledgeGlobalDocumentRead**
```json
{
  "id": "uuid", "knowledge_base_id": "uuid", "knowledge_base_name": "行业规范库",
  "owner_user_id": "uuid", "name": "安全规范.pdf", "file_type": "pdf",
  "active_version_id": "uuid", "status": "active", "created_at": "..."
}
```
> 全局文档为只读；用户不能修改/删除，只能导入到自己的知识库。

### 4.2 导入到个人知识库
`POST /knowledge-global/import`
```json
{
  "personal_kb_id": "uuid",
  "source_document_id": "uuid",
  "mode": "link"   // "link" 引用 | "fork" 副本
}
```
`data`：
```json
{
  "import_id": "uuid 或 null",   // link 模式返回引用id；fork 为 null
  "mode": "link",
  "document_id": "uuid 或 null", // fork 模式返回新生成的个人文档id；link 为 null
  "already_imported": false
}
```
- **link**：瞬时完成，不复制内容；全局文档更新自动同步；删除全局文档会级联取消引用。
- **fork**：深拷贝一份到个人库（重新嵌入索引），独立可编辑；较慢（需等待，可轮询该 `document_id` 的 status）。
- 导入后，该文档参与本人在该个人库下的检索/问答。

**错误码**：`invalid_import_mode`、`invalid_knowledge_base`(目标非个人库)、`invalid_import_source`(源非全局库)、`knowledge_forbidden`(目标库不属于本人)、`knowledge_document_not_ready`(fork 时源文档未就绪)。

### 4.3 取消导入（仅 link）
`POST /knowledge-global/unimport`
```json
{ "personal_kb_id": "uuid", "source_document_id": "uuid" }
```
`data`: `{"status":"ok" | "not_found"}`

### 4.4 我的导入列表
`GET /knowledge-global/import/list?personal_kb_id=<uuid 可选>`

`data`: `{ infoLists: [KnowledgeImportRead], totalNumber, pageNumber, pageSize }`

**KnowledgeImportRead**
```json
{
  "id": "uuid", "user_id": "uuid", "personal_kb_id": "uuid",
  "source_document_id": "uuid", "source_kb_id": "uuid",
  "import_mode": "link", "created_at": "..."
}
```

---

## 5. 检索与问答

### 5.1 检索（仅证据，调试/评测用）
`POST /knowledge-query/search`
```json
{
  "knowledge_base_ids": ["uuid"],   // 个人库id；已导入的全局文档自动包含
  "query": "数据清洗策略是什么",
  "top_k": 10
}
```
`data`：
```json
{
  "query": "...",
  "evidence": [KnowledgeQueryEvidence],
  "trace": [KnowledgeQueryTraceStep]
}
```
**KnowledgeQueryEvidence**
```json
{
  "document_id": "uuid", "document_name": "report.pdf",
  "heading_path": "第一章 / 1.1 背景",   // 标题路径
  "source_type": "text | table | image",
  "page_start": 2, "page_end": 2,        // PDF/图片页码；Word 为 null
  "sheet_name": null, "row_start": null, "row_end": null,  // Excel 行范围
  "snippet": "原文片段...",
  "score": 0.0325
}
```
**KnowledgeQueryTraceStep**（树状检索轨迹，可用于调试展示）
```json
{ "document_id": "uuid", "path": [["第一章 概述"], ["1.1 背景", "1.2 方法"]] }
```

### 5.2 问答（带引用回答）
`POST /knowledge-query/answer`
```json
{ "knowledge_base_ids": ["uuid"], "query": "核心算法是什么", "top_k": 8 }
```
`data`：
```json
{
  "query": "...",
  "answer": "核心算法是...[1]...[2]",
  "citations": [KnowledgeQueryEvidence],
  "trace": [KnowledgeQueryTraceStep]
}
```
- `answer` 中 `[n]` 对应 `citations` 的序号（从 1 开始）。
- 未检索到资料时 `answer="未检索到相关资料，无法回答。"`，`citations=[]`。
- 检索范围 = 所选个人库文档 ∪ 这些库下已 link 导入的全局文档。

### 5.3 反馈
`POST /knowledge-query/feedback`
```json
{ "query": "...", "answer": "...", "feedback": "good", "detail": "可选", "evidence_count": 5 }
```
`data`: `{"status":"ok"}`

---

## 6. 超管后台（knowledge-admin，需 super_admin）

### 6.1 治理
| 接口 | 方法 | 说明 |
|---|---|---|
| `/knowledge-admin/metrics` | GET | 全局计数（知识库/文档/版本/任务数、已索引/未索引 chunk 数） |
| `/knowledge-admin/scan` | GET | 一致性扫描（未索引就绪版本、滞留任务、悬空 active 版本、失败任务数） |
| `/knowledge-admin/reindex` | POST | `{version_id}` 重嵌入+重索引某版本 |
| `/knowledge-admin/purge-jobs` | POST | 清理超龄终态任务 |

### 6.2 全局库管理
| 接口 | 方法 | Body |
|---|---|---|
| `/knowledge-admin/global-base/create` | POST | `{name, description, scope:"global"}` → KnowledgeBaseRead |
| `/knowledge-admin/global-document/create-upload-url` | POST | 同 3.1.1（`knowledge_base_id` 为全局库id） |
| `/knowledge-admin/global-document/confirm-upload` | POST | 同 3.1.2 |
| `/knowledge-admin/global-document/reprocess` | POST | `{document_id}` |
| `/knowledge-admin/global-document/delete` | POST | `{document_id}` |

> 全局文档的上传/解析流程与个人文档完全一致，只是目标库为 `scope=global`。

---

## 7. 常见错误码

| error_code | 含义 | HTTP |
|---|---|---|
| `not_authenticated` | 未登录 | 401 |
| `forbidden` | 无权限（非超管访问超管接口） | 403 |
| `knowledge_forbidden` | 资源不属于本人 | 403 |
| `knowledge_base_not_found` | 知识库不存在 | 404 |
| `knowledge_document_not_found` | 文档不存在 | 404 |
| `knowledge_folder_not_found` | 目录不存在 | 404 |
| `knowledge_file_invalid_extension` | 扩展名不支持 | 400 |
| `knowledge_file_mime_mismatch` | MIME 与扩展名不符 | 400 |
| `knowledge_file_signature_mismatch` | 文件签名不符 | 400 |
| `knowledge_file_too_large` | 超大小/页数/工作表上限 | 413 |
| `knowledge_file_hash_mismatch` | 声明 sha256 与实际不符 | 400 |
| `knowledge_file_object_missing` | 上传对象在存储中不存在 | 400 |
| `invalid_document_status` | 文档状态不允许该操作 | 400 |
| `knowledge_folder_invalid_parent` | 目录移动会成环/自引用 | 400 |
| `invalid_import_mode` | 导入模式非 link/fork | 400 |
| `invalid_import_source` | 导入源不是全局库文档 | 400 |
| `parser_not_implemented` | 该文件类型暂无解析器 | 501 |
| `tree_validation_failed` | 文档树校验失败 | 500 |
| `paddleocr_not_configured` / `paddleocr_job_failed` | PaddleOCR 未配置/失败 | 503/502 |
| `embedding_not_configured` / `embedding_request_failed` | 嵌入未配置/请求失败 | 503/502 |
| `vector_store_not_configured` | Milvus 未配置 | 503 |
| `storage_not_configured` | 对象存储未配置 | 503 |

> 所有错误响应 HTTP 状态码统一为 500（项目信封规范），业务错误码以 `data.error_code` 为准。

---

## 8. 典型联调流程

### 8.1 上传并问答
1. `POST /knowledge-base/create` 建库 → 得 `kb_id`
2. `POST /knowledge-document/create-upload-url` → 得 `upload_url` + `document_id`
3. 前端 `PUT` 文件到 `upload_url`
4. `POST /knowledge-document/confirm-upload` `{document_id}` → 触发解析
5. 轮询 `GET /knowledge-document/status?document_id=` 直到 `job.status=="ready"`
6. `GET /knowledge-document/tree?document_id=` 展示目录树
7. `POST /knowledge-query/answer` `{knowledge_base_ids:[kb_id], query}` → 展示带引用回答

### 8.2 使用全局库
1. `GET /knowledge-global/document/list` 浏览全局库
2. `POST /knowledge-global/import` `{personal_kb_id, source_document_id, mode:"link"|"fork"}`
3. link 模式即时可检索；fork 模式轮询 `document_id` 的 status 至 ready
4. 之后 `POST /knowledge-query/answer` 检索时自动包含已导入全局文档

### 8.3 超管发布全局资料
1. `POST /knowledge-admin/global-base/create` `{name, scope:"global"}` → 得全局 `kb_id`
2. `POST /knowledge-admin/global-document/create-upload-url` → 上传 → `confirm-upload`
3. 轮询状态至 ready
4. 用户即可在 `/knowledge-global/document/list` 看到并导入
