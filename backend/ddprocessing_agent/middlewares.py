"""DDProcessing Agent 领域中间件。

包含：
- BoundaryGuardMiddleware: 钻孔领域边界识别，拦截无关请求
- ConfirmationMiddleware: 写操作确认拦截，校验 confirmation_id
"""

from __future__ import annotations

import json
import logging
import pathlib
from typing import override

import pandas as pd
from langchain.agents.middleware import AgentMiddleware
from langchain.agents.middleware.types import ToolCallRequest
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.config import get_config
from langgraph.runtime import Runtime

from app.ddprocessing.repositories.dataset_repository import _find_in_user_uploads
from deerflow.models import create_chat_model

from .state import DDProcessingState

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════════
# BoundaryGuardMiddleware
# ═══════════════════════════════════════════════════════════════════════════════

_BOREHOLE_KEYWORDS = [
    "钻孔",
    "钻探",
    "孔号",
    "hole_id",
    "from_depth",
    "to_depth",
    "sample_length",
    "core_length",
    "total_depth",
    "品位",
    "au_grade",
    "金品位",
    "g/t",
    "化验",
    "样品",
    "检出限",
    "岩性",
    "lithology",
    "蚀变",
    "alteration",
    "质控",
    "检测",
    "修复",
    "深度重叠",
    "间隙",
    "样长",
    "fatal",
    "矿化",
    "mineralization",
    "成矿",
    "勘探",
    "地质",
    "矿产",
    "数据画像",
    "统计",
    "分组",
    "厚度",
    "分箱",
    "围岩",
    "T006",
    "T007",
    "有利度",
    "打包",
    "导出",
    "成果",
    "ZIP",
    "下载",
    "地层",
    "构造",
    "矿床",
    "矿石",
    "岩石",
    "矿物",
    "脉",
    "断层",
    "储量",
    "采矿",
    "选矿",
    "测量",
]

_BOREHOLE_COLUMNS = [
    "hole_id",
    "from_depth",
    "to_depth",
    "sample_length",
    "au_grade",
    "lithology",
    "core_length",
    "total_depth",
]

_PASS_THROUGH_MESSAGES = {"", "你好", "hi", "hello", "谢谢", "thanks", "/help", "/new"}

_CLASSIFY_PROMPT = """你是一个钻孔数据领域的边界检测器。
判断用户问题是否与钻孔/矿产勘探/地质领域相关。

属于钻孔领域（放行）：
- 钻孔数据处理：数据画像、质控检测、矿化识别、特征分析、统计分析、成果打包
- 钻孔数据提问：对工具参数、用法、分析结果的询问
- 地质知识问答：钻探技术、矿产勘探、岩性蚀变、品位分析、矿化理论等地矿专业知识
- 上传了钻孔 CSV 文件并请求分析（即使措辞模糊，如"看看这个数据"）

不属于钻孔领域（拦截）：
- 创作类：写诗、写歌、写文章、写小说、写代码、画图等（即使主题涉及地质也不行）
- 闲聊类：日常聊天、问候寒暄、情感倾诉
- 无关任务：翻译、编程 debug、股票分析、天气预报、菜谱等
- 与地矿完全无关的通用知识问答（如"怎么学英语""推荐电脑配置"）

关键判断：问题是否围绕钻孔/地矿专业领域，而非问题的形式。
"钻探方法有哪些" → 放行；"帮我写首关于钻探的诗" → 拦截。

用户问题: {user_text}
上传文件名: {file_names}

返回 JSON: {{"is_borehole_related": true/false, "reason": "简短原因"}}"""


