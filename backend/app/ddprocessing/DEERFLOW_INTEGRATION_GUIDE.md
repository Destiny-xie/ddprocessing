# Deer-Flow 自定义 Agent 接入指南

> 适用场景：你已完成了业务代码（operators、tools、skills），现需将其接入 deer-flow 框架，使 Agent 可通过前端 Web UI 被用户调用。
>
> DeerFlow 2.0 提供**两种接入模式**。从框架视角看：
> - **常规模式**（推荐）：所有 Agent 共用 `make_lead_agent` 这一个工厂函数和 `lead_agent` 这一个 graph。框架通过 `agent_name` 参数自动加载每个 Agent 的 `SOUL.md`、`config.yaml`（tool_groups / skills / model），实现差异化。这是框架为自定义 Agent 设计的标准路径。
> - **自定义图模式**：Agent 在 `langgraph.json` 中注册为独立 graph，拥有自己的工厂函数、prompt 模板、中间件链和 State。仅在常规模式无法满足需求时使用。
>
> **接入文件差异总览**：
>
> | 需要的文件/修改 | 常规模式 | 自定义图模式 |
> |---|---|---|
> | `skills/custom/*/SKILL.md` | ✅ 需要 | ✅ 需要 |
> | `config.yaml`（注册 tool_group + tools） | ✅ 需要 | ✅ 需要 |
> | `.deer-flow/users/{uid}/agents/<Name>/config.yaml` + `SOUL.md` | ✅ 需要 | ✅ 需要 |
> | `backend/app/<project>/agents/<name>/`（agent.py / prompt.py / state.py） | ❌ 不需要 | ✅ 需要 |
> | `backend/langgraph.json`（注册独立 graph） | ❌ 不需要 | ✅ 需要 |
> | `services.py` / `assistants_compat.py` | ❌ 不需要 | ✅ 需要 |
> | `hooks.ts`（前端 assistantId） | ❌ 不需要 | ✅ 需要 |

---

## 〇、选择接入模式

| 需求 | 常规模式 | 自定义图模式 |
|------|:---:|:---:|
| 不同的 Agent 角色/个性/行为准则 | ✅ SOUL.md | ✅ SOUL.md |
| 使用不同的工具集 | ✅ agent config 的 `tool_groups` | ✅ agent config 的 `tool_groups` |
| 使用不同的 Skills | ✅ agent config 的 `skills` | ✅ agent config 的 `skills` |
| 使用不同的 LLM 模型 | ✅ agent config 的 `model` | ✅ agent config 的 `model` |
| 完全自定义 system prompt 模板 | ❌ | ✅ 自定义 prompt.py |
| 自定义中间件链（新增/移除） | ❌ | ✅ 自定义 agent.py |
| 自定义 State 扩展字段 | ❌ | ✅ 自定义 state.py |
| 需要改 langgraph.json | ❌ | ✅ |
| 需要改 services.py / assistants_compat.py | ❌ | ✅ |

**判断标准**：如果你的 Agent 能用 SOUL.md 描述清楚角色和行为准则，走常规模式就够了。只有在 SOUL.md 装不下（如需要硬编码工作流步骤、输出约束、工具分类等结构化 prompt）、需要自定义中间件或 State 时，才走自定义图模式。

> DDProcessing 属于自定义图模式案例——它需要六阶段工作流模板、确认拦截中间件、自定义状态字段，四项条件全占。

---

## 一、前置条件

假设你已有以下内容：

```
backend/app/<your_project>/
├── operators/          # 纯计算函数（可选，零框架依赖）
├── tools/              # [必须] @tool 装饰的 Agent 工具函数
│   ├── tool_a.py       # 每个文件含 N 个 @tool 函数（模块级变量）
│   └── tool_b.py
└── utils/              # 辅助函数（可选）
```

以及（可在此步骤中新建）：

```
skills/custom/<your_project>/   # Skills 指导文档
├── skill-a/
│   └── SKILL.md
└── skill-b/
    └── SKILL.md
```

