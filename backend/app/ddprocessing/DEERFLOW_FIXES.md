# Deer-Flow 框架修复记录

> 提取自 COMPLETION_REPORT.md（2026-05-29），仅包含与 deer-flow 框架集成相关的问题修复。

---

## 1. Tracing 回调缺失

**问题**：`make_ddprocessing_agent` 缺少 `build_tracing_callbacks()` 注入，对比 `make_lead_agent` 发现遗漏。LangSmith/Langfuse 追踪不会生效。

**修复**：
- 在 metadata 注入后、工具加载前添加 tracing callback 注入
- 使用 `deerflow.tracing.build_tracing_callbacks()` 统一入口
- 与 `make_lead_agent` 保持一致的注入时机和格式

**涉及文件**：`agents/mineral_agent/agent.py`

---

## 2. 前端 Agent 选择问题——DDProcessing Agent 未被调用

**现象**：`make dev` 启动后，前端 Web UI 始终调用 `lead_agent`，DDProcessing 的专属 prompt/state/middleware/skills 全部未生效。Agent 自我介绍为"DeerFlow 2.0 超级智能体"而非"矿产数据处理专家"。

**根因排查（逐层深入）**：

| 排查步骤 | 发现 | 结论 |
|---------|------|------|
| 1. 检查 `langgraph.json` | `ddprocessing_agent` graph 已注册 | graph 层正常 |
| 2. 检查前端 Network | 请求的 assistant_id 是 `lead_agent` | **前端没在调用 DDProcessing** |
| 3. 搜索前端源码 | `hooks.ts:238` 硬编码 `assistantId: "lead_agent"` | 前端永远只用 lead_agent |
| 4. 修改为 `"ddprocessing_agent"` 后报错 | "All your agents disappeared" | **assistants API 没有 DDProcessing 条目** |
| 5. 检查 `assistants_compat.py` | `_list_assistants()` 只返回 lead_agent + custom agents | DDProcessing 不在列表中 |
| 6. 加上 DDProcessing 后仍报错 | "Agent directory not found: users/{真实uuid}/agents/ddprocessing-agent" | **deer-flow 要求每个 assistant 都有对应的 agent 目录（含 config.yaml）** |
| 7. 目录创建到 `default` 用户下 | 仍然报错 | **deer-flow 使用 auth 中间件返回的真实用户 ID（uuid），不是 "default"** |

**根因**：deer-flow 的 Agent 选择机制有三层校验：
1. `assistants_compat.py::_list_assistants()` 返回的 assistant 列表（前端通过 `assistants.search()` 获取）
2. 前端 `hooks.ts` 中硬编码的 `assistantId`
3. deer-flow 中间件链在运行时根据 `agent_name` 查找 agent 目录（`resolve_agent_dir()`），目录不存在时报 `FileNotFoundError`

**修复**：

1. **修改 `assistants_compat.py`**：在 `_list_assistants()` 中新增 DDProcessing assistant 条目，`assistant_id="ddprocessing_agent"`，`graph_id="ddprocessing_agent"`

2. **修改 `hooks.ts`**：将硬编码的 `assistantId` 从 `"lead_agent"` 改为 `"ddprocessing_agent"`

3. **创建 Agent 配置目录**（关键）：deer-flow 运行时会在多个中间件中调用 `resolve_agent_dir(agent_name)`，agent_name 由 `assistant_id` 推导（下划线转连字符：`ddprocessing_agent` → `ddprocessing-agent`）。需要为**真实用户 ID**（非 `default`）创建两个目录：
   - `.deer-flow/users/{真实uuid}/agents/DDProcessing/` ← config.yaml + SOUL.md
   - `.deer-flow/users/{真实uuid}/agents/ddprocessing-agent/` ← 同上

4. **保留 `langgraph.json` 中两个 graph**：`ddprocessing_agent`（矿产专家）+ `lead_agent`（通用回退）

**涉及修改的文件**：
- `backend/app/gateway/routers/assistants_compat.py` — 新增 DDProcessing assistant
- `frontend/src/core/threads/hooks.ts` — 修改 assistantId
- `backend/.deer-flow/users/{user_id}/agents/DDProcessing/config.yaml` — Agent 配置
- `backend/.deer-flow/users/{user_id}/agents/DDProcessing/SOUL.md` — Agent 个性
- `backend/.deer-flow/users/{user_id}/agents/ddprocessing-agent/config.yaml` — 连字符别名
- `backend/.deer-flow/users/{user_id}/agents/ddprocessing-agent/SOUL.md` — 同上

**架构认知纠正**：
- deer-flow 的 Agent 选择**不是**通过在 `langgraph.json` 注册多个 graph 实现的
- 前端始终使用硬编码的单一 `assistantId`；新建对话时，`agent_name` 通过 URL 路径 `/workspace/agents/{name}/chats/...` 或运行时上下文传递
- 自定义 Agent 必须在 `.deer-flow/users/{user_id}/agents/{name}/` 下同时有 `config.yaml` 和 `SOUL.md`，否则中间件链中的 `load_agent_config()` 会报错
- `assistants_compat.py` 是 LangGraph SDK `assistants.search()` 的数据源，不在其中的 assistant 前端无法发现

