"""Agent 引擎：模块路由 + 工具调用循环 + 会话记忆落库。

run() 是异步生成器，产出 SSE 事件：
  module     模块已确定/切换
  tool_start / tool_result  工具调用过程
  delta      最终回答增量
  message    完整回答（含 message_id）
  error      错误
"""
from typing import AsyncIterator

from app.agent.router import ModuleRouter
from app.agent.skills import module_skill
from app.agent.tools import ToolRegistry, build_default_registry
from app.config import settings
from app.llm.client import LLMClient
from app.store.sessions import SessionStore


class AgentEngine:
    def __init__(
        self,
        llm: LLMClient,
        store: SessionStore,
        router: ModuleRouter | None = None,
        registry: ToolRegistry | None = None,
    ) -> None:
        self.llm = llm
        self.store = store
        self.router = router or ModuleRouter()
        self.registry = registry or build_default_registry()

    async def run(
        self,
        session_id: str,
        user_text: str,
        model_override: str | None = None,
        store_user: bool = True,
    ) -> AsyncIterator[dict]:
        session = self.store.get_or_404(session_id)

        # 1. 模块路由：显式切换优先，其次任务式判断；general 时保持会话现有模块（粘性）
        switch = self.router.detect_switch(user_text)
        module = switch or self.router.classify(user_text)
        if module == "general" and session["module"]:
            module = session["module"]
        if module != session["module"]:
            self.store.set_module(session_id, module)
            yield {"type": "module", "module": module}

        # 2. 用户消息落库（重新生成时已存在，跳过）
        if store_user:
            self.store.append_message(session_id, "user", user_text)

        # 3. 组装消息：核心提示词 + 语言指令 + 当前模块技能 + 历史（含刚追加的用户消息）
        messages: list[dict] = [{"role": "system", "content": settings.system_prompt}]
        from app.core.runtime import get_runtime

        if get_runtime().language == "en":
            messages.append(
                {"role": "system", "content": "Language requirement: please always respond in English."}
            )
        skill = module_skill(module)
        if skill:
            messages.append({"role": "system", "content": skill})
        messages.extend(self.store.messages_for_llm(session_id, settings.session_max_messages))

        model = {"chat": self.llm.chat_model, "reasoner": self.llm.reasoner_model}.get(
            model_override or "chat"
        )
        tools = self.registry.specs()
        rounds = 0
        final = ""

        try:
            while True:
                resp = await self.llm.chat_complete(messages, model=model, tools=tools)
                if not resp.tool_calls:
                    final = resp.content
                    break
                if rounds >= settings.agent_max_tool_rounds:
                    final = "（工具调用轮数已达上限，请简化请求或稍后重试）"
                    break
                for tc in resp.tool_calls:
                    yield {"type": "tool_start", "tool": tc.name, "arguments": tc.arguments}
                    result = self.registry.execute(tc.name, tc.arguments)
                    yield {"type": "tool_result", "tool": tc.name, "summary": result[:300]}
                    messages.append(
                        {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": tc.id,
                                    "type": "function",
                                    "function": {"name": tc.name, "arguments": tc.arguments},
                                }
                            ],
                        }
                    )
                    messages.append(
                        {"role": "tool", "tool_call_id": tc.id, "content": result}
                    )
                rounds += 1
        except Exception as exc:  # noqa: BLE001 —— 转成 SSE error 事件
            yield {"type": "error", "detail": f"{type(exc).__name__}: {exc}"}
            return

        if not final:
            final = "（抱歉，模型没有返回内容，请重试或换一种问法）"

        for ch in final:
            yield {"type": "delta", "content": ch}
        message_id = self.store.append_message(session_id, "assistant", final)["id"]
        yield {"type": "message", "content": final, "message_id": message_id}
