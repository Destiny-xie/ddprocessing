# DeerFlow 2.0 自定义 Agent 开发与迁移规范

> 通用指南，适用于任何需要在 DeerFlow 2.0 上开发专属 Agent 的项目。

---

## 一、目录规范

Agent 接入代码应集中在 `backend/{agent_name}/` 顶层包，与业务代码（`app/` 下）分离：

```
backend/
├── {agent_name}/                # Agent 接入层（本规范定义）
│   ├── __init__.py
│   ├── constants.py             # AGENT_NAME = "{agent-name}"
│   ├── agent.py                 # make_{agent}_agent() 工厂函数
│   ├── state.py                 # {Agent}State — 继承 ThreadState
│   ├── middlewares.py           # 领域中间件（可空）
│   ├── registration.py          # ensure_{agent}_agent_registered()
│   └── profile_assets/          # 模板文件
│       ├── config.yaml          # Agent 元信息
│       └── SOUL.md              # 身份、行为准则、输出规范
│
└── app/
    └── {project}/               # 业务代码（不变）
        ├── tools/               # @tool 函数
        ├── operators/           # 纯函数算子
        └── ...
```

**文件职责**：

| 文件 | 必须？ | 职责 |
|------|--------|------|
| `constants.py` | 是 | 定义 Agent 名称常量，避免字符串硬编码 |
| `registration.py` | 是 | 幂等注册函数，将 profile 模板落地到 DeerFlow runtime 目录 |
| `profile_assets/config.yaml` | 是 | Agent 元信息（name/description/tool_groups/skills） |
| `profile_assets/SOUL.md` | 是 | 身份定义、行为准则、领域边界、输出规范 |
| `state.py` | 按需 | 如需扩展 ThreadState 则定义 |
| `middlewares.py` | 按需 | 如有领域中间件则定义 |
| `agent.py` | 是 | 工厂函数 |

---

## 二、registration.py 规范

必须满足：

1. 使用 `get_paths().agent_dir(agent_name)` 获取目标目录
2. `parents=True, exist_ok=True` 创建目录
3. **只在目标文件不存在时**写入模板，不覆盖用户修改
4. 返回 agent 目录路径

```python
from pathlib import Path
from deerflow.config.paths import get_paths
from .constants import AGENT_NAME

_PROFILE_DIR = Path(__file__).resolve().parent / "profile_assets"

def ensure_agent_registered() -> Path:
    target_dir = get_paths().agent_dir(AGENT_NAME)
    target_dir.mkdir(parents=True, exist_ok=True)
    _copy_if_missing(_PROFILE_DIR / "config.yaml", target_dir / "config.yaml")
    _copy_if_missing(_PROFILE_DIR / "SOUL.md", target_dir / "SOUL.md")
    return target_dir

def _copy_if_missing(src: Path, dst: Path) -> None:
    if not dst.exists():
        shutil.copy2(src, dst)
```

---

## 三、agent.py 工厂函数规范

### 3.1 必须做的事

1. 校验 `agent_name` 是否为本 Agent（`validate_agent_name()` + 显式比对）
2. 调用注册函数（`ensure_agent_registered()`）
3. 加载 Agent Config（`load_agent_config()`）
4. 复用 Harness 模型解析（`_resolve_model_name()`）
5. 复用 Harness 中间件链（`build_middlewares()`），通过 `custom_middlewares` 追加领域中间件
6. 复用 Harness prompt 模板（`apply_prompt_template()`），领域内容通过 SOUL 注入
7. 工具加载走三层过滤：`get_available_tools()` → `filter_tools_by_skill_allowed_tools()` → `assemble_deferred_tools()`
8. 注入 tracing callbacks
9. 传入专属 `state_schema`

### 3.2 禁止事项

- 不要手动拼装中间件链（`build_lead_runtime_middlewares + DynamicContext + ...`）
- 不要复制 `make_lead_agent()` 后修改
- 不要在默认 `ThreadState` 中加领域字段
- 不要硬编码特定 Agent 的工具列表
- 不要在注册函数中覆盖用户已修改的文件

### 3.3 模板

