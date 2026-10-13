"""Lead agent 工厂。

不变量：tracing callback 的挂载位置
=================================

Tracing callbacks（Langfuse、LangSmith）必须挂在 :func:`_make_lead_agent`
里的**图调用根节点**上，也就是追加到 ``config["callbacks"]`` 的
``build_tracing_callbacks()`` 代码块。这个模块内部，以及这个图能触达的
middleware（例如 ``TitleMiddleware``）内部，所有 ``create_chat_model(...)``
调用都必须传 ``attach_tracing=False``。

如果忘记这个参数，会产生重复 span（一个以图为根，一个以模型为根），并且会
阻断 Langfuse handler 的 ``propagate_attributes`` 路径，导致 ``session_id`` /
``user_id`` 进不到 trace。当前相关位置有四处：bootstrap agent、default agent、
summarization middleware，以及 ``TitleMiddleware`` 内部的异步路径。后续凡是
在图内新增 ``create_chat_model`` 调用，都要同步遵守这个约束。
"""

from __future__ import annotations

import logging

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware
from langchain_core.runnables import RunnableConfig

from deerflow.agents.lead_agent.prompt import apply_prompt_template
from deerflow.agents.memory.summarization_hook import memory_flush_hook
from deerflow.agents.middlewares.clarification_middleware import ClarificationMiddleware
from deerflow.agents.middlewares.loop_detection_middleware import LoopDetectionMiddleware
from deerflow.agents.middlewares.memory_middleware import MemoryMiddleware
from deerflow.agents.middlewares.safety_finish_reason_middleware import SafetyFinishReasonMiddleware
from deerflow.agents.middlewares.subagent_limit_middleware import SubagentLimitMiddleware
from deerflow.agents.middlewares.summarization_middleware import BeforeSummarizationHook, DeerFlowSummarizationMiddleware
from deerflow.agents.middlewares.title_middleware import TitleMiddleware
from deerflow.agents.middlewares.todo_middleware import TodoMiddleware
from deerflow.agents.middlewares.token_usage_middleware import TokenUsageMiddleware
from deerflow.agents.middlewares.tool_error_handling_middleware import build_lead_runtime_middlewares
from deerflow.agents.middlewares.view_image_middleware import ViewImageMiddleware
from deerflow.agents.thread_state import ThreadState
from deerflow.config.agents_config import load_agent_config, validate_agent_name
from deerflow.config.app_config import AppConfig, get_app_config
from deerflow.models import create_chat_model
from deerflow.skills.tool_policy import filter_tools_by_skill_allowed_tools
from deerflow.skills.types import Skill
from deerflow.tracing import build_tracing_callbacks

logger = logging.getLogger(__name__)

_BOOTSTRAP_SKILL_NAMES = {"bootstrap"}


def _get_runtime_config(config: RunnableConfig) -> dict:
    """合并旧版 configurable 参数和 LangGraph runtime context。

    这里读的是“本次 run 怎么执行”的临时参数，不是
    `config.yaml`。Gateway/Client 会把 `thread_id`、`model_name`、
    `agent_name`、`is_plan_mode` 等写进 `configurable` 或 `context`；
    lead agent 后续所有分支都基于这份合并结果做能力装配。
    """
    cfg = dict(config.get("configurable", {}) or {})
    context = config.get("context", {}) or {}
    if isinstance(context, dict):
        cfg.update(context)
    return cfg


def _resolve_model_name(requested_model_name: str | None = None, *, app_config: AppConfig | None = None) -> str:
    """安全解析本次 run 使用的模型名；无效时回退到默认模型。

    模型选择是 run 级决策。调用者可以临时指定模型；
    custom agent 也可以在自己的 config 里指定默认模型；两者都没有时
    才回到全局 `AppConfig.models[0]`。这让同一个 lead_agent 工厂能
    按不同 run/custom agent 生成不同模型绑定。
    """
    app_config = app_config or get_app_config()
    default_model_name = app_config.models[0].name if app_config.models else None
    if default_model_name is None:
        raise ValueError("No chat models are configured. Please configure at least one model in config.yaml.")

    if requested_model_name and app_config.get_model_config(requested_model_name):
        return requested_model_name

    if requested_model_name and requested_model_name != default_model_name:
        logger.warning(f"Model '{requested_model_name}' not found in config; fallback to default model '{default_model_name}'.")
    return default_model_name


