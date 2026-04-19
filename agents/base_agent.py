"""
Base agent class for all specialised agents in the framework.
All agents inherit from this — ensures consistent interface and logging.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime
import autogen


@dataclass
class AgentMessage:
    role: str
    content: str
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict = field(default_factory=dict)


@dataclass
class AgentResult:
    success: bool
    output: Any
    messages: List[AgentMessage]
    tokens_used: int = 0
    duration_ms: float = 0.0
    error: Optional[str] = None


class BaseAgent(ABC):
    """
    Base class for all agents in the multi-agent framework.
    Wraps AutoGen's AssistantAgent with enterprise logging and error handling.
    """

    def __init__(
        self,
        name: str,
        system_message: str,
        llm_config: Dict,
        max_consecutive_auto_reply: int = 5,
    ):
        self.name = name
        self.llm_config = llm_config
        self.message_history: List[AgentMessage] = []

        self._agent = autogen.AssistantAgent(
            name=name,
            system_message=system_message,
            llm_config=llm_config,
            max_consecutive_auto_reply=max_consecutive_auto_reply,
        )

    def log(self, content: str, role: str = "system"):
        self.message_history.append(AgentMessage(role=role, content=content))

    @abstractmethod
    def run(self, task: str, context: Dict = None) -> AgentResult:
        """Execute the agent's primary task. Must be implemented by subclasses."""
        pass

    def reset(self):
        """Reset agent state between workflows."""
        self.message_history.clear()
        self._agent.reset()

    @property
    def agent(self) -> autogen.AssistantAgent:
        return self._agent