---

### 2.1 补充修复：`services.py:resolve_agent_factory()` 硬编码路由

**现象**：修复上述问题后，`assistants_compat.py` 正确注册了 `ddprocessing_agent`，`langgraph.json` 也正确注册了 `ddprocessing_agent` graph，但运行时日志始终显示 `deerflow.agents.lead_agent.agent - Create Agent(ddprocessing-agent)`，而非 `app.ddprocessing.agents.mineral_agent.agent - Create DDProcessing Agent`。`BoundaryGuardMiddleware` 完全不生效。

**根因**：`backend/app/gateway/services.py:174-185` 中的 `resolve_agent_factory()` **硬编码返回 `make_lead_agent`**，无视 `assistant_id` 参数：

```python
def resolve_agent_factory(assistant_id: str | None):
    """...All assistant_id values therefore map to the same factory..."""
    from deerflow.agents.lead_agent.agent import make_lead_agent
    return make_lead_agent  # ← 永远返回 lead_agent，不管 assistant_id 是什么
```

这是框架的设计意图：所有自定义 agent 都通过 `agent_name` + `agent_config` 在 lead_agent 内部做差异化（加载不同的 SOUL.md、prompt、tool_groups），而不是作为独立 graph 运行。但 DDProcessing Agent 有自己的 prompt、state、middleware 链和 tool groups，必须作为独立 graph 运行。

**修复**：

```python
def resolve_agent_factory(assistant_id: str | None):
    if assistant_id == "ddprocessing_agent":
        from app.ddprocessing.agents.mineral_agent.agent import make_ddprocessing_agent
        return make_ddprocessing_agent
    from deerflow.agents.lead_agent.agent import make_lead_agent
    return make_lead_agent
```

同时修复 `assistants_compat.py` 中 `/{assistant_id}/graph` 和 `/{assistant_id}/schemas` 两个端点硬编码返回 `"graph_id": "lead_agent"` 的问题，改为根据 `assistant_id` 返回正确的 `graph_id`。

**影响**：此前所有自定义功能（BoundaryGuardMiddleware、DDProcessing 专属 prompt、ConfirmationMiddleware）实际上从未运行——Agent 一直是 lead_agent，只是通过 `agent_config.tool_groups: [ddprocessing, file:read]` 加载了 DDProcessing 工具。这解释了为何 Agent 能使用 DDProcessing 工具，却没有边界守卫和确认机制。

**涉及文件**：
- `backend/app/gateway/services.py` — `resolve_agent_factory()` 增加条件路由
- `backend/app/gateway/routers/assistants_compat.py` — `/graph` 和 `/schemas` 端点返回正确 graph_id，跳过显式注册 agent 的重复条目

---

## 3. Skills 未被 Agent 加载

**现象**：Agent 在对话中直接调用 `run_wallrock_analysis` 等工具，没有先通过 `read_file` 加载对应的 SKILL.md。Agent 的思考过程中没有出现 Skill 相关的加载步骤。

**根因**：`prompt.py` 中调用 `get_skills_prompt_section()` 时未传入 `app_config` 参数。该函数签名 `get_skills_prompt_section(available_skills, *, app_config=None)`，无 `app_config` 时无法解析 skills 路径（`skills.path` 和 `skills.container_path`），返回空字符串，导致 `<skill_system>` XML 块没有出现在 system prompt 中。Agent 根本不知道有 Skills 可用。

**验证方法**：
```python
prompt = build_system_prompt()  # 不传 app_config
"<skill_system>" in prompt      # → False（修复前）
prompt = build_system_prompt(app_config=get_app_config())
"<skill_system>" in prompt      # → True（修复后）
```

**修复**：
1. `prompt.py`：`build_system_prompt()` 新增 `app_config` 参数
2. `prompt.py`：`get_skills_prompt_section()` 调用时传入 `app_config=app_config`
3. `agent.py`：`build_system_prompt()` 调用时传入 `app_config=app_config`

**涉及文件**：`agents/mineral_agent/prompt.py`、`agents/mineral_agent/agent.py`

**注意要点**：
- `get_skills_prompt_section()` 是 deer-flow 框架函数，复用框架的 Skills 后台线程缓存机制
- 该函数需要 `app_config` 来解析 `skills.path`（默认 `<project_root>/skills/`）和 `skills.container_path`（默认 `/mnt/skills`）
- 传入 `app_config` 后，框架自动扫描 `skills/custom/ddprocessing/` 下的 5 个 SKILL.md，生成 `<skill_system>` → `<available_skills>` XML 块注入 system prompt
- Agent 采用 Progressive Loading 模式：先看到 name + description 摘要，匹配场景时通过 `read_file` 按需加载完整 SKILL.md 内容

---

## 4. Agent 跳过 SKILL.md 直接调用工具（信息泄漏问题）

**现象**：修复 Skills 加载后，`<skill_system>` XML 块已正确注入 System Prompt，但 Agent 仍然经常跳过 `read_file` 加载 SKILL.md 这一步，直接调用业务工具。