def _create_summarization_middleware(*, app_config: AppConfig | None = None) -> DeerFlowSummarizationMiddleware | None:
    """根据配置创建并配置 summarization middleware。

    摘要不是独立流程，而是插入 lead agent middleware 链的
    上下文压缩层。它在模型上下文过长前改写消息历史，并在启用 memory 时
    先 flush 记忆，避免旧消息被摘要压缩后丢失可沉淀的信息。
    """
    resolved_app_config = app_config or get_app_config()
    config = resolved_app_config.summarization

    if not config.enabled:
        return None

    # 准备摘要触发条件。
    trigger = None
    if config.trigger is not None:
        if isinstance(config.trigger, list):
            trigger = [t.to_tuple() for t in config.trigger]
        else:
            trigger = config.trigger.to_tuple()

    # 准备摘要后保留哪些最近消息/Token 的策略。
    keep = config.keep.to_tuple()

    # 准备摘要模型。
    # 这里绑定 "middleware:summarize" tag，让 RunJournal 能识别这些 LLM 调用
    # 属于 middleware，而不是 lead_agent 主模型调用。SummarizationMiddleware
    # 是 LangChain 内置组件，所以只能在创建模型时打 tag。
    #
    # attach_tracing=False 是因为图根 RunnableConfig（在 _make_lead_agent 中设置）
    # 已经带有 tracing callbacks；如果模型层再次绑定，会产生重复 span，并破坏
    # session_id / user_id 的传播。
    if config.model_name:
        model = create_chat_model(name=config.model_name, thinking_enabled=False, app_config=resolved_app_config, attach_tracing=False)
    else:
        model = create_chat_model(thinking_enabled=False, app_config=resolved_app_config, attach_tracing=False)
    model = model.with_config(tags=["middleware:summarize"])

    # 准备传给 DeerFlowSummarizationMiddleware 的参数。
    kwargs = {
        "model": model,
        "trigger": trigger,
        "keep": keep,
    }

    if config.trim_tokens_to_summarize is not None:
        kwargs["trim_tokens_to_summarize"] = config.trim_tokens_to_summarize

    if config.summary_prompt is not None:
        kwargs["summary_prompt"] = config.summary_prompt

    hooks: list[BeforeSummarizationHook] = []
    if resolved_app_config.memory.enabled:
        hooks.append(memory_flush_hook)

    # 下面的逻辑依赖两个前提：这个工厂是 DeerFlowSummarizationMiddleware 的唯一
    # 创建入口；运行时配置在启动后不预期频繁变更。
    skills_container_path = resolved_app_config.skills.container_path or "/mnt/skills"

    return DeerFlowSummarizationMiddleware(
        **kwargs,
        skills_container_path=skills_container_path,
        skill_file_read_tool_names=config.skill_file_read_tool_names,
        before_summarization=hooks,
        preserve_recent_skill_count=config.preserve_recent_skill_count,
        preserve_recent_skill_tokens=config.preserve_recent_skill_tokens,
        preserve_recent_skill_tokens_per_skill=config.preserve_recent_skill_tokens_per_skill,
    )