```python
from langchain.agents import create_agent
from langchain_core.runnables import RunnableConfig

from deerflow.agents.lead_agent.agent import (
    _available_skill_names,
    _get_runtime_config,
    _load_enabled_skills_for_tool_policy,
    _resolve_model_name,
    build_middlewares,
)
from deerflow.agents.lead_agent.prompt import apply_prompt_template
from deerflow.config import get_app_config
from deerflow.config.agents_config import load_agent_config, validate_agent_name
from deerflow.models import create_chat_model
from deerflow.skills.tool_policy import filter_tools_by_skill_allowed_tools
from deerflow.tools import get_available_tools
from deerflow.tools.builtins.tool_search import assemble_deferred_tools
from deerflow.tracing import build_tracing_callbacks

from .constants import AGENT_NAME
from .middlewares import YourDomainMiddleware   # 如无则删
from .registration import ensure_agent_registered
from .state import YourAgentState               # 如无则用 ThreadState


def make_agent(config: RunnableConfig):
    app_config = get_app_config()
    cfg = _get_runtime_config(config)

    # 1. 身份确认
    agent_name = validate_agent_name(cfg.get("agent_name") or AGENT_NAME)
    if agent_name != AGENT_NAME:
        raise ValueError(f"make_agent 仅服务于 {AGENT_NAME}，收到: {agent_name}")

    # 2. 注册 profile（幂等）
    ensure_agent_registered()

    # 3. 加载 agent config
    agent_config = load_agent_config(agent_name)

    # 4. 模型解析
    requested_model = cfg.get("model_name") or cfg.get("model") or (agent_config.model if agent_config else None)
    model_name = _resolve_model_name(requested_model, app_config=app_config)
    model = create_chat_model(model_name, ..., app_config=app_config, attach_tracing=False)

    # 5. Skill 可见性
    available_skills = _available_skill_names(agent_config, is_bootstrap=False)
    skills_for_policy = _load_enabled_skills_for_tool_policy(available_skills, app_config=app_config)

    # 6. 工具加载 + 过滤
    raw_tools = get_available_tools(groups=agent_config.tool_groups, ...)
    filtered = filter_tools_by_skill_allowed_tools(raw_tools, skills_for_policy)
    final_tools, deferred = assemble_deferred_tools(filtered, enabled=app_config.tool_search.enabled)

    # 7. 系统提示词（复用 Harness 模板）
    system_prompt = apply_prompt_template(
        agent_name=agent_name,
        available_skills=available_skills,
        app_config=app_config,
        deferred_names=deferred.deferred_names,
    )

    # 8. 中间件链（复用 Harness + 领域中间件）
    middlewares = build_middlewares(
        config,
        model_name=model_name,
        agent_name=agent_name,
        custom_middlewares=[YourDomainMiddleware()],   # 如无则删
        available_skills=available_skills,
        app_config=app_config,
        deferred_setup=deferred,
    )

    # 9. Tracing
    tracing_callbacks = build_tracing_callbacks()
    if tracing_callbacks:
        config.setdefault("callbacks", []).extend(tracing_callbacks)

    return create_agent(
        model=model,
        tools=final_tools,
        middleware=middlewares,
        system_prompt=system_prompt,
        state_schema=YourAgentState,   # 如无则用 ThreadState
        name=agent_name,
    )
```

---

## 四、Gateway 接入规范

### 4.1 运行时路由（services.py）

```python
def resolve_agent_factory(assistant_id, body_context=None):
    agent_name = (body_context or {}).get("agent_name", "")

    if assistant_id == AGENT_NAME or agent_name == AGENT_NAME:
        from {agent_name}.agent import make_agent
        return make_agent

    from deerflow.agents.lead_agent.agent import make_lead_agent
    return make_lead_agent
```

> 不需要修改 `langgraph.json`。`services.py` 的路由已决定走哪个 factory。

### 4.2 前端可见性（config.yaml）

```yaml
agents_api:
  enabled: true
```

Agent 通过 `list_custom_agents()` 自动发现，无需修改 `agents.py` 或 `assistants_compat.py`。

---