**根因分析**：两层信息泄漏导致 Agent "自认为懂了，不需要读 SOP"。

**第一层：SKILL.md 的 `description` 过于详尽**。原 description 对 Skill 的功能描述和触发场景写得非常完整，Agent 读完 description 就知道这个 Skill 是做什么的、什么时候触发。

**第二层：`@tool` 装饰函数的 docstring 过于全面**。以 `run_mineralization` 为例，原 docstring 包含了完整执行链路、工具选择策略和硬性输出约束，Agent 读完 tool 列表就已经获得了所有必要信息。

**信息流对比**：

```
原架构（信息过载）：
  System Prompt 中的 skill description（功能概述+触发条件+使用提示）
      + Tool list（详细 docstring：链路+策略+约束）
          → Agent 已有足够上下文
              → 跳过 SKILL.md，直接调工具

优化后（信息分层）：
  System Prompt 中的 skill description（仅触发条件 + 强制 read_file 指令 + 风险提示）
      + Tool list（简化的 docstring，仅声明功能）
          → Agent 匹配了 skill，但 tool 信息不足以完成任务
              → 被迫 read_file 读取完整 SKILL.md
                  → 按 SOP 逐步执行
```

**修复方案**：

**方案1 — SKILL.md description 改造**：将 5 个 SKILL.md 的 description 从"功能概述"改为"触发条件 + 强制 read_file 指令 + 不读的风险提示"。

修改示例（mineralization skill）：

```yaml
# 改前
description: >-
  矿化段识别与规则调优。当用户要求识别疑似矿化段、对比保守/宽松规则、
  分析单孔或某段深度的矿化情况，或上传自定义规则时触发此技能。

# 改后
description: >-
  触发条件：用户要求识别疑似矿化段、对比保守/宽松规则、分析单孔矿化情况。
  你必须先 read_file 读取本 SKILL.md 获取粒度选择指南（仅筛选/合并/置信评分/完整流程）、
  参数阈值规范和硬性输出约束（严禁使用"确定矿体""矿体圈定""资源储量"等确定性词汇）。
  不读本文件直接调用工具遗漏硬性约束，可能导致严重合规风险。
```

**方案2 — Tool docstring 精简**：将 33 个 `@tool` 函数的 docstring 从多行详细描述精简为单行功能声明。

修改示例：

```python
# 改前（Agent 看到完整执行链路+选择策略+输出约束，跳过 SKILL.md）
@tool
def run_mineralization(...) -> list[dict]:
    """完整矿化识别流程：品位筛选 → 合并 → 岩性/蚀变/描述加权 → 置信评分 → 质量降级。
    当需要完整结果时使用。如果只需要单步骤分析，请使用对应的独立工具。
    输出约束：只能返回疑似矿化段/疑似异常段/重点复核段，禁止确定矿体结论。
    """

# 改后（Agent 只知道功能名，关键信息只在 SKILL.md，被迫去读）
@tool
def run_mineralization(...) -> list[dict]:
    """执行矿化识别完整流程（含质量降级）。调用前请先阅读 mineralization SKILL.md 获取参数规范和输出约束。"""
```

**关键区分**：
- `@tool` 函数的 docstring 是 LangChain 发送给 LLM 的 tool description，Agent 可见 → 需要精简
- `#` 注释和模块级 docstring 是给开发人员看的，Agent 不可见 → 不做修改

**修改范围**：

| 层级 | 文件 | 修改数量 |
|---|---|---|
| SKILL.md description | 5 个文件 | 5 处 |
| Tool docstring | 6 个文件 | 33 个 tool |
| **合计** | **11 个文件** | **38 处** |

**涉及文件**：
- `skills/custom/ddprocessing/*/SKILL.md`（5 个）
- `backend/app/ddprocessing/tools/*.py`（6 个）

---

### 4.1 方案修正：区分简单场景和复杂场景

**反馈问题**：将所有 skill description 都设为无条件强制 `read_file`，可能导致 Agent 在处理简单查询时也先加载 SKILL.md，徒增一次 API 往返和数百 token 消耗。

**分析**：不同 Skill 的复杂度和风险等级不同，应区别对待：

| Skill | 简单场景示例 | 复杂场景示例 | 合规/安全风险 |
|---|---|---|---|
| data-profile | "有多少钻孔" → `profile_dataset` | 完整数据预处理（多 tool 组合） | 低 |
| quality-check | "检查样长偏差" → `check_sample_length` | 修复操作需 preview→confirmation_id→apply 链路 | 中（修复涉及数据修改） |
| mineralization | — | 任何矿化识别任务 | **高**（"严禁确定矿体结论"是硬性约束） |
| statistics | "按孔号统计行数" → `run_group_count` | 多阈值对比（T006）、围岩分析（T007） | 低 |
| delivery | — | 任何打包操作 | **高**（跳过就绪检查会打包失败） |

**修正方案**：将 skill description 从"无条件强制"改为"条件触发"：
- **低风险 skill（data-profile、statistics）**：简单查询可直接调用工具，多步骤复杂任务提示 read_file
- **中风险 skill（quality-check）**：简单单类检测可直接调用，涉及修复或不确定分级时提示 read_file
- **高风险 skill（mineralization、delivery）**：继续强制 read_file

