"""
Orchestrator Agent — coordinates all specialist agents.
Decomposes tasks, assigns work, monitors progress, handles failures.
"""

from typing import Dict, List, Optional
import autogen
import time
from agents.base_agent import BaseAgent, AgentResult, AgentMessage


ORCHESTRATOR_SYSTEM_MESSAGE = """You are an enterprise AI orchestrator. Your job is to:
1. Decompose complex tasks into subtasks
2. Assign subtasks to the right specialist agent
3. Validate outputs before passing to the next agent
4. Handle failures gracefully — retry or escalate
5. Produce a final structured summary

Always think step by step. State which agent you are delegating to and why.
Be concise. Flag any compliance or data quality issues immediately.
"""


class OrchestratorAgent(BaseAgent):
    """
    Master orchestrator that coordinates specialist agents.
    Uses a GroupChat to manage multi-agent conversations.
    """

    def __init__(self, llm_config: Dict, specialist_agents: List[BaseAgent]):
        super().__init__(
            name="Orchestrator",
            system_message=ORCHESTRATOR_SYSTEM_MESSAGE,
            llm_config=llm_config,
            max_consecutive_auto_reply=10,
        )
        self.specialists = {agent.name: agent for agent in specialist_agents}
        self._user_proxy = self._build_user_proxy()

    def _build_user_proxy(self) -> autogen.UserProxyAgent:
        return autogen.UserProxyAgent(
            name="UserProxy",
            human_input_mode="NEVER",
            max_consecutive_auto_reply=0,
            code_execution_config={"work_dir": "./workspace", "use_docker": False},
        )

    def _build_group_chat(self, agents: List) -> autogen.GroupChat:
        return autogen.GroupChat(
            agents=[self._user_proxy, self._agent] + agents,
            messages=[],
            max_round=12,
            speaker_selection_method="auto",
        )

    def run(self, task: str, context: Dict = None) -> AgentResult:
        """
        Run a task across all specialist agents.
        Returns structured result with full message history.
        """
        start = time.time()
        self.log(f"Task received: {task}", role="orchestrator")

        context_str = ""
        if context:
            context_str = f"\n\nContext:\n{context}"

        specialist_list = [a.agent for a in self.specialists.values()]
        group_chat = self._build_group_chat(specialist_list)
        manager = autogen.GroupChatManager(
            groupchat=group_chat,
            llm_config=self.llm_config,
        )

        try:
            self._user_proxy.initiate_chat(
                manager,
                message=f"{task}{context_str}",
            )

            messages = [
                AgentMessage(role=m["role"], content=m["content"])
                for m in group_chat.messages
                if m.get("content")
            ]

            duration = (time.time() - start) * 1000
            return AgentResult(
                success=True,
                output=group_chat.messages[-1].get("content", ""),
                messages=messages,
                duration_ms=round(duration, 2),
            )

        except Exception as e:
            self.log(f"Workflow failed: {str(e)}", role="error")
            return AgentResult(
                success=False,
                output=None,
                messages=self.message_history,
                error=str(e),
                duration_ms=(time.time() - start) * 1000,
            )