**核心要求**：`tools/` 下的每个函数都用 `@tool` 装饰为模块级变量（`langchain_core.tools.StructuredTool` 实例），供 `config.yaml` 通过 `module:variable` 路径加载。

---

## 二、常规模式（推荐）

常规模式的接入极其简单，只需创建 **3 个文件/目录**（不含已有的 skills），**不需要写任何 Python 代码**。

从框架角度看，这是 DeerFlow 2.0 为标准自定义 Agent 设计的路径：所有 Agent 共用 `make_lead_agent` 工厂函数 + `lead_agent` graph，框架通过 `agent_name` 参数自动加载每个 Agent 的差异化配置。

### 常规模式接入后的目录结构

```
项目根目录/
├── config.yaml                              # [修改] 注册 tool_group + tools
├── extensions_config.json                   # [可选] 启用 skills
├── skills/custom/<your_project>/            # [已有或新建] Skills
│   ├── skill-a/SKILL.md
│   └── skill-b/SKILL.md
└── backend/
    .deer-flow/users/
        ├── default/agents/<AgentName>/      # [新建] Agent 配置（无 auth 模式）
        │   ├── config.yaml
        │   └── SOUL.md
        └── {user_id}/agents/               # [新建] Agent 配置（有 auth 模式）
            └── <AgentName>/
                ├── config.yaml
                └── SOUL.md
```

**不需要**的文件和目录：
- ~~`backend/app/<project>/agents/<name>/`~~ — 不需要自定义 agent.py / prompt.py / state.py
- ~~`langgraph.json`~~ — 保留只有 `lead_agent` 一个 graph
- ~~`services.py`~~ — `resolve_agent_factory` 始终返回 `make_lead_agent`
- ~~`assistants_compat.py`~~ — `list_custom_agents()` 自动扫描 agent 目录并注册
- ~~`hooks.ts`~~ — 前端通过 Agent 选择器切换

### 常规模式接入步骤

#### C-1：完善 SKILL.md（与自定义图模式共享）

Skills 放在 `<项目根目录>/skills/custom/<your_project>/` 下。每个 Skill 一个子目录，内含 `SKILL.md`。

**SKILL.md 格式**：

```markdown
---
name: skill-name                  # 必须: hyphen-case, ≤64字符
description: >-                   # 必须: ≤1024字符
  触发条件：用户要求做X、Y、Z相关操作。
  涉及数据修改时请先 read_file 获取完整工作流和确认机制。
allowed-tools:                    # 可选: 限制 Skill 可用的工具白名单
  - tool_a
  - tool_b
---

# Skill 标题

## Capabilities（能力范围）
- ...

## Instructions / Workflow（工作流）
1. 步骤1：...
2. 步骤2：...

## Required Tools（必须工具）
| 工具 | 功能 | 注意事项 |
|------|------|---------|
| tool_a | ... | ... |

## Output Format（输出规范）
- ...
```

**description 的分级策略**（防止 Agent 跳过 SKILL.md 直接调工具）：

| Skill 风险等级 | description 策略 |
|--------------|-----------------|
| **低风险**（纯查询/计算，无副作用） | 描述触发条件 + "简单查询可直接调工具，多步骤时建议 read_file" |
| **中风险**（涉及数据修改） | 描述触发条件 + "涉及修改操作时请先 read_file 以免遗漏安全校验" |
| **高风险**（硬性约束/严格依赖链） | 描述触发条件 + "请先 read_file 获取完整工作流和硬性约束" |

**配套：精简 Tool docstring**。将 `@tool` 函数的 docstring 从多行详尽描述精简为单行功能声明。完整的流程、约束、策略只写在 SKILL.md 中：