**最终原则**：

```
有硬性约束（合规风险）或严格依赖链 → 始终建议 read_file
纯查询/计算、无副作用             → Agent 自行判断，简单直接调 tool，复杂先读 SOP
```

---

## 5. Agent 找不到 read_file 工具 & 无法读取上传文件路径

### 5.1 read_file 工具始终不可用

**现象**：Agent 在思考中说 "read_file tool is not available"，无法读取 SKILL.md 和上传的 CSV 文件。

**排查过程**（八层逐步深入）：

| 层级 | 怀疑点 | 结果 |
|------|--------|------|
| 1 | SKILL.md 的 `allowed-tools` 白名单拦截 | 给 5 个 SKILL.md 加了 `read_file`，无效 |
| 2 | DDProcessing Agent 未调用 `filter_tools_by_skill_allowed_tools` | 确认 DDProcessing agent 确实没有调用此函数（只有 lead_agent 调用），SKILL.md 的 `allowed-tools` 对 DDProcessing Agent 完全不起作用 |
| 3 | `groups=["ddprocessing"]` 不包含 `read_file` | `read_file` 属于 `file:read` 组而非 `ddprocessing` 组。修改 `groups` 为 `["ddprocessing", "file:read"]` |
| 4 | 工具加载确认 | `get_available_tools(groups=["ddprocessing", "file:read"])` 返回 40 个工具，包含 `read_file` |
| 5 | Agent 配置文件未同步 | `.deer-flow/users/{user_id}/agents/DDProcessing/config.yaml` 和 `ddprocessing-agent/config.yaml` 中的 `tool_groups` 只有 `ddprocessing`，同步加上 `file:read` |
| 6 | Python 缓存 | 清理了 `__pycache__` 目录 |
| 7 | 框架 API 变更 | `build_lead_runtime_middlewares()` 新增了必填的 `app_config` 参数，但 `_build_middlewares()` 未传入 |
| 8 | System Prompt 未提及 `read_file` | 旧的 `<domain_tools>` 只列出了 DDProcessing 业务工具，未提及 `read_file`。LLM 面对 40 个 function definitions 时没有仔细扫描，而是凭 Prompt 中的工具列表推断可用工具 |

**根因总结**：

```
问题层层叠加:
  1. groups 不含 file:read        → read_file 不在工具列表中
  2. agent config YAML 未同步      → 框架层面可能再次过滤
  3. __pycache__ 缓存旧代码         → 修改未生效
  4. build_lead_runtime_middlewares → 缺少 app_config 参数
  5. System Prompt 未提及 read_file → LLM 凭 prompt 推断，产生幻觉
```

**涉及修改的文件**：
- `agents/mineral_agent/agent.py`：`groups=["ddprocessing", "file:read"]`，`app_config=app_config`
- `agents/mineral_agent/prompt.py`：`<domain_tools>` 和 `<role>` 显式列出 `read_file`
- `.deer-flow/users/{user_id}/agents/DDProcessing/config.yaml`：`tool_groups` 加 `file:read`
- `.deer-flow/users/{user_id}/agents/ddprocessing-agent/config.yaml`：同上
- `.deer-flow/users/default/agents/DDProcessing/config.yaml`：同上

---

### 5.2 Agent 传入的虚拟路径无法被 DDProcessing 工具识别

**现象**：Agent 通过 `read_file("/mnt/user-data/uploads/merged_test_data.csv")` 成功读取了文件内容，但将同一路径传给 `profile_dataset(dataset_id="/mnt/user-data/uploads/merged_test_data.csv")` 时报 `FileNotFoundError`。

**根因分析**：

sandbox 工具和 DDProcessing 工具对路径的处理不同：

```
read_file 工具 (sandbox):
  虚拟路径 → ensure_sandbox_initialized()
          → replace_virtual_path()  // 用 thread_data 翻译虚拟路径
          → /mnt/user-data/uploads/ → .deer-flow/users/{uid}/threads/{tid}/user-data/uploads/
          → sandbox.read_file(真实路径) ✅

DDProcessing 工具 (dataset_repository):
  虚拟路径 → _resolve_path()
          → pathlib.Path("/mnt/user-data/uploads/merged_test_data.csv")
          → .exists() → False  // Windows 上 /mnt/user-data/ 不是真实文件系统路径 ❌
```

sandbox 的路径映射机制：`LocalSandboxProvider._build_thread_path_mappings()` 为每个线程创建 `PathMapping`，将虚拟路径 `/mnt/user-data/uploads/` 映射到真实路径。但 DDProcessing 工具的 `dataset_repository._resolve_path()` 直接使用 `pathlib.Path` 访问文件系统，不经过 sandbox 路径翻译。

**修复**：在 `_resolve_path()` 中增加对 sandbox 虚拟路径的兜底处理——当 `pathlib.Path` 直接访问和 `/mnt/user-data/uploads/` 前缀拼接都失败后，提取文件名并在 `.deer-flow/users/*/threads/*/user-data/uploads/` 目录树中搜索，找到文件后返回真实路径。