def _create_todo_list_middleware(is_plan_mode: bool) -> TodoMiddleware | None:
    """创建并配置 TodoList middleware。

    参数：
        is_plan_mode: 是否启用带 TodoList middleware 的 plan mode。

    返回：
        启用 plan mode 时返回 TodoMiddleware；否则返回 None。

    Plan Mode 是本次 run 的行为开关。开启后，middleware
    给模型增加 `write_todos` 工具和任务管理提示；关闭时 lead agent
    不承担 todo 状态维护成本。
    """
    if not is_plan_mode:
        return None

    # 这里是会进入模型的英文提示词，保持 DeerFlow 原有风格和行为不变。
    system_prompt = """
<todo_list_system>
You have access to the `write_todos` tool to help you manage and track complex multi-step objectives.

**CRITICAL RULES:**
- Mark todos as completed IMMEDIATELY after finishing each step - do NOT batch completions
- Keep EXACTLY ONE task as `in_progress` at any time (unless tasks can run in parallel)
- Update the todo list in REAL-TIME as you work - this gives users visibility into your progress
- DO NOT use this tool for simple tasks (< 3 steps) - just complete them directly

**When to Use:**
This tool is designed for complex objectives that require systematic tracking:
- Complex multi-step tasks requiring 3+ distinct steps
- Non-trivial tasks needing careful planning and execution
- User explicitly requests a todo list
- User provides multiple tasks (numbered or comma-separated list)
- The plan may need revisions based on intermediate results

**When NOT to Use:**
- Single, straightforward tasks
- Trivial tasks (< 3 steps)
- Purely conversational or informational requests
- Simple tool calls where the approach is obvious

**Best Practices:**
- Break down complex tasks into smaller, actionable steps
- Use clear, descriptive task names
- Remove tasks that become irrelevant
- Add new tasks discovered during implementation
- Don't be afraid to revise the todo list as you learn more

**Task Management:**
Writing todos takes time and tokens - use it when helpful for managing complex problems, not for simple requests.
</todo_list_system>
"""

    tool_description = """Use this tool to create and manage a structured task list for complex work sessions.

**IMPORTANT: Only use this tool for complex tasks (3+ steps). For simple requests, just do the work directly.**

## When to Use

Use this tool in these scenarios:
1. **Complex multi-step tasks**: When a task requires 3 or more distinct steps or actions
2. **Non-trivial tasks**: Tasks requiring careful planning or multiple operations
3. **User explicitly requests todo list**: When the user directly asks you to track tasks
4. **Multiple tasks**: When users provide a list of things to be done
5. **Dynamic planning**: When the plan may need updates based on intermediate results

## When NOT to Use

Skip this tool when:
1. The task is straightforward and takes less than 3 steps
2. The task is trivial and tracking provides no benefit
3. The task is purely conversational or informational
4. It's clear what needs to be done and you can just do it

## How to Use

1. **Starting a task**: Mark it as `in_progress` BEFORE beginning work
2. **Completing a task**: Mark it as `completed` IMMEDIATELY after finishing
3. **Updating the list**: Add new tasks, remove irrelevant ones, or update descriptions as needed
4. **Multiple updates**: You can make several updates at once (e.g., complete one task and start the next)

## Task States

- `pending`: Task not yet started
- `in_progress`: Currently working on (can have multiple if tasks run in parallel)
- `completed`: Task finished successfully

## Task Completion Requirements

**CRITICAL: Only mark a task as completed when you have FULLY accomplished it.**

Never mark a task as completed if:
- There are unresolved issues or errors
- Work is partial or incomplete
- You encountered blockers preventing completion
- You couldn't find necessary resources or dependencies
- Quality standards haven't been met

If blocked, keep the task as `in_progress` and create a new task describing what needs to be resolved.

## Best Practices

- Create specific, actionable items
- Break complex tasks into smaller, manageable steps
- Use clear, descriptive task names
- Update task status in real-time as you work
- Mark tasks complete IMMEDIATELY after finishing (don't batch completions)
- Remove tasks that are no longer relevant
- **IMPORTANT**: When you write the todo list, mark your first task(s) as `in_progress` immediately
- **IMPORTANT**: Unless all tasks are completed, always have at least one task `in_progress` to show progress

Being proactive with task management demonstrates thoroughness and ensures all requirements are completed successfully.

**Remember**: If you only need a few tool calls to complete a task and it's clear what to do, it's better to just do the task directly and NOT use this tool at all.
"""

    return TodoMiddleware(system_prompt=system_prompt, tool_description=tool_description)