```python
# 改前（信息过载 → Agent 读完 tool list 就自以为懂了，跳过 SKILL.md）
@tool
def run_workflow(dataset_id=None) -> list[dict]:
    """完整处理流程：A → B → C → D。
    当需要完整结果时使用。如只需单步，请使用独立工具。
    输出约束：只能返回XX，禁止YY。"""

# 改后（信息分层 → Agent 必须读 SKILL.md 才能获取关键信息）
@tool
def run_workflow(dataset_id=None) -> list[dict]:
    """执行完整处理流程。调用前请阅读 xxx SKILL.md 获取参数规范和输出约束。"""
```

#### C-2：注册 tool_group + tools（config.yaml）

在项目根目录的 `config.yaml` 中。**注意**：`file:read` 组在这里也需要注册（其 tools 定义通常框架已自带），否则 Agent 配置中引用 `file:read` 组时无法找到对应的工具。

```yaml
tool_groups:
  - name: your_tool_group

tools:
  - name: tool_a
    group: your_tool_group
    use: app.<your_project>.tools.module_a:tool_a    # module:variable 格式
  - name: tool_b
    group: your_tool_group
    use: app.<your_project>.tools.module_a:tool_b
  # ... 所有 tools 逐条注册
```

`use` 格式：`package.module:variable_name`（冒号左边是模块路径，右边是 `@tool` 装饰后的变量名）。

#### C-3：创建 Agent 配置目录 + SOUL.md

这是常规模式的核心步骤。deer-flow 的 `make_lead_agent` 通过 `agent_name` 参数自动加载这些配置。

**目录结构**：

```
backend/.deer-flow/users/
├── default/agents/
│   └── <AgentName>/          # Agent 显示名称（可作为 assistant_id）
│       ├── config.yaml       # Agent 配置
│       └── SOUL.md           # Agent 个性定义
└── {真实user_id}/agents/     # auth 中间件返回的真实用户 ID
    └── <AgentName>/
        ├── config.yaml
        └── SOUL.md
```

**config.yaml**：

```yaml
name: YourAgentDisplayName
description: 一句话描述 Agent 的功能和定位。
model: null                       # 可选: 指定使用的 LLM 模型名，null = 使用全局默认
tool_groups:
  - your_tool_group
  - file:read                     # 必须: Agent 需要 read_file 读取 SKILL.md
skills:                           # 可选: 限制该 Agent 可见的 Skills
  - skill-a
  - skill-b
```

**SOUL.md**：Agent 个性定义，会被框架自动注入到 system prompt 的 `<soul>` 标签中。内容包括：

```markdown
# AgentName Personality

## Identity
你是 XXX，一个专注于某领域的 AI Agent。

## Core Values
- ...

## Behavioral Guidelines
- ...

## Domain Boundaries
- ✅ 可以做：...
- ❌ 不能做：...

## Output Style
- ...
```

#### C-4：启用 Skills（可选）

`extensions_config.json`：

```json
{
  "skills": {
    "skill-a": { "enabled": true },
    "skill-b": { "enabled": true }
  }
}
```

Skills 由 deer-flow 后台线程自动扫描 `skills/custom/`，此文件用于开关控制。

### 常规模式如何工作（框架自动完成的部分）

以下流程由框架自动完成，**不需要开发者介入**：

```
1. 前端选择 agent → assistant_id = "AgentName"
2. build_run_config() → agent_name = assistant_id 注入 configurable
3. make_lead_agent() 读取 configurable.agent_name
    ├── load_agent_config(agent_name)
    │   └── 读取 .deer-flow/users/{uid}/agents/{AgentName}/config.yaml
    │       ├── tool_groups → get_available_tools(groups=...)
    │       ├── skills → 注入 system prompt
    │       └── model → 模型选择
    ├── load_agent_soul(agent_name)
    │   └── 读取 SOUL.md → 注入 <soul> 标签
    └── apply_prompt_template(agent_name=..., available_skills=...)
4. _list_assistants() → list_custom_agents() 自动扫描目录并注册
```

### 常规模式检查清单