新增辅助函数：
```python
def _find_in_user_uploads(filename: str) -> pathlib.Path | None:
    base = pathlib.Path(".deer-flow/users")
    if not base.exists():
        return None
    for uploads_dir in base.glob("*/threads/*/user-data/uploads/"):
        candidate = uploads_dir / filename
        if candidate.exists():
            return candidate
    return None
```

**涉及文件**：`repositories/dataset_repository.py`

**注意**：此方案通过文件系统搜索而非 sandbox API 来解析路径，避免了对 `thread_data` 的依赖（`_resolve_path` 是静态函数，无法获取线程上下文）。如果未来用户数量增长导致搜索开销增大，可改为直接使用 sandbox path_mappings 进行翻译。

---

## 6. 运行时 Bug 修复

### 6.1 `before_agent` 参数命名导致 LangGraph 依赖注入失败

**现象**：`BoundaryGuardMiddleware.before_agent() missing 1 required positional argument: '_runtime'`，Agent 无法启动。

**根因**：LangGraph 的 `RunnableCallable` 通过**参数名匹配**来注入 `runtime`——它在 `KWARGS_CONFIG_KEYS` 中查找参数名 `"runtime"`，然后调用 `params.get("runtime")` 检查函数是否接受此参数。

`BoundaryGuardMiddleware.before_agent` 将第二个参数命名为 `_runtime`（前缀下划线）：

```python
# 改前（命名不匹配 → LangGraph 无法识别 → runtime 未注入 → 缺少位置参数）
def before_agent(self, state: dict, _runtime: Runtime) -> dict | None:
```

`_runtime` 不匹配 LangGraph 查找的 `"runtime"` 键名 → `RunnableCallable` 跳过 runtime 注入 → 函数调用时只有 `state` 被传入 → 第二个位置参数缺失 → `TypeError`。

注：`AgentMiddleware` 基类的签名是 `before_agent(self, state, runtime)`，但 `@override` 装饰器只检查方法名和父类对应关系，不校验参数名。下划线前缀是 Python 中"未使用参数"的惯例写法，在此处适得其反。

**修复**：重命名 `_runtime` → `runtime`：

```python
# 改后
def before_agent(self, state: dict, runtime: Runtime) -> dict | None:
```

**涉及文件**：`agents/mineral_agent/middlewares/boundary_guard.py:242`

**教训**：在 LangGraph 中间件中覆写 hook 方法时，参数名必须与 `KWARGS_CONFIG_KEYS` 中定义的名称**完全一致**。该列表包括：`config`、`writer`、`store`、`previous`、`runtime`。使用 `_` 前缀或任何其他变体都会导致依赖注入静默失败。

---

### 6.2 `awrap_tool_call` 协程未 await 导致消息类型错误

**现象**：修复 6.1 后，Agent 可以启动并接收对话，但在执行工具调用时报错：`Unsupported message type: <class 'coroutine'>`。错误发生在 `tools` 节点 → `add_messages` 合并 messages 时 → `convert_to_messages` 发现一个协程对象（而非 `ToolMessage`）混入了消息列表。

**根因**：`ConfirmationMiddleware.awrap_tool_call` 委托给了同步版本：

```python
# 改前（有 bug 的版本）
def wrap_tool_call(self, request: ToolCallRequest, handler):
    ...
    return handler(request)       # handler 是同步的 → 直接返回结果 ✅

async def awrap_tool_call(self, request: ToolCallRequest, handler):
    return self.wrap_tool_call(request, handler)
    #     ↑ 调用了 sync 版本 → handler(request) 未 await → 返回协程对象 ❌
```

- 在异步执行路径（`agent.astream`）中，LangGraph 调用 `awrap_tool_call`
- `awrap_tool_call` 将**异步** `handler` 传给同步的 `wrap_tool_call`
- `wrap_tool_call` 调用 `handler(request)` 时，由于 `handler` 是异步函数，它返回的是一个协程对象（coroutine），而不是 `ToolMessage`
- 该协程对象被当作工具结果返回，最终进入消息流，在 `convert_to_messages` 时触发错误

正确模式参考 `SandboxAuditMiddleware`：sync 和 async 版本应独立实现，sync 直接调用 handler，async 需 `await handler(request)`。

**修复**：提取共享的 `_validate_confirmation()` 验证逻辑，sync 和 async 路径各自独立实现：

```python
# 改后
def _validate_confirmation(self, request: ToolCallRequest) -> ToolMessage | None:
    """共享验证逻辑；未通过时返回错误 ToolMessage，通过时返回 None。"""
    ...

def wrap_tool_call(self, request: ToolCallRequest, handler):
    error = self._validate_confirmation(request)
    if error is not None:
        return error
    return handler(request)        # sync handler → 直接返回

async def awrap_tool_call(self, request: ToolCallRequest, handler):
    error = self._validate_confirmation(request)
    if error is not None:
        return error
    return await handler(request)  # async handler → await ✅
```

**涉及文件**：`agents/mineral_agent/middlewares/confirmation.py:31-58`