# Middleware 链的结构：
# 1. 运行地基：线程路径、上传文件、沙箱、悬空 tool_call 修复、
#    LLM/工具错误规范化、guardrails、沙箱审计。这一段基础链来自
#    build_lead_runtime_middlewares()。
# 2. 模型调用前的上下文准备：动态日期/记忆提醒、显式 slash-skill 激活、
#    摘要、可选 todo 跟踪。
# 3. 模型调用后或工具调用周围的记录与保护：token usage、标题生成、记忆入队、
#    图片注入、deferred-tool 过滤、subagent/循环/safety 保护。
# 4. 澄清处理放在最后：ask_clarification 会中断图执行，因此要等其他 middleware
#    都有机会检查模型输出后再处理。
def build_middlewares(
    config: RunnableConfig,
    model_name: str | None,
    agent_name: str | None = None,
    custom_middlewares: list[AgentMiddleware] | None = None,
    *,
    available_skills: set[str] | None = None,
    app_config: AppConfig | None = None,
    deferred_setup=None,
):
    """根据运行态配置构建 lead agent 的 middleware 链。

    这是 lead agent 完整 middleware 组合的公开入口，供 ``make_lead_agent`` 和
    内嵌的 ``DeerFlowClient`` 复用。后者也需要完全一致的链路，所以这个函数名
    和签名要保持稳定：它跨模块被导入，重命名或改签名会影响 ``client.py``。

    参数：
        config: 运行态配置，包含 is_plan_mode 等 configurable/context 参数。
        model_name: 已解析出的本次 run 模型名，用来判断是否启用视觉 middleware。
        agent_name: 若存在，MemoryMiddleware 会使用该 Agent 的专属记忆。
        custom_middlewares: 需要额外插入链路的自定义 middleware。
        app_config: 显式传入的 AppConfig；省略时回退到 ``get_app_config()``。
        deferred_setup: deferred MCP tool 的构建结果；启用 tool_search 时用于挂载
            ``DeferredToolFilterMiddleware``。

    返回：
        middleware 实例列表。

    这是 lead agent 行为层的总装配点。LangChain 负责模型与工具循环；
    DeerFlow 通过 middleware 在循环边界补充业务语义：线程目录、上传文件、
    沙箱、Skill、摘要、记忆、标题、图片、延迟工具、循环保护和澄清中断。

    顺序本身就是架构约束：
    - 基础 runtime middleware 先建立 thread/sandbox/tool 安全边界；
    - 模型调用前的 middleware 再准备动态上下文和显式 Skill；
    - 模型调用后/工具调用周围的 middleware 记录状态并防御异常输出；
    - ClarificationMiddleware 最后处理 `ask_clarification`，因为它会中断图。
    """
    resolved_app_config = app_config or get_app_config()

    # 基础运行链。最前面的几层在 build_lead_runtime_middlewares() 中：
    # ToolOutputBudget -> ThreadData -> Uploads -> Sandbox -> DanglingToolCall
    # -> LLMErrorHandling -> 可选 Guardrail -> SandboxAudit -> ToolErrorHandling。
    #
    # 这些层是 lead agent 的执行地基：先有线程目录和上传文件上下文，沙箱工具
    # 才知道在哪个隔离环境里读写；先修复缺失 ToolMessage 和规范化错误，
    # 后面的模型/工具循环才不会因为历史消息或异常直接崩掉。
    middlewares = build_lead_runtime_middlewares(app_config=resolved_app_config, lazy_init=True)

    # DynamicContextMiddleware 不改静态 system prompt，而是写入隐藏的
    # <system-reminder> HumanMessage，里面包含当前日期，并在启用时包含记忆。
    # 这样昂贵的 system prompt 可以保持稳定以复用 prefix cache，同时每个 run/user
    # 仍能拿到新鲜上下文。
    from deerflow.agents.middlewares.dynamic_context_middleware import DynamicContextMiddleware

    middlewares.append(DynamicContextMiddleware(agent_name=agent_name, app_config=resolved_app_config))

    # SkillActivationMiddleware 处理确定性的 `/skill-name ...` 请求。
    # 普通 prompt 只列 Skill 元数据和文件位置；当用户显式指定 Skill 时，这个
    # middleware 负责注入完整 SKILL.md。它放在 summarization 前面，是为了让
    # 被激活的 Skill 上下文参与后续的模型可见上下文裁剪决策。
    from deerflow.agents.middlewares.skill_activation_middleware import SkillActivationMiddleware

    middlewares.append(SkillActivationMiddleware(available_skills=available_skills, app_config=resolved_app_config))

    # Summarization 在后续面向模型的 middleware 增加更多上下文之前，先裁剪长历史。
    # 如果 memory 启用，摘要工厂还会安装摘要前 memory flush hook，避免旧对话事实
    # 在消息压缩时丢失。
    summarization_middleware = _create_summarization_middleware(app_config=resolved_app_config)
    if summarization_middleware is not None:
        middlewares.append(summarization_middleware)

    # TodoMiddleware 由本次 run 的 is_plan_mode 控制。它只在当前 run 注入
    # write_todos 工具和 planning prompt，普通聊天不会承担 prompt/tool 开销。
    # 它必须放在 ClarificationMiddleware 之前，因为 todo 更新属于正常模型/工具工作，
    # 而澄清会中断图执行。
    cfg = _get_runtime_config(config)
    is_plan_mode = cfg.get("is_plan_mode", False)
    todo_list_middleware = _create_todo_list_middleware(is_plan_mode)
    if todo_list_middleware is not None:
        middlewares.append(todo_list_middleware)

    # TokenUsageMiddleware 记录 LLM 调用的 token 账务数据。它放在上下文准备之后，
    # 这样 usage 能反映模型真正看到的 prompt 形态，包括动态上下文、激活的 Skill
    # 和摘要结果。
    if resolved_app_config.token_usage.enabled:
        middlewares.append(TokenUsageMiddleware())

    # TitleMiddleware 从第一次完整交互中生成用户可见的 thread title。
    # 它会写 thread/title 状态，所以放在 MemoryMiddleware 之前：记忆更新应该看到
    # 最终 assistant 回复，标题生成流程也不应被异步记忆入队延后。
    middlewares.append(TitleMiddleware(app_config=resolved_app_config))

    # MemoryMiddleware 不同步改写当前模型上下文，而是把最终 user/assistant 交互
    # 入队给后台做记忆抽取。agent_name 用来区分 custom agent 专属记忆；
    # None 表示默认/全局 Agent 记忆。
    middlewares.append(MemoryMiddleware(agent_name=agent_name, memory_config=resolved_app_config.memory))

    # ViewImageMiddleware 在模型调用前把图片引用展开成 base64 内容。
    # 它根据已解析出的本次 run 模型判断是否启用，而不是根据配置里的默认模型判断，
    # 因为调用方可以为当前 run 覆盖 model_name。
    model_config = resolved_app_config.get_model_config(model_name) if model_name else None
    if model_config is not None and model_config.supports_vision:
        middlewares.append(ViewImageMiddleware())

    # DeferredToolFilterMiddleware 会隐藏较重的 MCP tool schema，直到 tool_search
    # 将其提升。deferred catalog 在 Skill allowed-tools 过滤后构建，promotion
    # 存在 ThreadState.promoted 中，因此持久化 promotion 会绑定 catalog hash，
    # 避免 MCP/config 漂移后暴露成另一个工具。
    if deferred_setup is not None and deferred_setup.deferred_names:
        from deerflow.agents.middlewares.deferred_tool_filter_middleware import DeferredToolFilterMiddleware

        middlewares.append(DeferredToolFilterMiddleware(deferred_setup.deferred_names, deferred_setup.catalog_hash))

    # SubagentLimitMiddleware 是 task 工具的保护层。prompt 会告诉模型最大并行
    # subagent 数量，但真正的强制执行在这里：模型输出过多 task tool call 时，
    # 多余调用会在执行前被截掉。
    subagent_enabled = cfg.get("subagent_enabled", False)
    if subagent_enabled:
        max_concurrent_subagents = cfg.get("max_concurrent_subagents", 3)
        middlewares.append(SubagentLimitMiddleware(max_concurrent=max_concurrent_subagents))

    # LoopDetectionMiddleware 观察重复 tool-call 模式；当模型陷入循环时，强制转成
    # 文本回答。它故意放得比较靠后：此时 tool schema、subagent 限制以及
    # image/deferred-tool 上下文都已确定，循环检测看到的是更接近真实的模型意图。
    loop_detection_config = resolved_app_config.loop_detection
    if loop_detection_config.enabled:
        middlewares.append(LoopDetectionMiddleware.from_config(loop_detection_config))

    # 自定义 middleware 插在靠后的位置，让扩展作者可以观察接近最终的模型/工具行为，
    # 但仍早于最后的澄清中断。它们不应替代上面的基础运行链；基础链负责 DeerFlow
    # 的 thread/sandbox/tool 安全不变量。
    if custom_middlewares:
        middlewares.extend(custom_middlewares)

    # SafetyFinishReasonMiddleware：当供应商因安全原因截断响应时，阻止后续工具执行。
    # 它注册在 custom middlewares 之后，是为了利用 LangChain after_model 的反向派发：
    # Safety 会先运行并清空 tool_calls，然后再进入 Loop/Subagent 统计，避免额外误报。
    # 细节见 safety_finish_reason_middleware.py 的 docstring。
    safety_config = resolved_app_config.safety_finish_reason
    if safety_config.enabled:
        middlewares.append(SafetyFinishReasonMiddleware.from_config(safety_config))

    # ClarificationMiddleware 必须最后执行。当模型调用 ask_clarification 时，
    # 它会把这次调用转换成图中断/结束条件，而不是普通工具结果。放在最后可以保证
    # safety、loop、自定义 middleware 先检查或规范化模型输出，再中断本次 run。
    middlewares.append(ClarificationMiddleware())
    return middlewares