| # | 操作 | 涉及文件 | ✓ |
|---|------|---------|---|
| C1 | 精简 Tool docstring + 创建 SKILL.md | `tools/*.py`、`skills/custom/<project>/*/SKILL.md` | ☐ |
| C2 | config.yaml 注册 tool_group + 逐个 tools | `<root>/config.yaml` | ☐ |
| C3 | 创建 agent 配置目录 + SOUL.md | `.deer-flow/users/{uid}/agents/<Name>/` | ☐ |
| C4 | （可选）启用 skills | `extensions_config.json` | ☐ |

---

## 三、进阶：自定义图模式（独立 graph + 自定义工厂）

> 以下内容为 DDProcessing 实际采用的模式。仅当常规模式无法满足需求时使用。
>
> 与常规模式的核心区别：需要在 `backend/app/<project>/agents/<name>/` 下编写 `agent.py`、`prompt.py`、`state.py` 等 Python 代码，并在 `langgraph.json` 中注册为独立 graph。
>
> **启用条件（任意一条满足即需自定义图模式）**：
> 1. 需要完全自定义 system prompt 模板（非 SOUL.md 可表达）
> 2. 需要自定义中间件链（新增或移除框架中间件）
> 3. 需要自定义 State 扩展字段
> 4. 需要自定义模型选择逻辑

### 自定义图模式接入后的完整目录结构

```
项目根目录/
├── config.yaml                              # [修改] 注册 tool_group + tools
├── extensions_config.json                   # [修改] 启用 skills
├── skills/custom/<your_project>/            # [已有或新建] Skills
│   ├── skill-a/SKILL.md
│   └── skill-b/SKILL.md
├── backend/
│   ├── langgraph.json                       # [修改] 注册独立 graph 入口
│   ├── app/
│   │   ├── gateway/
│   │   │   ├── services.py                  # [修改] resolve_agent_factory 增加路由
│   │   │   └── routers/
│   │   │       └── assistants_compat.py     # [修改] _list_assistants 增加条目
│   │   └── <your_project>/                  # 你的业务代码
│   │       ├── operators/                   # [已有] 纯计算函数
│   │       ├── tools/                       # [已有] @tool 函数
│   │       ├── utils/                       # [已有] 辅助函数
│   │       └── agents/<agent_name>/         # [新建] Agent 接入层（Python 代码）
│   │           ├── state.py                 # [新建] 状态定义
│   │           ├── prompt.py                # [新建] 系统提示词
│   │           ├── agent.py                 # [新建] Agent 工厂函数
│   │           └── middlewares/             # [新建] 自定义中间件（可选）
│   └── .deer-flow/users/
│       ├── default/agents/<AgentName>/      # [新建] 默认用户 agent 配置
│       │   ├── config.yaml
│       │   └── SOUL.md
│       └── {user_id}/agents/               # [新建] 真实用户 agent 配置
│           ├── <AgentName>/
│           │   ├── config.yaml
│           │   └── SOUL.md
│           └── <agent-name>/                # 连字符别名目录
│               ├── config.yaml
│               └── SOUL.md
└── frontend/
    └── src/core/threads/
        └── hooks.ts                         # [修改] assistantId
```

**与常规模式的关键区别**：多了 `backend/app/<project>/agents/<name>/` Python 代码目录，以及 `langgraph.json`、`services.py`、`assistants_compat.py`、`hooks.ts` 四项修改。

### 自定义图模式接入步骤

> 步骤 G-1（SKILL.md）与常规模式 C-1 完全相同，此处从步骤 G-2 开始。

#### G-2：创建 Agent 接入层

在 `backend/app/<your_project>/agents/<agent_name>/` 下新建以下文件。

##### G-2.1 state.py —— 状态定义

**必须继承 `ThreadState`**（不是 `AgentState`），因为框架中间件依赖 ThreadState 的字段（如 `sandbox`、`thread_data`、`todos`）。

