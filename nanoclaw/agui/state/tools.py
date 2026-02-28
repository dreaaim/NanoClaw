"""状态更新工具"""
from agent_framework import tool
from .models import Recipe, AgentState


@tool
def update_recipe(recipe: Recipe) -> str:
    """更新食谱

    必须写入完整的食谱，包括所有字段，即使只修改少量内容。
    """
    return "Recipe updated."


@tool
def update_user_preferences(
    theme: str = "light",
    language: str = "zh-CN",
    notifications: bool = True
) -> str:
    """更新用户偏好"""
    return "User preferences updated."


@tool
def update_agent_state(state: AgentState) -> str:
    """更新完整的 Agent 状态"""
    return "Agent state updated."


@tool
def clear_agent_state() -> str:
    """清除 Agent 状态"""
    return "Agent state cleared."


__all__ = [
    "update_recipe",
    "update_user_preferences",
    "update_agent_state",
    "clear_agent_state"
]