def _available_skill_names(agent_config, is_bootstrap: bool) -> set[str] | None:
    """返回当前 Agent 作用域内的 Skill 白名单。

    Skill 可见性既影响 system prompt 中展示哪些 Skill，
    也影响 `allowed-tools` 工具白名单。bootstrap 只允许创建 Agent 所需
    的最小 Skill；custom agent 如果声明了 skills，就把 lead_agent 收窄成
    该 agent 的专属能力面。
    """
    if is_bootstrap:
        return set(_BOOTSTRAP_SKILL_NAMES)
    if agent_config and agent_config.skills is not None:
        return set(agent_config.skills)
    return None


def _load_enabled_skills_for_tool_policy(available_skills: set[str] | None, *, app_config: AppConfig) -> list[Skill]:
    """加载参与工具策略过滤的已启用 Skills。

    工具不是在 `get_available_tools()` 后直接暴露给模型。
    这里先把当前 agent 可见且启用的 Skills 找出来，再交给
    `filter_tools_by_skill_allowed_tools()`。因此“工具已注册”和“对话中可用”
    是两回事，中间隔着 Skill 策略。
    """
    try:
        from deerflow.agents.lead_agent.prompt import get_enabled_skills_for_config

        skills = get_enabled_skills_for_config(app_config)
    except Exception:
        logger.exception("Failed to load skills for allowed-tools policy")
        raise

    if available_skills is None:
        return skills
    return [skill for skill in skills if skill.name in available_skills]