```python
from typing import NotRequired
from deerflow.agents.thread_state import ThreadState as BaseThreadState

class MyAgentState(BaseThreadState):
    """只保存 ID、状态标记等轻量字段。"""
    current_stage: NotRequired[str]
    # ... 领域专用字段，用 NotRequired 标记可选
```

如果不需要扩展字段，直接复用 `ThreadState`。

##### G-2.2 prompt.py —— 系统提示词

**模式**：静态模板 + `.format()` 组装。动态内容（memory、日期）由框架 middleware 注入。

```python
from deerflow.skills import get_skills_prompt_section

SYSTEM_PROMPT_TEMPLATE = """\
<role>你是 {agent_name}，专门负责...</role>
{soul}
<thinking_style>...</thinking_style>
{skills_section}
<domain_tools>
你可以使用以下领域工具:
- tool_a: 功能简述
- tool_b: 功能简述
此外，你还可以使用 read_file 工具读取 SKILL.md 指导文档。
</domain_tools>
<workflow>
## 工作流程
1. ...
2. ...
</workflow>
<critical_reminders>
- ...
</critical_reminders>"""

def build_system_prompt(agent_name="MyAgent", app_config=None, available_skills=None, **kwargs) -> str:
    skills_section = get_skills_prompt_section(available_skills or [], app_config=app_config)
    return SYSTEM_PROMPT_TEMPLATE.format(
        agent_name=agent_name,
        soul="",
        skills_section=skills_section,
        **kwargs,
    )
```

**关键**：`get_skills_prompt_section()` 必须传入 `app_config`，否则无法解析 skills 路径，返回空字符串。

##### G-2.3 agent.py —— Agent 工厂函数

**必须自包含**，不要从 `deerflow.agents.lead_agent.agent` 导入 `_` 前缀的私有函数。

```python
from langchain_core.runnables import RunnableConfig
from deerflow.agents import create_deerflow_agent
from deerflow.agents.middlewares.tool_error_handling_middleware import (
    build_lead_runtime_middlewares,
)
from deerflow.agents.middlewares import (
    SummarizationMiddleware,
    TodoListMiddleware,
    TokenUsageMiddleware,
    TitleMiddleware,
    MemoryMiddleware,
    LoopDetectionMiddleware,
    ClarificationMiddleware,
)
from deerflow.tools import get_available_tools
from deerflow.models import create_chat_model
from deerflow.tracing import build_tracing_callbacks
from deerflow.config import get_app_config

from .state import MyAgentState
from .prompt import build_system_prompt


def _resolve_model_name(requested_model_name=None) -> str:
    """解析模型名，带默认回退。"""
    app_config = get_app_config()
    if requested_model_name:
        return requested_model_name
    models = getattr(app_config, "models", [])
    if models:
        return models[0].name
    return "default"


def _build_middlewares(config, model_name, agent_name,
                       custom_middlewares=None, app_config=None):
    """组装中间件链，严格按顺序追加。"""
    middlewares = []

    # 1. 基础设施（必须，不能省略）
    middlewares.extend(build_lead_runtime_middlewares(app_config=app_config))

    # 2. 上下文处理（按 config 启用）
    summarization = SummarizationMiddleware.create_from_config(model_name, config)
    if summarization:
        middlewares.append(summarization)

    # 3. 业务增强
    is_plan_mode = config.get("configurable", {}).get("is_plan_mode", False)
    if is_plan_mode:
        middlewares.append(TodoListMiddleware.create_from_config(...))
    if getattr(app_config, "token_usage", None) and app_config.token_usage.enabled:
        middlewares.append(TokenUsageMiddleware())
    middlewares.append(TitleMiddleware(model_name=model_name))
    middlewares.append(MemoryMiddleware(model_name=model_name))

    # 4. 自定义中间件
    if custom_middlewares:
        middlewares.extend(custom_middlewares)

    # 5. 循环检测（按 config）
    if getattr(app_config, "loop_detection", None) and app_config.loop_detection.enabled:
        middlewares.append(LoopDetectionMiddleware())

    # 6. 始终最后
    middlewares.append(ClarificationMiddleware())

    return middlewares


def make_my_agent(config: RunnableConfig):
    """LangGraph Server 兼容的工厂函数入口。"""
    app_config = get_app_config()
    model_name = _resolve_model_name(
        config.get("configurable", {}).get("model_name")
    )
    agent_name = config.get("configurable", {}).get("agent_name", "my-agent")

    model = create_chat_model(
        model_name,
        thinking_enabled=config.get("configurable", {}).get("thinking_enabled", False),
    )

    # 加载工具：你的 tool_group + file:read（Agent 读 SKILL.md 必须）
    tools = get_available_tools(groups=["your_tool_group", "file:read"])

    system_prompt = build_system_prompt(
        agent_name=agent_name,
        app_config=app_config,
    )

    # 注入 tracing（不要遗漏）
    config.setdefault("callbacks", []).extend(build_tracing_callbacks())

    custom_middlewares = []  # 你的自定义中间件
    middlewares = _build_middlewares(
        config, model_name, agent_name,
        custom_middlewares=custom_middlewares,
        app_config=app_config,
    )

    return create_deerflow_agent(
        model=model,
        tools=tools,
        system_prompt=system_prompt,
        state_schema=MyAgentState,
        middlewares=middlewares,
        name=agent_name,
    )
```

