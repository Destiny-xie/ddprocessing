# DeerFlow 2.0 自定义 Agent 从零开发指南

> 前置条件：已 clone DeerFlow 2.0，`make dev` 可正常启动。

---

## 一、两种模式

| | 轻量模式 | 重模式 |
|---|---|---|
| 写代码？ | 不需要 | 需要写 `agent.py` |
| 适用场景 | 换 SOUL、默认模型、tool_group、skills | 自定义 prompt、state、middleware |
| 开发时间 | 5 分钟 | 1-2 小时 |
| Agent 身份 | 共享 `make_lead_agent`，SOUL 注入 | 完全自定义 |

**建议路径**：先用轻量模式跑通你的 Tools 和 Skills，确认功能正常后再按需升级重模式。

---

## 二、轻量模式

### Step 1：注册 Tools

在项目根目录 `config.yaml` 中：

```yaml
tool_groups:
  - name: my_group          # 新增

tools:
  - name: my_tool
    use: app.my_project.tools.module:my_tool_function
    group: my_group
  # 逐个注册所有自定义 @tool
```

格式：`use: 包路径.模块名:变量名`，其中变量必须是 `@tool` 装饰的 `StructuredTool` 实例。

### Step 2：创建 SKILL.md

```
skills/custom/my-project/my-skill/SKILL.md
```

```markdown
---
name: my-skill
description: >-
  触发条件：用户要求做X、Y、Z操作。
  涉及数据修改时请先 read_file 获取完整工作流。
allowed-tools:
  - my_tool
---

# Skill 标题

## Workflow
1. 步骤1：...
2. 步骤2：...

## Required Tools
| 工具 | 功能 | 注意事项 |
|------|------|---------|
| my_tool | ... | ... |

## Output Format
- ...
```

### Step 3：启用 Skills

`extensions_config.json`：

```json
{
  "skills": {
    "my-skill": { "enabled": true }
  }
}
```

### Step 4：创建 Agent 配置目录

```
backend/.deer-flow/agents/{MyAgent}/       ← 注意命名只支持 [A-Za-z0-9-]+
├── config.yaml
└── SOUL.md
```

**config.yaml**：

```yaml
name: MyAgent
description: 一句话描述
tool_groups:
  - my_group
  - file:read            # 必须，Agent 读 SKILL.md 需要
skills:
  - my-skill
```

**SOUL.md**：

```markdown
# MyAgent

## 身份
你是 XXX 领域的专家，负责...

## 行为准则
- ...
```

### Step 5：启用 Agent Gallery

`config.yaml` 中：

```yaml
agents_api:
  enabled: true
```

### Step 6：验证

```bash
make dev
# → 打开 http://localhost:2026/workspace/agents
# → 应该能看到 MyAgent 卡片，点击 Chat 开始对话
```

---

## 三、信息分层原则

| 层 | 详细程度 | 写什么 |
|----|----------|--------|
| `@tool` docstring | **一句话** | 工具做什么 |
| SKILL.md description | 中等 | 触发条件 + 使用时机 |
| SKILL.md body | 详细 | 完整工作流 + 约束 + 输出规范 |

> Tool 描述写太多 → Agent 跳过 SKILL.md 直接调 Tool。宁愿让 Agent 多读一次 SKILL.md，也不要 Tool 描述里塞流程。

---

## 四、重模式

当需要以下任一能力时，升级到重模式：
- 自定义 `system prompt`（非 SOUL.md 能表达的）
- 自定义 `state_schema`（扩展 ThreadState）
- 自定义领域 `middleware`

### Step 1：创建 Agent 包

```
backend/{my_agent}/              ← 注意：backend 顶层，和 app 同级
├── __init__.py
├── constants.py
├── agent.py
├── state.py                     ← 按需
├── middlewares.py               ← 按需
├── registration.py
└── profile_assets/
    ├── config.yaml
    └── SOUL.md
```

### Step 2：写 constants.py

```python
AGENT_NAME = "MyAgent"
```

### Step 3：写 registration.py

```python
import shutil
from pathlib import Path
from deerflow.config.paths import get_paths
from .constants import AGENT_NAME

_PROFILE_DIR = Path(__file__).resolve().parent / "profile_assets"

def ensure_agent_registered() -> Path:
    """幂等注册：只在文件不存在时写入模板。"""
    target = get_paths().agent_dir(AGENT_NAME)
    target.mkdir(parents=True, exist_ok=True)
    _copy_if_missing(_PROFILE_DIR / "config.yaml", target / "config.yaml")
    _copy_if_missing(_PROFILE_DIR / "SOUL.md", target / "SOUL.md")
    return target

def _copy_if_missing(src: Path, dst: Path) -> None:
    if not dst.exists():
        shutil.copy2(src, dst)
```

### Step 4：写 profile_assets/config.yaml

同轻量模式 Step 4 的 config.yaml。

### Step 5：写 profile_assets/SOUL.md

包含身份、行为准则、领域边界、输出规范。你可以把一些 output_rules 也放入 SOUL，Harness 的 `apply_prompt_template()` 会自动注入。

### Step 6：写 state.py（按需）

```python
from typing import NotRequired
from deerflow.agents.thread_state import ThreadState

class MyAgentState(ThreadState):
    """领域字段使用前缀，避免与 ThreadState 通用字段冲突。"""
    my_stage: NotRequired[str | None]
    my_context: NotRequired[dict | None]
```