**教训**：永远不要在中间件的 async hook 方法中将异步 `handler` 直接委托给同步版本。LangGraph 在执行 async graph 时，`handler` 是一个返回 awaitable 的可调用对象——直接调用它（不 await）会返回一个协程，该协程将作为普通对象而非实际结果在消息流中传播。正确做法是像 `SandboxAuditMiddleware` 那样，sync 和 async 路径各自独立实现。

---

## 问题汇总

| 编号 | 问题 | 严重程度 | 涉及文件数 |
|------|------|----------|-----------|
| 1 | Tracing 回调缺失 | 中 | 1 |
| 2 | 前端 Agent 选择 + resolve_agent_factory 硬编码 | **致命** | 8 |
| 3 | Skills 未加载（缺少 app_config） | **致命** | 2 |
| 4 | Agent 跳过 SKILL.md（信息泄漏） | 高 | 11 |
| 5 | read_file 工具不可用 + 虚拟路径无法识别 | 高 | 7 |
| 6 | before_agent 参数命名 + awrap_tool_call 协程未 await | **致命** | 2 |
| 7 | `ThreadState.todos` 与 `PlanningState` 类型冲突 | **致命** | 1 |
| 8 | 中间过程 Agent 文本内容不可见 | 高 | 1 |
| 9 | 末尾冗余思考块 + Todo 列表内容不可见 | 中 | 2 |
| 10 | 服务重启后对话历史加载卡住 | 中 | 1（未修复） |
| 11 | 模型冒充用户问题——Prompt 工程最佳实践 | 高 | 1 |

---

## 11. 模型冒充用户问题——Prompt 工程最佳实践（2026-06-17）

**现象**：Agent 在等待用户确认时，自行生成用户口吻的回复（如"继续推进，标记 S3 完成"），然后据此调用工具继续执行。加入"严禁冒充用户"规则后问题依旧。

**迭代过程**：此问题经历了三轮修复，逐步加深对根因的理解：

### 第一轮："严禁冒充用户"基础规则

在 `<critical_reminders>` 中加入：
```
严禁冒充用户：不要输出"好的"、"继续"、"确认"等用户口吻的文字
```

**结果**：无效。Agent 仍然冒充用户。

### 第二轮：联动 `write_todos` 规则

发现 `write_todos` 规则中说"看到用户说继续/开始等推进指令时直接调用"，模型可能为了满足这条规则而模拟用户指令。加上联动说明：
```
write_todos 不需要等用户确认——但只有真实的用户消息中说"继续"时才能调用，
你自己绝对不能说"继续"然后据此调 write_todos
```

**结果**：仍然无效。Agent 继续生成"继续推进，标记 S3 完成，进入 S4 品位对比"。

### 第三轮（最终）：升级为最高优先级 + 具体反例 + 视觉标记

**根因分析**：前两轮失败的原因——

1. **优先级不够**：反冒充规则只是 `<critical_reminders>` 列表中的普通一条，淹没在其他 10 条规则中
2. **太抽象**：只说"不要冒充用户"，没有给出具体的反例
3. **缺少视觉区分**：模型很难从纯文本中分辨哪条规则的优先级更高
4. **Prompt 中存在矛盾指令**：`write_todos` 规则中的"看到用户说继续...直接调用"与反冒充规则形成认知冲突

**最终修复**：

```xml
<critical_reminders>
- **🚨 严禁冒充用户（最高优先级）**：
  这是你绝对不能违反的规则。以下行为全部禁止：
    ❌ 输出"继续推进，标记 S3 完成，进入 S4"——这是用户在说话，不是你
    ❌ 输出"好的，直接推进修复流程"——"好的"是用户的回复
    ❌ 输出"确认"、"可以"、"行"、"A"、"B"、"C"——这些都是用户的选择
    ❌ 在用户沉默时生成任何形式的用户指令，然后据此调用工具
  正确做法：阶段完成后汇报结果 → 提出下一步选项 → 停止，等待。
  write_todos 规则允许你在收到用户推进指令后直接更新 todo，但绝不允许你
  自己生成"用户推进指令"来触发 write_todos。
```

**关键设计要素**：

| 要素 | 说明 |
|---|---|
| `🚨` 视觉标记 | 用 emoji 在纯文本中制造视觉突出 |
| `（最高优先级）` 明确标注 | 消除模型对规则优先级的歧义 |
| `❌` 具体反例 | 把 Agent 之前犯过的每个错误都列出来作为反例 |
| 正向指令 | 不仅说"不要做什么"，也说"正确做法是..." |
| 关联规则联动 | 明确 write_todos 规则不授权冒充用户 |

**教训**：这是构建 LLM Agent Prompt 时的一个重要经验——

1. **抽象规则 ≠ 有效规则**："不要冒充用户"太抽象。必须给出具体反例（最好是 Agent 之前犯过的真实错误）。
2. **规则的优先级需要显式标注**：在 10+ 条规则的列表中，模型无法自动区分重要性。需要视觉标记（emoji）+ 文本标注（"最高优先级"）。
3. **冲突规则需要联动说明**：当两条指令可能冲突时（这里的"write_todos 看到继续就调"和"不要冒充用户"），必须显式说明它们的正确调用关系。
4. **迭代是必要的**：第一版 Prompt 规则几乎不可能完美，需要在观察到具体的失败模式后持续迭代。