**`groups` 参数必须包含 `"file:read"`**，否则 Agent 无法读取 SKILL.md。

**deer-flow 框架中间件选用参考**：

| 中间件 | 建议 | 说明 |
|--------|------|------|
| `build_lead_runtime_middlewares` | **必须** | 基础设施（ThreadData、Sandbox、ToolError 处理等） |
| `SummarizationMiddleware` | 按需 | 长对话摘要，由 config 控制 |
| `TodoListMiddleware` | 推荐 | 多步骤工作流需 plan_mode |
| `TitleMiddleware` | **必须** | 自动生成会话标题 |
| `MemoryMiddleware` | **必须** | 记忆管理 |
| `TokenUsageMiddleware` | 按需 | Token 追踪 |
| `LoopDetectionMiddleware` | 按需 | 防工具调用死循环 |
| `ClarificationMiddleware` | **必须** | 澄清拦截，始终放最后 |
| `ViewImageMiddleware` | 按需 | 仅模型支持 vision 时 |
| `SubagentLimitMiddleware` | 按需 | 仅 subagent_enabled 时 |

##### G-2.4 自定义中间件（可选）

继承 `AgentMiddleware[StateSchema]`。两个最容易踩坑的点：

**坑 1：参数名必须与 LangGraph `KWARGS_CONFIG_KEYS` 完全一致**。例如 `runtime` 不能写为 `_runtime`：

```python
# ✅ 正确
def before_agent(self, state: dict, runtime: Runtime) -> dict | None:

# ❌ 错误：下划线前缀导致依赖注入静默失败
def before_agent(self, state: dict, _runtime: Runtime) -> dict | None:
```

**坑 2：async hook 不能直接委托给 sync 版本**。async handler 未 await 会返回协程对象混入消息流：

```python
# ✅ 正确：提取共享逻辑，sync 和 async 各自实现
def _validate(self, request):
    """共享验证逻辑"""
    ...

def wrap_tool_call(self, request, handler):
    error = self._validate(request)
    if error:
        return error
    return handler(request)           # sync → 直接返回

async def awrap_tool_call(self, request, handler):
    error = self._validate(request)
    if error:
        return error
    return await handler(request)     # async → await
```

#### G-3：修改 config.yaml

与常规模式 C-2 相同，在项目根目录的 `config.yaml` 中注册 tool_group + tools：

```yaml
tool_groups:
  - name: your_tool_group

tools:
  - name: tool_a
    group: your_tool_group
    use: app.<your_project>.tools.module_a:tool_a
  - name: tool_b
    group: your_tool_group
    use: app.<your_project>.tools.module_a:tool_b
```