如果不需要扩展字段，直接用 `ThreadState`，跳过此文件。

### Step 7：写 middlewares.py（按需）

```python
from langchain.agents.middleware import AgentMiddleware
from .state import MyAgentState

class MyStageMiddleware(AgentMiddleware[MyAgentState]):
    state_schema = MyAgentState

    def before_agent(self, state, runtime):
        """在每轮对话前注入领域状态。"""
        return {"my_stage": "ready"}
```

如果不需要，文件可留空。

### Step 8：写 agent.py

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
from .middlewares import MyStageMiddleware  # 如无领域中间件则删此行
from .registration import ensure_agent_registered
from .state import MyAgentState  # 如无自定义 state 则改用 ThreadState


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

    # 4. 模型
    requested = cfg.get("model_name") or cfg.get("model") or (agent_config.model if agent_config else None)
    model_name = _resolve_model_name(requested, app_config=app_config)
    model = create_chat_model(
        model_name,
        thinking_enabled=cfg.get("thinking_enabled", False),
        reasoning_effort=cfg.get("reasoning_effort"),
        app_config=app_config,
        attach_tracing=False,
    )

    # 5. Skills
    available_skills = _available_skill_names(agent_config, is_bootstrap=False)
    skills_for_policy = _load_enabled_skills_for_tool_policy(available_skills, app_config=app_config)

    # 6. 工具（三层过滤）
    raw_tools = get_available_tools(
        groups=agent_config.tool_groups,
        model_name=model_name,
        subagent_enabled=cfg.get("subagent_enabled", False),
        app_config=app_config,
    )
    filtered = filter_tools_by_skill_allowed_tools(raw_tools, skills_for_policy)
    final_tools, deferred = assemble_deferred_tools(filtered, enabled=app_config.tool_search.enabled)

    # 7. Prompt（复用 Harness 模板 + SOUL 自动注入）
    system_prompt = apply_prompt_template(
        subagent_enabled=cfg.get("subagent_enabled", False),
        agent_name=agent_name,
        available_skills=available_skills,
        app_config=app_config,
        deferred_names=deferred.deferred_names,
    )

    # 8. 中间件（复用 Harness + 领域中间件追加）
    middlewares = build_middlewares(
        config,
        model_name=model_name,
        agent_name=agent_name,
        custom_middlewares=[MyStageMiddleware()],   # 无领域中间件则删此行
        available_skills=available_skills,
        app_config=app_config,
        deferred_setup=deferred,
    )

    # 9. Tracing
    tracing = build_tracing_callbacks()
    if tracing:
        config.setdefault("callbacks", []).extend(tracing)

    return create_agent(
        model=model, tools=final_tools,
        middleware=middlewares, system_prompt=system_prompt,
        state_schema=MyAgentState,   # 无自定义 state 则改用 ThreadState
        name=agent_name,
    )
```

### Step 9：注册路由（services.py）

```python
# backend/app/gateway/services.py

def resolve_agent_factory(assistant_id, body_context=None):
    agent_name = (body_context or {}).get("agent_name", "")

    if assistant_id == "MyAgent" or agent_name == "MyAgent":
        from my_agent.agent import make_agent
        return make_agent

    from deerflow.agents.lead_agent.agent import make_lead_agent
    return make_lead_agent
```

### Step 10：验证

```bash
# 1. 导入验证
cd backend && PYTHONPATH=. python -c "from my_agent.agent import make_agent; print('OK')"

# 2. Graph 构建验证
PYTHONPATH=. python -c "
from my_agent.agent import make_agent
g = make_agent({'configurable': {'agent_name': 'MyAgent'}})
print(list(g.nodes.keys()))
"
# 应包含你的领域中间件节点

# 3. 启动服务
make dev
# → http://localhost:2026/workspace/agents → Chat
```

---

## 五、快速检查清单

| # | 操作 | 轻量 | 重 |
|---|------|------|----|
| 1 | `config.yaml` 注册 tool_group + tools | ✅ | ✅ |
| 2 | `skills/custom/` 创建 SKILL.md | ✅ | ✅ |
| 3 | `extensions_config.json` 启用 skills | ✅ | ✅ |
| 4 | `.deer-flow/agents/{Name}/config.yaml` | ✅ | — |
| 5 | `.deer-flow/agents/{Name}/SOUL.md` | ✅ | — |
| 6 | `config.yaml` 中 `agents_api.enabled: true` | ✅ | ✅ |
| 7 | `backend/{name}/` 包 | — | ✅ |
| 8 | `registration.py` + `profile_assets/` | — | ✅ |
| 9 | `agent.py` 工厂函数 | — | ✅ |
| 10 | `services.py` 路由 | — | ✅ |

---

## 六、常见问题

| 现象 | 原因 | 解决 |
|------|------|------|
| Agent Gallery 无此 Agent | `agents_api.enabled: false` | 改为 `true` |
| Agent 自称 "DeerFlow 2.0" | 轻量或路由未生效 | 检查 `services.py` |
| 导入 `from my_agent.agent import make_agent` 失败 | 包位置不对 | 必须在 `backend/` 顶层 |
| Tool 加载失败 | `use` 路径格式不对 | `包.模块:变量名` |
| 中间件节点没出现在 graph 中 | `custom_middlewares` 未传 | 检查 `build_middlewares()` 调用 |
| 自定义 state 字段始终为 null | 没有中间件写它 | 写一个领域中间件 |
