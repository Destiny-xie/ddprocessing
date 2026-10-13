# DeerFlow Harness 架构说明

`packages/harness/deerflow` 是 DeerFlow 后端里可复用的 Agent 运行框架层。它不负责 HTTP 路由，也不关心前端协议；这些属于 `app/gateway`。Harness 负责把一次 run 变成一个可执行的 LangGraph/LangChain Agent 图，并提供模型、工具、Skill、沙箱、记忆、持久化和流式事件等基础能力。

## 和 App 层的边界

- `app/*`：FastAPI Gateway、认证、HTTP/IM 请求适配、前端兼容 API。
- `deerflow/*`：Agent 运行时和能力系统。App 可以导入 Harness，Harness 不应该反向导入 App。

一次浏览器或 IM 消息进入后，App 层先把请求整理成 `input + RunnableConfig`，再调用 Harness 的 agent factory。Harness 后续只看运行态配置、AppConfig、线程状态和工具调用结果。

## 主运行链路

```text
Gateway/Client 请求
  -> app.gateway.services.build_run_config()
  -> runtime.runs.worker.run_agent()
  -> Runtime(context={thread_id, run_id, app_config, ...})
  -> make_lead_agent(RunnableConfig)
  -> create_agent(model, tools, middleware, system_prompt, ThreadState)
  -> agent.astream(...)
  -> StreamBridge / RunJournal / Checkpointer
```

关键点：

- `RunnableConfig.configurable/context` 是本次 run 的临时执行参数，不是 `config.yaml`。
- `ThreadState` 是图状态，保存消息之外的沙箱、上传文件、产物、todo、deferred tool promotion 等。
- Middleware 是 DeerFlow 行为的主要承载点，负责在模型调用前后、工具调用前后改写状态或消息。
- 工具不是直接全量暴露给模型，而是经过配置组、模型能力、Skill allowed-tools、deferred MCP tool 等多层过滤。

## 模块职责

### agents

Agent 图的构建和模型调用前后的行为编排。

- `lead_agent/agent.py`：主 Agent 工厂。根据运行态配置和 agent config 选择模型、工具、Skill、middleware 和 system prompt。
- `lead_agent/prompt.py`：渲染静态 system prompt，拼接 SOUL、Skill 列表、subagent 指南、deferred tool 名单等。
- `middlewares/`：运行时行为层。典型职责包括线程目录、上传文件注入、沙箱生命周期、Skill 激活、摘要、标题、记忆、图片、工具错误处理、循环检测、澄清中断。
- `thread_state.py`：LangGraph 状态 schema 和 reducer，定义哪些状态能跨节点合并。
- `memory/`：用户/Agent 记忆的读取、格式化、异步更新和摘要前 flush。

### runtime

把 Gateway 创建的 run 真正执行起来，并把 LangGraph 事件转成外部可消费的事件流。

- `runs/worker.py`：后台 run 执行器。安装 runtime context，创建 agent，绑定 checkpointer/store，调用 `agent.astream()`，把事件发布到 StreamBridge。
- `runs/manager.py`：run 记录、并发策略、状态和取消控制。
- `stream_bridge/`：把 agent 产生的事件转成 SSE/客户端可读事件。
- `events/` 与 `journal.py`：记录 run 内部事件、token usage、工具审计等。
- `checkpointer/` 与 `store/`：LangGraph 持久化后端。

### tools

把配置文件、内置工具、MCP 工具、ACP 工具、subagent 工具汇总成 LangChain tool 列表。

- `tools.py`：工具总入口。按 tool group、沙箱安全、模型视觉能力、subagent 开关、MCP 缓存和去重规则组装工具。
- `builtins/`：DeerFlow 自带工具，例如 `present_files`、`ask_clarification`、`view_image`、`setup_agent`、`update_agent`、`tool_search`。
- `skill_manage_tool.py`：Skill 自演化相关管理工具。

### skills

把磁盘上的 `SKILL.md` 解析成 Agent 可见的能力说明和工具权限策略。

- `storage/`：Skill 存储入口，支持默认 singleton、显式路径和 request-scoped `app_config`。
- `parser.py` / `types.py`：解析 Skill 元数据、正文、category、allowed-tools 等。
- `tool_policy.py`：根据 Skill 的 `allowed-tools` 过滤工具。只要某个 Skill 显式声明 allowed-tools，就进入显式白名单模式。
- `slash.py`：处理 `/skill-name` 显式激活。

### sandbox

为每个线程提供隔离执行环境，并把文件工具、bash、路径映射统一起来。

- `middleware.py`：在 Agent 运行时建立或延迟建立 sandbox，并把 sandbox_id 写回 ThreadState。
- `tools.py`：沙箱文件/命令工具实现，如 `bash`、`read_file`、`write_file`、`glob`、`grep`。
- `sandbox_provider.py` 与 provider 实现：根据配置选择本地、AIO、远程等沙箱后端。

### models

把 `config.yaml` 中的模型配置转成 LangChain chat model。

- `factory.py`：模型工厂，处理 provider 类、thinking 参数、tracing callback、模型能力。
- `patched_*` / provider 文件：适配不同供应商和协议差异。

### config

Pydantic 配置模型和配置读取逻辑。`AppConfig` 是 Harness 运行的主配置对象；运行态配置不会写在这里，但 `app_config` 可以被 worker 放入 runtime context 供本次 run 使用。

### mcp / community / guardrails / persistence / uploads

- `mcp`：MCP server 连接、缓存、OAuth、工具包装。
- `community`：搜索、抓取、图片搜索等第三方工具适配。
- `guardrails`：工具调用前授权。
- `persistence`：用户、线程、run、feedback、channel connections 等持久化模型和仓储。
- `uploads`：上传文件的安全文件名、路径隔离、列表、删除和 URL/虚拟路径映射。

## 读代码的推荐顺序

1. `app/gateway/services.py::start_run`：看请求如何变成 run。
2. `runtime/runs/worker.py::run_agent`：看 run 如何创建 agent 并流式执行。
3. `agents/lead_agent/agent.py::_make_lead_agent`：看模型、工具、middleware、prompt 怎么组装。
4. `agents/thread_state.py::ThreadState`：看运行中会保存哪些状态。
5. `agents/middlewares/*`：按 middleware 链理解每层如何改写状态。
6. `tools/tools.py::get_available_tools` 和 `skills/tool_policy.py`：看工具可见性和 Skill 权限如何决定。