#### G-4：修改 langgraph.json

```json
{
  "graphs": {
    "lead_agent": "deerflow.agents:make_lead_agent",
    "your_agent_id": "app.<your_project>.agents.<agent_name>.agent:make_my_agent"
  }
}
```

- key：graph 名称，使用 snake_case
- value：`package.module:factory_function` 格式
- 保留 `lead_agent` 作为通用回退

#### G-5：修改 Gateway 层

##### G-5.1 services.py —— Agent 工厂路由

```python
def resolve_agent_factory(assistant_id: str | None):
    if assistant_id == "your_agent_id":     # 与 langgraph.json 中的 key 一致
        from app.<your_project>.agents.<agent_name>.agent import make_my_agent
        return make_my_agent

    from deerflow.agents.lead_agent.agent import make_lead_agent
    return make_lead_agent
```

**这是自定义图模式中最容易遗漏但最致命的一步。** 缺少此路由，你的 Agent 工厂永远不会被调用。

##### G-5.2 assistants_compat.py —— Assistant 注册

```python
def _list_assistants() -> list[AssistantResponse]:
    now = datetime.now(UTC).isoformat()
    assistants = [_get_default_assistant()]

    assistants.append(
        AssistantResponse(
            assistant_id="your_agent_id",        # 三者一致
            graph_id="your_agent_id",            # 与 langgraph.json 的 key、services.py 的 id 一致
            name="YourAgentDisplayName",
            config={},
            metadata={"created_by": "system"},
            description="一句话描述",
            created_at=now,
            updated_at=now,
            version=1,
        )
    )
    # ...
```

同时检查 `/{assistant_id}/graph` 和 `/{assistant_id}/schemas` 端点，确保它们根据 `assistant_id` 返回正确的 `graph_id`。

#### G-6：修改前端 hooks.ts

```typescript
const thread = useStream<AgentThreadState>({
    client: getAPIClient(isMock),
    assistantId: "your_agent_id",
    // ...
});
```

#### G-7：创建 Agent 配置目录

deer-flow 运行时通过 `resolve_agent_dir(agent_name)` 查找 agent 目录，`agent_name` 由 `assistant_id` 推导（下划线转连字符：`your_agent_id` → `your-agent-id`）。

```
backend/.deer-flow/users/
├── default/agents/
│   └── <AgentDisplayName>/
│       ├── config.yaml
│       └── SOUL.md
└── {真实user_id}/agents/
    ├── <AgentDisplayName>/
    │   ├── config.yaml
    │   └── SOUL.md
    └── <your-agent-id>/             # 连字符别名
        ├── config.yaml
        └── SOUL.md
```

**config.yaml**：

```yaml
name: YourAgentDisplayName
description: 一句话描述。
tool_groups:
  - your_tool_group
  - file:read
skills:
  - skill-a
  - skill-b
```

**SOUL.md**：Agent 个性定义。

**关键注意**：
- 运行时的 `user_id` 来自 auth 中间件返回的真实用户 uuid，不是 `"default"`
- `default/` 仅用于无 auth 模式或作为模板
- 需要同时创建显示名目录和连字符别名目录
- 如果缺少这些目录，运行时 `load_agent_config()` 会报 `FileNotFoundError`

#### G-8：启用 Skills（可选）

与常规模式 C-4 相同。

### 自定义图模式检查清单