## 五、state.py 规范

```python
from deerflow.agents.thread_state import ThreadState
from typing import Annotated, NotRequired

class YourAgentState(ThreadState):
    """领域状态字段使用统一前缀，避免与通用字段冲突。"""
    {prefix}_stage: NotRequired[str | None]
    {prefix}_data: NotRequired[dict | None]
```

**规范**：字段名必须有领域前缀；复杂状态用结构化 TypedDict 而非裸 dict；需要 reducer 时通过 `Annotated` 声明。

---

## 六、middlewares.py 规范

```python
from langchain.agents.middleware import AgentMiddleware
from .state import YourAgentState

class YourDomainMiddleware(AgentMiddleware[YourAgentState]):
    state_schema = YourAgentState

    def before_agent(self, state, runtime):
        # 初始化领域状态
        return {"{prefix}_stage": "init"}
```

**推荐职责**：初始化领域状态、注入领域上下文、拦截 `ask_clarification` 做确认/阻塞。

**不推荐**：实现模型调用、工具加载、创建 sandbox、修改认证。

---

## 七、迁移对照

| 迁移前（常见错误） | 迁移后（本规范） |
|------------------|----------------|
| `agent.py` 手动拼装 90 行中间件 | `build_middlewares(custom_middlewares=[...])` 一行 |
| `prompt.py` 完全替换 system prompt | `apply_prompt_template()`, 领域内容在 SOUL.md |
| 手动 `mkdir` + `cp` agent 配置文件 | `ensure_agent_registered()` 幂等注册 |
| 工具直接 `get_available_tools(groups=[...])` | 三层过滤：groups → Skill allowed-tools → deferred |
| agent 包嵌套在 `app/{project}/agents/` | `backend/{agent_name}/` 顶层独立包 |
| `langgraph.json` 注册 graph | 不需要，`services.py` 路由即可 |
| 对 Harness 私有函数的侵入式依赖 | 零侵入 |

---

## 八、决策边界

| 需求 | 方案 |
|------|------|
| 只换 SOUL / tool_group / skills | 轻量模式（只写配置文件） |
| 需要自定义 state_schema | 写 agent.py + state.py |
| 需要领域中间件 | 写 agent.py + middlewares.py |
| 需要自定义 system prompt（非 SOUL 能表达的） | 写 agent.py + 自定义 prompt.py |
| 以上全部 | 完整重模式（本规范） |

> 如果只需要领域中间件但 prompt 和 state 都复用 Harness，仍然需要写一个 agent.py（薄工厂），但只需约 20 行。

## 钻孔接入到 QC 的迁移准备

本阶段在 ddprocessing 内开发和验证可移植的 Tool 入口。现有 Agent 工厂继续使用
DeerFlow Binding。新框架的对话、上传和确认入口在统一迁移时装配。

| 职责 | 位置 | 层级决策 |
| --- | --- | --- |
| 对话意图和领域选择 | Agent 与 Skill | Tool `move_to_skill` |
| 钻孔文件识别、文档字段提取、标准表构建、规则计算和修复计算 | 复用现有计算并移出 Binding 内的私有解析逻辑 | Operator `reuse` |
| 上传路径校验、数据集注册、规则运行、结果持久化和确认校验 | Tool Runtime Adapter 与仓储 | Tool `move_to_adapter_or_binding` |

可移植调用由宿主通过 `ToolContext` 注入当前会话专用的业务存储目录、
上传目录、会话 ID 和可选的当前数据集。各 Tool 的 `adapter.run` 接收上下文。
宿主从已授权的用户交互事件注入具体确认单 ID，模型提交的 ID 只用于匹配。
预览绑定当前表的来源版本及内容，提交由仓储执行版本并发校验。
标记重传由 Tool 返回状态，宿主负责清理当前数据集引用。

验收覆盖 ZK3002 的接入、术语预览和提交、全面质控、单项质控、修复、
隔离和复检，以及跨会话复用确认、未授权提交和上传路径越界。目标框架真实调用、
批准基线和人工审批在统一迁移时验证，发布门禁状态为 `BLOCKED`。