**涉及文件**：`agents/mineral_agent/prompt.py:298-325`

---

## 问题汇总

| 编号 | 问题 | 严重程度 | 涉及文件数 | 状态 |
|------|------|----------|-----------|------|
| 1 | Tracing 回调缺失 | 中 | 1 | ✅ |
| 2 | 前端 Agent 选择 + resolve_agent_factory 硬编码 | **致命** | 8 | ✅ |
| 3 | Skills 未加载（缺少 app_config） | **致命** | 2 | ✅ |
| 4 | Agent 跳过 SKILL.md（信息泄漏） | 高 | 11 | ✅ |
| 5 | read_file 工具不可用 + 虚拟路径无法识别 | 高 | 7 | ✅ |
| 6 | before_agent 参数命名 + awrap_tool_call 协程未 await | **致命** | 2 | ✅ |
| 7 | `ThreadState.todos` 与 `PlanningState` 类型冲突 | **致命** | 1 | ✅ |
| 8 | 中间过程 Agent 文本内容不可见 | 高 | 1 | ✅ |
| 9 | 末尾冗余思考块 + Todo 列表内容不可见 | 中 | 2 | ✅ |
| 10 | 服务重启后对话历史加载卡住 | 中 | 1 | 待修复 |
| 11 | 模型冒充用户问题——Prompt 工程最佳实践 | 高 | 1 | ✅ |

---

## 10. 服务重启后对话历史加载卡住（2026-06-17，待修复）

**现象**：经过多轮对话后重启服务，前端只展示最新一部分对话。页面顶部出现"加载更多"按钮，点击或自动触发后长时间转圈，更早的对话内容加载不出来。

**根因分析**：`frontend/src/core/threads/hooks.ts` 的 `useThreadHistory.loadMessages` 逐个 run 拉取消息。链路：

```
服务重启 → 正在运行的 Run 状态停留在 "running"（无优雅关闭）
→ useThreadHistory 遍历 runs 列表
→ 遇到 stuck run → fetch /api/threads/{tid}/runs/{rid}/messages
→ 接口可能挂起不返回（而非报错）
→ loadingRef.current 锁定
→ "加载更多"永久转圈
```

关键代码（`hooks.ts:680-805`）：`loadMessages` 逐个 run 串行加载，每个 fetch 没有超时机制。如果某个 run 的 messages 接口挂起（非报错），`loadingRef.current` 永久为 `true`，后续触发全部被 `if (loadingRef.current) return` 拦截。

**建议修复方向**：
1. fetch 加 `AbortController` + 15 秒超时
2. 超时或错误后标记该 run 为已加载（跳过），不阻塞后续 run
3. stuck run（状态仍为 running 且无实际消息）直接跳过

**涉及文件**：`frontend/src/core/threads/hooks.ts:680-805`

---

## 7. `ThreadState.todos` 与 `PlanningState` 类型冲突（LangGraph 1.1.9 兼容性）

**现象**：`make dev` 启动后首次对话报错：`Channel 'todos' already exists with a different type`。错误发生在 `StateGraph.__init__` 构建 Agent graph 时。

**根因**：LangGraph 1.1.9 的 `StateGraph` 对 channel 类型冲突做了严格校验。`ThreadState` 和 `PlanningState`（`TodoListMiddleware` 的状态 schema）都定义了 `todos` 字段，但注解不一致：

| 来源 | 类型 | Reducer | OmitFromInput |
|------|------|---------|---------------|
| `ThreadState` | `list \| None` | `merge_todos` | 无 |
| `PlanningState` | `NotRequired[list[Todo]]` | 默认 (last_value_wins) | 有 |

`_resolve_schemas` 合并时：
- StateSchema：`todos` 来自 PlanningState（后处理覆盖）→ `NotRequired[list[Todo]]` + OmitFromInput
- InputSchema：`todos` 来自 ThreadState（PlanningState 的被 OmitFromInput 排除）→ `list \| None` + merge_todos

两个 schema 的 `todos` channel 类型不同 → `StateGraph._add_schema` 报错。

**修复**：使 `ThreadState.todos` 与 `PlanningState.todos` 完全兼容：

```python
# 改前
todos: Annotated[list | None, merge_todos]

# 改后
todos: Annotated[NotRequired[list[Todo]], merge_todos, OmitFromInput]
```

三处对齐：类型 (`NotRequired[list[Todo]]`) + 标记 (`OmitFromInput`) + 自定义 reducer (`merge_todos`)。InputSchema 中 todos 会被 OmitFromInput 排除，避免冲突。

**涉及文件**：`packages/harness/deerflow/agents/thread_state.py:67`

**教训**：在 LangGraph 中自定义 state schema 字段时，如果同名字段已存在于框架提供的 schema（如 `PlanningState.todos`），必须确保注解（类型 + reducer + metadata 标记）完全一致。LangGraph >=1.1.9 对 channel 类型冲突执行严格校验，不兼容的定义会导致 Agent 创建失败。

