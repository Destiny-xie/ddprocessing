"""DDProcessing Agent 工厂函数。

专属装配，复用 Harness 的模型、工具、prompt、middleware 和 tracing 能力。
领域内容通过 SOUL.md 注入，领域中间件通过 custom_middlewares 挂载。
"""

from __future__ import annotations

import logging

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
from deerflow.config.agents_config import load_agent_config, validate_agent_name
from deerflow.config.app_config import AppConfig, get_app_config
from deerflow.models import create_chat_model
from deerflow.skills.tool_policy import filter_tools_by_skill_allowed_tools
from deerflow.tools.builtins.tool_search import assemble_deferred_tools
from deerflow.tracing import build_tracing_callbacks

from .constants import AGENT_NAME
from .middlewares import BoundaryGuardMiddleware, ConfirmationMiddleware
from .registration import ensure_ddprocessing_agent_registered
from .state import DDProcessingState

logger = logging.getLogger(__name__)


def _ensure_ddprocessing_agent_name(config: RunnableConfig) -> str:
    """强制本工厂加载 DDProcessing 的 custom-agent config。"""
    cfg = _get_runtime_config(config)
    agent_name = validate_agent_name(cfg.get("agent_name") or AGENT_NAME)
    if agent_name != AGENT_NAME:
        logger.warning("DDProcessing factory received agent_name=%s; forcing %s", agent_name, AGENT_NAME)
    for container_name in ("configurable", "context"):
        container = config.setdefault(container_name, {})
        if isinstance(container, dict):
            container["agent_name"] = AGENT_NAME
    return AGENT_NAME


def make_ddprocessing_agent(config: RunnableConfig, *, app_config: AppConfig | None = None):
    """创建 DDProcessing Agent 图。

    复用 Harness 的 build_middlewares、apply_prompt_template、assemble_deferred_tools
    等公开 API，只注入 DDProcessing 专属的 state_schema 和领域中间件。
    """
    from deerflow.tools import get_available_tools

    resolved_app_config = app_config or get_app_config()
    cfg = _get_runtime_config(config)
    agent_name = _ensure_ddprocessing_agent_name(config)
    ensure_ddprocessing_agent_registered()
    agent_config = load_agent_config(agent_name)
    available_skills = _available_skill_names(agent_config, is_bootstrap=False)

    # ── 运行态参数 ──
    thinking_enabled = cfg.get("thinking_enabled", True)
    reasoning_effort = cfg.get("reasoning_effort", None)
    requested_model_name: str | None = cfg.get("model_name") or cfg.get("model")
    subagent_enabled = cfg.get("subagent_enabled", False)
    max_concurrent_subagents = cfg.get("max_concurrent_subagents", 3)

    # ── 模型解析 ──
    agent_model_name = agent_config.model if agent_config and agent_config.model else None
    model_name = _resolve_model_name(requested_model_name or agent_model_name, app_config=resolved_app_config)

    model_config = resolved_app_config.get_model_config(model_name)
    if model_config is None:
        raise ValueError("No chat model could be resolved. Please configure at least one model in config.yaml.")
    if thinking_enabled and not model_config.supports_thinking:
        logger.warning("Thinking mode is enabled but model '%s' does not support it; fallback to non-thinking mode.", model_name)
        thinking_enabled = False

    logger.info(
        "Create DDProcessing Agent -> thinking_enabled: %s, model_name: %s, subagent_enabled: %s",
        thinking_enabled,
        model_name,
        subagent_enabled,
    )

    # ── Tracing 元数据 ──
    config.setdefault("metadata", {}).update(
        {
            "agent_name": agent_name,
            "model_name": model_name or "default",
            "thinking_enabled": thinking_enabled,
            "reasoning_effort": reasoning_effort,
            "subagent_enabled": subagent_enabled,
            "tool_groups": agent_config.tool_groups if agent_config else None,
            "available_skills": sorted(available_skills) if available_skills is not None else None,
            "state_schema": "DDProcessingState",
        }
    )

    tracing_callbacks = build_tracing_callbacks()
    if tracing_callbacks:
        existing = config.get("callbacks") or []
        if not isinstance(existing, list):
            existing = list(existing)
        config["callbacks"] = [*existing, *tracing_callbacks]

    # ── 工具加载 + Skill 过滤 + deferred 处理 ──
    skills_for_tool_policy = _load_enabled_skills_for_tool_policy(available_skills, app_config=resolved_app_config)
    raw_tools = get_available_tools(
        model_name=model_name,
        groups=agent_config.tool_groups if agent_config else ["ddprocessing", "file:read"],
        subagent_enabled=subagent_enabled,
        app_config=resolved_app_config,
    )
    filtered = filter_tools_by_skill_allowed_tools(raw_tools, skills_for_tool_policy)
    final_tools, setup = assemble_deferred_tools(filtered, enabled=resolved_app_config.tool_search.enabled)

    # ── 模型 ──
    model = create_chat_model(
        name=model_name,
        thinking_enabled=thinking_enabled,
        reasoning_effort=reasoning_effort,
        app_config=resolved_app_config,
        attach_tracing=False,
    )

    # ── 系统提示词（复用 Harness 模板，SOUL 自动注入） ──
    system_prompt = apply_prompt_template(
        subagent_enabled=subagent_enabled,
        max_concurrent_subagents=max_concurrent_subagents,
        agent_name=agent_name,
        available_skills=available_skills,
        app_config=resolved_app_config,
        deferred_names=setup.deferred_names,
    )

    # ── 中间件链（复用 Harness + DDProcessing 领域中间件） ──
    middlewares = build_middlewares(
        config,
        model_name=model_name,
        agent_name=agent_name,
        custom_middlewares=[BoundaryGuardMiddleware(model_name=model_name), ConfirmationMiddleware()],
        available_skills=available_skills,
        app_config=resolved_app_config,
        deferred_setup=setup,
    )

    # ── 创建 Agent 图 ──
    return create_agent(
        model=model,
        tools=final_tools,
        middleware=middlewares,
        system_prompt=system_prompt,
        state_schema=DDProcessingState,
        name=agent_name,
    )