def make_lead_agent(config: RunnableConfig):
    """LangGraph 图工厂，签名需要兼容 LangGraph Server。

    这是 LangGraph 配置文件里暴露的工厂入口。它只做一件事：
    从运行态配置里取 request-scoped `app_config`，然后委托给 `_make_lead_agent`
    完成真正装配。保持这个函数薄，是为了兼容 LangGraph Server 的调用约定。
    """
    runtime_config = _get_runtime_config(config)
    runtime_app_config = runtime_config.get("app_config")
    return _make_lead_agent(config, app_config=runtime_app_config or get_app_config())


def _make_lead_agent(config: RunnableConfig, *, app_config: AppConfig):
    """为一次 run 组装具体的 LangChain/LangGraph Agent。

    默认 Agent、custom Agent、bootstrap Agent 都走这个工厂。
    区别不在于换一套图，而在于运行态 `agent_name/is_bootstrap` 触发不同的
    SOUL、Skill 白名单、tool group、特殊工具和 prompt。最终统一落到
    `create_agent(model, tools, middleware, system_prompt, ThreadState)`。

    这也是理解 DeerFlow Agent 构建的主线：
    1. 读取本次 run 的运行态参数；
    2. 根据 agent_name 读取 custom agent 的持久化配置；
    3. 解析最终模型，并校验 thinking/vision 等模型能力；
    4. 准备 trace metadata 和 callbacks；
    5. 先加载候选工具，再用 Skill allowed-tools 做二次过滤；
    6. 处理 deferred MCP tools；
    7. 把模型、工具、middleware、prompt、ThreadState 交给 create_agent。
    """
    # 这些导入放在函数内部，是为了避开模块初始化阶段的循环依赖：
    # tools 会依赖 config、sandbox、MCP、subagents 等多块能力，而 lead_agent
    # 又会被 runtime worker 在创建图时导入。延迟到真正构建 Agent 时再导入，
    # 可以让配置和工具系统先完成初始化。
    from deerflow.tools import get_available_tools
    from deerflow.tools.builtins import setup_agent, update_agent
    from deerflow.tools.builtins.tool_search import assemble_deferred_tools

    # RunnableConfig 里既可能有旧式 configurable，也可能有 LangGraph 新式
    # context。这里合并成一份 cfg，后续所有“本次 run 怎么跑”的判断都从这里取。
    cfg = _get_runtime_config(config)
    resolved_app_config = app_config

    # 这些都是 run 级开关，不是全局配置：
    # - thinking/reasoning_effort 影响模型调用参数；
    # - model_name 允许本次 run 临时换模型；
    # - is_plan_mode 决定是否挂 TodoMiddleware；
    # - subagent_enabled 决定是否暴露 task 工具；
    # - is_bootstrap 决定是否进入创建 custom agent 的最小能力路径；
    # - agent_name 决定是否加载 custom agent 的 config/SOUL/tool_groups/skills。
    thinking_enabled = cfg.get("thinking_enabled", True)
    reasoning_effort = cfg.get("reasoning_effort", None)
    requested_model_name: str | None = cfg.get("model_name") or cfg.get("model")
    is_plan_mode = cfg.get("is_plan_mode", False)
    subagent_enabled = cfg.get("subagent_enabled", False)
    max_concurrent_subagents = cfg.get("max_concurrent_subagents", 3)
    is_bootstrap = cfg.get("is_bootstrap", False)
    agent_name = validate_agent_name(cfg.get("agent_name"))

    # Custom Agent 的持久化配置只在非 bootstrap 路径读取。bootstrap 阶段
    # 还没有目标 Agent 的 config/SOUL，因此必须走最小能力面。
    agent_config = load_agent_config(agent_name) if not is_bootstrap else None

    # available_skills 是“当前 Agent 能看见哪些 Skill”的边界：
    # - bootstrap 固定只有 bootstrap Skill；
    # - custom agent 若在 config.yaml 中声明 skills，则只允许这些；
    # - None 表示不额外收窄，使用全局启用 Skill。
    # 这个集合会同时影响 prompt 里的 Skill 列表和下面的工具 allowed-tools 策略。
    available_skills = _available_skill_names(agent_config, is_bootstrap)

    # custom agent 可以在自己的 config.yaml 中声明默认模型。若本次 run 没有
    # 显式传 model_name，就用 agent config 的模型；两者都没有时再用全局默认。
    agent_model_name = agent_config.model if agent_config and agent_config.model else None

    # 最终模型选择顺序：本次 run 显式请求 → custom agent 默认模型 → 全局默认模型。
    # 这一步决定本次 run 的实际模型，也会反过来影响视觉工具、thinking 开关和 trace metadata。
    model_name = _resolve_model_name(requested_model_name or agent_model_name, app_config=resolved_app_config)

    model_config = resolved_app_config.get_model_config(model_name)

    # 这里是模型能力校验。比如某些模型不支持 extended thinking，即使运行态
    # thinking_enabled=True，也要在构建时降级，否则后面的 create_chat_model
    # 会把供应商不支持的参数传下去。
    if model_config is None:
        raise ValueError("No chat model could be resolved. Please configure at least one model in config.yaml or provide a valid 'model_name'/'model' in the request.")
    if thinking_enabled and not model_config.supports_thinking:
        logger.warning(f"Thinking mode is enabled but model '{model_name}' does not support it; fallback to non-thinking mode.")
        thinking_enabled = False

    logger.info(
        "Create Agent(%s) -> thinking_enabled: %s, reasoning_effort: %s, model_name: %s, is_plan_mode: %s, subagent_enabled: %s, max_concurrent_subagents: %s",
        agent_name or "default",
        thinking_enabled,
        reasoning_effort,
        model_name,
        is_plan_mode,
        subagent_enabled,
        max_concurrent_subagents,
    )

    # 这些 metadata 不参与模型推理，主要给 tracing / run journal / 调试使用。
    # 放在 create_agent 前，是因为 tracing callbacks 会在图根读取这些字段，
    # 用来标记本次 run 实际跑的是哪个 agent、哪个模型、哪些 tool group/skills。
    if "metadata" not in config:
        config["metadata"] = {}

    config["metadata"].update(
        {
            "agent_name": agent_name or "default",
            "model_name": model_name or "default",
            "thinking_enabled": thinking_enabled,
            "reasoning_effort": reasoning_effort,
            "is_plan_mode": is_plan_mode,
            "subagent_enabled": subagent_enabled,
            "tool_groups": agent_config.tool_groups if agent_config else None,
            "available_skills": sorted(available_skills) if available_skills is not None else None,
        }
    )

    # tracing callbacks 必须挂在图根 config 上，而不是挂在每个模型对象上。
    # 这样一次 LangGraph run 会形成一棵完整 trace：图、节点、LLM、工具调用都是
    # 子 span。文件顶部的 invariant 也要求本函数内 create_chat_model 都传
    # attach_tracing=False，避免重复 trace 和 session/user 元数据丢失。
    tracing_callbacks = build_tracing_callbacks()
    if tracing_callbacks:
        existing = config.get("callbacks") or []
        if not isinstance(existing, list):
            existing = list(existing)
        config["callbacks"] = [*existing, *tracing_callbacks]

    # Skill policy 位于“工具已加载”和“工具绑定给模型”之间：
    # get_available_tools() 只说明系统候选工具有哪些；这里根据当前 Agent 可见的
    # Skill 读取 allowed-tools，决定哪些候选工具最终能进 create_agent。
    skills_for_tool_policy = _load_enabled_skills_for_tool_policy(available_skills, app_config=resolved_app_config)

    if is_bootstrap:
        # bootstrap 是“创建 custom agent”的特殊阶段。此时目标 Agent 的
        # config.yaml / SOUL.md 可能还不存在，所以不能按 agent_name 加载普通
        # custom agent 配置。这里只额外加入 setup_agent，并把 Skill 限制到
        # bootstrap，确保创建流程稳定、最小化。
        raw_tools = get_available_tools(model_name=model_name, subagent_enabled=subagent_enabled, app_config=resolved_app_config) + [setup_agent]
        filtered = filter_tools_by_skill_allowed_tools(raw_tools, skills_for_tool_policy)

        # deferred MCP tools 必须在 Skill policy 之后组装。这样 tool_search
        # 只能暴露当前 bootstrap Agent 已被允许使用的 MCP 工具 schema。
        final_tools, setup = assemble_deferred_tools(filtered, enabled=resolved_app_config.tool_search.enabled)

        # 这里真正创建 bootstrap Agent 图。注意它仍然使用 ThreadState 和标准
        # middleware 链，只是工具、Skill 和 prompt 被收窄到创建 Agent 所需范围。
        return create_agent(
            model=create_chat_model(name=model_name, thinking_enabled=thinking_enabled, app_config=resolved_app_config, attach_tracing=False),
            tools=final_tools,
            middleware=build_middlewares(
                config,
                model_name=model_name,
                available_skills=set(_BOOTSTRAP_SKILL_NAMES),
                app_config=resolved_app_config,
                deferred_setup=setup,
            ),
            system_prompt=apply_prompt_template(
                subagent_enabled=subagent_enabled,
                max_concurrent_subagents=max_concurrent_subagents,
                available_skills=set(_BOOTSTRAP_SKILL_NAMES),
                app_config=resolved_app_config,
                deferred_names=setup.deferred_names,
            ),
            state_schema=ThreadState,
        )

    # 只有 custom agent 才能看到 update_agent。默认 lead agent 没有 agent_name，
    # 因此不能通过对话修改某个持久化 SOUL.md/config.yaml。
    extra_tools = [update_agent] if agent_name else []

    # 普通路径同时覆盖默认 lead agent 和 custom agent：
    # - 默认 lead agent：agent_config=None，groups=None，读取通用工具组；
    # - custom agent：agent_config 存在，按 tool_groups 收窄候选工具。
    raw_tools = get_available_tools(model_name=model_name, groups=agent_config.tool_groups if agent_config else None, subagent_enabled=subagent_enabled, app_config=resolved_app_config)
    filtered = filter_tools_by_skill_allowed_tools(raw_tools + extra_tools, skills_for_tool_policy)

    # 经过 Skill policy 过滤后的工具列表再进入 deferred-tool 处理。
    # setup.deferred_names 会同时传给 middleware 和 prompt：
    # - middleware 负责真正隐藏/放行 schema；
    # - prompt 只告诉模型有哪些 deferred tool 名称可通过 tool_search 提升。
    final_tools, setup = assemble_deferred_tools(filtered, enabled=resolved_app_config.tool_search.enabled)

    # 最终的普通 Agent 图。这里五个参数分别对应 DeerFlow 的核心拼装结果：
    # model：本次 run 实际使用的模型；
    # tools：经过工具组、Skill policy、deferred 处理后的工具；
    # middleware：运行时行为链；
    # system_prompt：静态 prompt + SOUL + Skill 元数据 + subagent/deferred 指南；
    # ThreadState：图状态 schema，承载 sandbox、thread_data、todos、artifacts 等。
    return create_agent(
        model=create_chat_model(name=model_name, thinking_enabled=thinking_enabled, reasoning_effort=reasoning_effort, app_config=resolved_app_config, attach_tracing=False),
        tools=final_tools,
        middleware=build_middlewares(
            config,
            model_name=model_name,
            agent_name=agent_name,
            available_skills=available_skills,
            app_config=resolved_app_config,
            deferred_setup=setup,
        ),
        system_prompt=apply_prompt_template(
            subagent_enabled=subagent_enabled,
            max_concurrent_subagents=max_concurrent_subagents,
            agent_name=agent_name,
            available_skills=available_skills,
            app_config=resolved_app_config,
            deferred_names=setup.deferred_names,
        ),
        state_schema=ThreadState,
    )