---

## 8. 前端——Agent 中间过程文本内容不可见（2026-06-04）

**现象**：Agent 在工作流中生成详细回答后调用工具，中间的文字内容在界面上短暂闪现后消失。最终用户只能看到简短的最终回答。

**根因**：`frontend/src/core/messages/utils.ts` 的 `getMessageGroups()` 中，`!hasToolCalls(message)` 条件阻止了包含 tool_calls 的 AI 消息进入 `"assistant"` 气泡分组——这些消息的文本内容只进了 `"assistant:processing"` 组，而该组由 `MessageGroup`（ChainOfThought）渲染，只显示工具调用和推理，不显示 LLM 文本。

```typescript
// 改前：只有无 tool_calls 的消息才渲染为对话气泡
if (hasContent(message) && !hasToolCalls(message)) {
    groups.push({ id: message.id, type: "assistant", messages: [message] });
}
```

**修复**：移除 `!hasToolCalls` 限制（排除 `present_files` 和 `subagent` 两种自有渲染逻辑的特殊工具以避免重复）：

```typescript
// 改后
if (hasContent(message) && !hasPresentFiles(message) && !hasSubagent(message)) {
    groups.push({ id: message.id, type: "assistant", messages: [message] });
}
```

**关键细节**：assistant 气泡必须在 `assistant:processing` 组**之前**推入 groups 数组，否则后续的 tool 消息无法通过 `lastOpenGroup()` 找到开放的 processing 组挂载。

**涉及文件**：`frontend/src/core/messages/utils.ts:92-130`

---

## 9. 前端——末尾冗余思考块 + Todo 列表内容可见性（2026-06-04）

### 9.1 末尾冗余思考块

**现象**：修复中间内容可见性后，Agent 回答末尾出现一个冗余的"思考"折叠块——其内容与对话气泡中的文字重复。

**根因**：消息同时包含推理（reasoning_content）和文字（content）但无 tool_calls 时，推理进入了 processing 组（仅因为有 reasoning）渲染为独立的"思考"卡片，文字进入了 assistant 气泡。推理内容与文字是同一结论的两种表述，视觉冗余。

**修复**：在 processing 组判断中增加条件——纯 reasoning（无 content）才展示思考卡片；有文字内容时 reasoning 不单独渲染：

```typescript
// 改前：有 reasoning 或 tool_calls 就进 processing 组
if (hasReasoning(message) || hasToolCalls(message)) {

// 改后：tool_calls 始终进 processing；reasoning 只在无文字时进
if (hasToolCalls(message) || (hasReasoning(message) && !hasContent(message))) {
```

各场景效果：

| 场景 | 进气泡？ | 进思考卡片？ |
|---|---|---|
| 中间：内容 + tool_calls + 推理 | ✅ 文字可见 | ✅ 工具链 + 推理 |
| 末尾：内容 + 无 tool_calls + 推理 | ✅ 文字可见 | ❌ 冗余思考被去掉 |
| 纯推理：无内容 + tool_calls + 推理 | ❌ 无文字 | ✅ 推理可见 |

**涉及文件**：`frontend/src/core/messages/utils.ts:116`

### 9.2 Todo 列表内容不可见

**现象**：思考链中看到 `write_todos` 工具调用标签"更新 To-do 列表"，但看不到具体的 todo 项内容。

**根因**：`message-group.tsx` 的 `ToolCall` 组件对 `write_todos` 只渲染了固定标签，未解析 `args.todos`。

**修复**：解析 `args.todos` 数组，为每个 todo 项渲染带状态图标的子项列表：

- `completed` → 绿色 `CheckCircle2Icon` + 删除线
- `in_progress` → 蓝色 `CircleDotIcon`
- `pending` → 灰色 `CircleIcon`

使用现有组件 `ChainOfThoughtSearchResults` / `ChainOfThoughtSearchResult` 渲染，与文件路径、搜索结果等保持统一风格。

**涉及文件**：`frontend/src/components/workspace/messages/message-group.tsx:668-696`

---

## 问题汇总

| 编号 | 问题 | 严重程度 | 涉及文件数 |
|------|------|----------|-----------|
| 1 | Tracing 回调缺失 | 中 | 1 |
| 2 | 前端 Agent 选择 + resolve_agent_factory 硬编码 | **致命** | 8 |
| 3 | Skills 未加载（缺少 app_config） | **致命** | 2 |
| 4 | Agent 跳过 SKILL.md（信息泄漏） | 高 | 11 |
| 5 | read_file 工具不可用 + 虚拟路径无法识别 | 高 | 7 |
| 6 | before_agent 参数命名 + awrap_tool_call 协程未 await | **致命** | 2 |
| 7 | `ThreadState.todos` 与 `PlanningState` 类型冲突 | **致命** | 1 |
| 8 | 中间过程 Agent 文本内容不可见 | 高 | 1 |
| 9 | 末尾冗余思考块 + Todo 列表内容不可见 | 中 | 2 |