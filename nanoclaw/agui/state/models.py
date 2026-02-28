"""状态模型定义"""
from enum import Enum
from pydantic import BaseModel, Field
from typing import List, Optional


class SkillLevel(str, Enum):
    """技能水平"""
    BEGINNER = "Beginner"
    INTERMEDIATE = "Intermediate"
    ADVANCED = "Advanced"


class Ingredient(BaseModel):
    """食材"""
    icon: str = Field(..., description="Emoji icon")
    name: str = Field(..., description="Ingredient name")
    amount: str = Field(..., description="Amount")


class Recipe(BaseModel):
    """食谱"""
    title: str
    skill_level: SkillLevel
    cooking_time: str
    ingredients: List[Ingredient]
    instructions: List[str]


class UserPreferences(BaseModel):
    """用户偏好"""
    theme: str = Field(default="light", description="UI theme")
    language: str = Field(default="zh-CN", description="Language")
    notifications: bool = Field(default=True, description="Enable notifications")


class AgentState(BaseModel):
    """Agent 状态"""
    recipe: Optional[Recipe] = None
    user_preferences: Optional[UserPreferences] = None
    conversation_history: List[dict] = Field(default_factory=list, description="Conversation history")
    current_task: Optional[str] = None


__all__ = [
    "SkillLevel",
    "Ingredient",
    "Recipe",
    "UserPreferences",
    "AgentState"
]