"""ag-ui 核心数据结构集成"""
from typing import Dict, Any


class Context:
    """上下文对象"""
    def __init__(self, description: str = "", value: str = "{}"):
        self.description = description
        self.value = value


class Message:
    """消息对象"""
    def __init__(self, role: str = "user", content: str = ""):
        self.role = role
        self.content = content


class Tool:
    """工具对象"""
    def __init__(self, name: str = "", description: str = "", parameters: Dict[str, Any] = None):
        self.name = name
        self.description = description
        self.parameters = parameters or {}


class State:
    """状态对象"""
    def __init__(self, agent_id: str = "", data: Dict[str, Any] = None):
        self.agent_id = agent_id
        self.data = data or {}


class RunAgentInput:
    """运行 Agent 输入"""
    def __init__(self, messages: list = None, thread_id: str = None):
        self.messages = messages or []
        self.thread_id = thread_id


def agui_context_from_dict(data: dict) -> Context:
    """从字典创建 Context 对象"""
    return Context(
        description=data.get("description", ""),
        value=data.get("value", "{}")
    )


def agui_message_from_dict(data: dict) -> Message:
    """从字典创建 Message 对象"""
    return Message(
        role=data.get("role", "user"),
        content=data.get("content", "")
    )


def agui_tool_from_dict(data: dict) -> Tool:
    """从字典创建 Tool 对象"""
    return Tool(
        name=data.get("name", ""),
        description=data.get("description", ""),
        parameters=data.get("parameters", {})
    )


def agui_state_from_dict(data: dict) -> State:
    """从字典创建 State 对象"""
    return State(
        agent_id=data.get("agent_id", ""),
        data=data.get("data", {})
    )


__all__ = [
    "RunAgentInput",
    "Message",
    "Context",
    "Tool",
    "State",
    "agui_context_from_dict",
    "agui_message_from_dict",
    "agui_tool_from_dict",
    "agui_state_from_dict",
]