class BoundaryGuardMiddleware(AgentMiddleware):
    """每轮对话前检查用户问题和上传文件是否属于钻孔领域。"""

    def __init__(self, model_name: str | None = None):
        super().__init__()
        self._model_name = model_name

    def _quick_check(self, user_text: str, uploaded_files: list[str]) -> bool:
        if user_text.strip().lower() in _PASS_THROUGH_MESSAGES:
            return True
        text_lower = user_text.lower()
        if any(kw.lower() in text_lower for kw in _BOREHOLE_KEYWORDS):
            return True
        for file_path in uploaded_files:
            if self._has_borehole_columns(file_path):
                return True
        return False

    @staticmethod
    def _has_borehole_columns(file_path: str) -> bool:
        try:
            p = pathlib.Path(file_path)
            if not p.exists():
                resolved = _find_in_user_uploads(pathlib.Path(file_path).name)
                if resolved is None:
                    return False
                p = resolved
            df = pd.read_csv(p, nrows=2)
            columns_lower = {c.strip().lower() for c in df.columns}
            return any(c in columns_lower for c in _BOREHOLE_COLUMNS)
        except Exception:
            return False

    def _llm_classify(self, user_text: str, file_names: list[str]) -> bool:
        try:
            model = create_chat_model(name=self._model_name, thinking_enabled=False, attach_tracing=False)
            prompt = _CLASSIFY_PROMPT.format(
                user_text=user_text[:2000],
                file_names=json.dumps(file_names, ensure_ascii=False),
            )
            parent_config = get_config()
            config: RunnableConfig = {
                **parent_config,
                "run_name": "boundary_guard",
                "tags": [*parent_config.get("tags", []), "boundary_guard"],
            }
            response = model.invoke(prompt, config=config)
            content = getattr(response, "content", "")
            text = str(content).strip()
            if text.startswith("```"):
                lines = text.split("\n")
                text = "\n".join(lines[1:-1] if lines[-1].startswith("```") else lines[1:])
            result = json.loads(text)
            return bool(result.get("is_borehole_related", True))
        except Exception:
            logger.exception("Boundary guard LLM classification failed")
            return True

    @staticmethod
    def _extract_last_user_message(state: dict) -> str:
        messages = state.get("messages", [])
        for msg in reversed(messages):
            if getattr(msg, "type", None) != "human":
                continue
            additional = getattr(msg, "additional_kwargs", {}) or {}
            if additional.get("hide_from_ui"):
                continue
            content = getattr(msg, "content", "")
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                return " ".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
        return ""

    @staticmethod
    def _extract_uploaded_files(state: dict) -> list[str]:
        files = state.get("uploaded_files", []) or []
        if not isinstance(files, list):
            return []
        paths: list[str] = []
        for f in files:
            if isinstance(f, dict):
                p = f.get("path", "")
                if p:
                    paths.append(str(p))
            elif isinstance(f, str) and f:
                paths.append(f)
        return paths

    @staticmethod
    def _build_rejection() -> dict:
        return {
            "messages": [
                HumanMessage(
                    content=(
                        "<system-reminder>"
                        "用户的问题或上传文件与钻孔数据处理无关。"
                        "请礼貌地拒绝回答，并告知用户本 Agent 仅处理钻孔数据相关任务，"
                        "包括：数据画像、质控检测、矿化识别、特征分析和成果打包。"
                        "请用户上传钻孔相关的 CSV 文件或提出钻孔数据处理相关的问题。"
                        "</system-reminder>"
                    ),
                    additional_kwargs={"hide_from_ui": True},
                )
            ]
        }

    @override
    def before_agent(self, state: dict, runtime: Runtime) -> dict | None:
        user_text = self._extract_last_user_message(state)
        uploaded_files = self._extract_uploaded_files(state)

        if self._quick_check(user_text, uploaded_files):
            logger.debug("Boundary guard: quick check passed, allowing")
            return None

        file_names = [pathlib.Path(f).name for f in uploaded_files]
        parent = get_config()
        has_callbacks = bool(parent.get("callbacks"))
        logger.info(
            "Boundary guard: invoking LLM classifier (parent_config has callbacks=%s, keys=%s)",
            has_callbacks,
            sorted(k for k in parent.keys() if k != "callbacks"),
        )
        is_borehole = self._llm_classify(user_text, file_names)
        if is_borehole:
            logger.info("Boundary guard: LLM classified as borehole-related, allowing")
            return None
        logger.info("Boundary guard: LLM classified as out-of-domain, blocking")
        return self._build_rejection()


# ═══════════════════════════════════════════════════════════════════════════════
# ConfirmationMiddleware
# ═══════════════════════════════════════════════════════════════════════════════

_CONFIRMATION_REQUIRED_TOOLS = {
    "build_delivery_package",
    "apply_auto_fix_tool",
    "quarantine_selected_rows_tool",
}


class ConfirmationMiddleware(AgentMiddleware[DDProcessingState]):
    """写操作确认拦截中间件。

    需要 confirmation_id 的工具在执行前，middleware 会校验：
    1. confirmation_id 有效且未被使用
    2. action_type 与当前工具匹配
    未通过时返回中文错误提示，阻止实际操作。
    """

    state_schema = DDProcessingState

    def _validate_confirmation(self, request: ToolCallRequest) -> ToolMessage | None:
        tool_name = request.tool_call.get("name", "")
        if tool_name not in _CONFIRMATION_REQUIRED_TOOLS:
            return None

        args = request.tool_call.get("args", {})
        given_id = args.get("confirmation_id", "")

        if not given_id:
            from app.ddprocessing.repositories.confirmation_repository import find_pending_confirmation

            pending = find_pending_confirmation(tool_name)
            if pending is None:
                return ToolMessage(
                    content=f"没有待确认的 {tool_name} 操作。请先调用 preview_* 工具。",
                    tool_call_id=request.tool_call.get("id", ""),
                    name=tool_name,
                )
            given_id = pending.confirmation_id
            request.tool_call["args"]["confirmation_id"] = given_id

        from app.ddprocessing.repositories.confirmation_repository import load_confirmation

        try:
            pending = load_confirmation(given_id)
        except FileNotFoundError:
            return ToolMessage(
                content=f"confirmation_id {given_id[:8]}... 不存在或已过期。请重新调用 preview_* 工具。",
                tool_call_id=request.tool_call.get("id", ""),
                name=tool_name,
            )
        except ValueError as e:
            return ToolMessage(
                content=str(e),
                tool_call_id=request.tool_call.get("id", ""),
                name=tool_name,
            )

        if pending.action_type != tool_name:
            return ToolMessage(
                content=f"confirmation_id 的 action_type 为 {pending.action_type}，当前工具为 {tool_name}，不匹配。",
                tool_call_id=request.tool_call.get("id", ""),
                name=tool_name,
            )

        if pending.consumed:
            return ToolMessage(
                content=f"confirmation_id {given_id[:8]}... 已被使用，不可重复执行。",
                tool_call_id=request.tool_call.get("id", ""),
                name=tool_name,
            )

        return None

    def wrap_tool_call(self, request: ToolCallRequest, handler):
        error = self._validate_confirmation(request)
        if error is not None:
            return error
        return handler(request)

    async def awrap_tool_call(self, request: ToolCallRequest, handler):
        error = self._validate_confirmation(request)
        if error is not None:
            return error
        return await handler(request)
