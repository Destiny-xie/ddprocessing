import logging
from typing import Protocol

from deerflow.skills.types import Skill

logger = logging.getLogger(__name__)


class NamedTool(Protocol):
    name: str


def allowed_tool_names_for_skills(skills: list[Skill]) -> set[str] | None:
    """Return the union of explicit skill allowed-tools declarations.

    None means legacy allow-all behavior. It is returned only when no loaded
    skill declares allowed-tools. Once any skill declares the field, legacy
    skills without the field contribute no tools instead of disabling the
    explicit restrictions from other skills.

    这是 Skill 到工具可见性的转换层。`None` 表示没有 Skill
    参与限制，沿用“工具全可见”的旧行为；一旦有任意 Skill 声明
    `allowed-tools`，就切换到显式白名单模式，避免其他未声明 Skill 把权限
    意外放大。
    """
    if not skills:
        return None

    allowed: set[str] = set()
    has_explicit_declaration = False
    for skill in skills:
        if skill.allowed_tools is None:
            continue
        has_explicit_declaration = True
        if not skill.allowed_tools:
            logger.info("Skill %s declared empty allowed-tools", skill.name)
        allowed.update(skill.allowed_tools)

    if not has_explicit_declaration:
        return None
    return allowed


def filter_tools_by_skill_allowed_tools[ToolT: NamedTool](tools: list[ToolT], skills: list[Skill]) -> list[ToolT]:
    """Apply the current agent's Skill-derived allowed-tools policy.

    lead_agent 在工具注册后调用这里。这个位置很关键：
    config 负责“系统有哪些工具”，Skill policy 负责“当前 Agent/当前 Skill
    允许模型看见哪些工具”。因此测试某个工具是否可用，不能只看
    `get_available_tools()`，还要经过真实 Agent 构建路径。
    """
    allowed = allowed_tool_names_for_skills(skills)
    if allowed is None:
        return tools

    return [tool for tool in tools if tool.name in allowed]