| # | 操作 | 涉及文件 | ✓ |
|---|------|---------|---|
| G1 | 精简 Tool docstring + 创建 SKILL.md | `tools/*.py`、`skills/custom/<project>/*/SKILL.md` | ☐ |
| G2 | 创建 agent 接入层（Python 代码） | `agents/<name>/state.py`、`prompt.py`、`agent.py` | ☐ |
| G3 | config.yaml 注册 tool_group + 逐个 tools | `<root>/config.yaml` | ☐ |
| G4 | langgraph.json 注册独立 graph | `backend/langgraph.json` | ☐ |
| G5 | Gateway: services.py + assistants_compat.py | `backend/app/gateway/...` | ☐ |
| G6 | hooks.ts 切换 assistantId | `frontend/src/core/threads/hooks.ts` | ☐ |
| G7 | 创建 agent 配置目录（default + 真实用户 + 连字符别名） | `.deer-flow/users/{user}/agents/` | ☐ |
| G8 | （可选）启用 skills | `extensions_config.json` | ☐ |

---

## 四、常见问题速查

| 现象 | 模式 | 最可能的原因 |
|------|:---:|------------|
| 前端找不到 Agent | 常规 | agent 配置目录不存在或缺少 config.yaml |
| 前端找不到 Agent | 自定义图 | G5（assistants_compat.py 未注册）|
| Agent 自我介绍是 "DeerFlow 超级智能体" | 常规 | agent config 的 `name` 未正确设置 |
| Agent 自我介绍是 "DeerFlow 超级智能体" | 自定义图 | G5.1（services.py 工厂路由未生效）|
| `Agent directory not found` | 通用 | `.deer-flow/users/{uid}/agents/` 目录未创建 |
| Skills 不在 prompt 中 | 通用 | agent config 中 `skills` 字段未配置 |
| Agent 说 read_file 不可用 | 通用 | agent config 的 `tool_groups` 缺少 `file:read`；或项目 `config.yaml` 中 `file:read` 组未注册 |
| Agent 跳过 SKILL.md 直接调工具 | 通用 | description 太详细 + docstring 信息过载 |
| `before_agent() missing argument '_runtime'` | 自定义图 | 中间件参数名用了 `_runtime` 而非 `runtime` |
| `Unsupported message type: coroutine` | 自定义图 | async hook 委托给 sync 版本，handler 未 await |
| 工具收到虚拟路径报 FileNotFoundError | 自定义图 | sandbox 路径映射未应用到你的工具 |
| `build_lead_runtime_middlewares()` 报缺少参数 | 自定义图 | 未传入 `app_config=app_config` |
| `All your agents disappeared` | 自定义图 | `_list_assistants()` 注册有语法错误 |

---

## 五、验证步骤

```bash
# 1. 验证 tool 加载
python -c "
from deerflow.tools import get_available_tools
tools = get_available_tools(groups=['your_tool_group', 'file:read'])
print(f'Tools: {len(tools)}')
for t in tools:
    print(f'  - {t.name}')
"

# 2. 验证 agent 配置可加载
python -c "
from deerflow.config.agents_config import load_agent_config, load_agent_soul
cfg = load_agent_config('YourAgentName')
print(f'Config: name={cfg.name}, tool_groups={cfg.tool_groups}, skills={cfg.skills}')
soul = load_agent_soul('YourAgentName')
print(f'SOUL.md loaded: {bool(soul)} ({len(soul or \"\")} chars)')
"

# 3. 验证 agent 被自动发现
python -c "
from deerflow.config.agents_config import list_custom_agents
agents = list_custom_agents()
print(f'Custom agents found: {len(agents)}')
for a in agents:
    print(f'  - {a.name}: {a.description}')
"

# 4. [仅自定义图模式] 验证 Agent 工厂可被加载
python -c "
from app.<your_project>.agents.<name>.agent import make_my_agent
print('Agent factory OK')
"

# 5. 启动后在 Web UI 中验证：
#    - [常规] 前端 Agent 选择器中是否出现了你的 Agent
#    - [常规] Agent 自我介绍是否使用了 SOUL.md 中的个性定义
#    - [自定义图] Agent 自我介绍是否使用了你的 prompt（而非 "DeerFlow 超级智能体"）
#    - Agent 是否能看到你的业务 tools
#    - Agent 是否能通过 read_file 读取 SKILL.md
#    - Skills workflow 是否被正确遵循
```
