---
标题: "使用 AG-UI 进行状态管理"
链接: "https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/state-management?pivots=programming-language-python"
作者: "[[moonbox3]]"
创建时间: "2026-02-28T16:14:13+08:00"
摘要: "本教程介绍了如何利用 AG-UI 实现代理与客户端之间的实时、双向、结构化状态同步及预测性 UI 更新。"
tags:
---
#摘要
本文详细介绍了如何使用 AG-UI 在 Microsoft 代理框架中实现状态管理，支持客户端与服务器之间的双向同步。内容涵盖了状态模型的定义、预测性状态更新（乐观 UI）、状态事件（快照与增量）的处理，并提供了 C# 和 Python 的完整实现示例、最佳做法及人工介入（Human-in-the-loop）的集成方案。
# 关键要素
- **双向同步**：客户端和服务器维护同步的状态视图，均可发起更新。
- **实时更新**：通过 `STATE_SNAPSHOT` 和 `STATE_DELTA` 事件流式传输更改。
- **预测性更新**：在 LLM 生成工具参数时即可实时更新 UI，无需等待工具执行完毕。
- **结构化验证**：利用 JSON 架构（C#）或 Pydantic 模型（Python）确保数据一致性。
- **多语言支持**：提供 C# 中间件实现和 Python 的 `AgentFrameworkAgent` 封装示例。
- **交互策略**：支持自定义确认策略（如食谱、文档编辑）和审批工作流。

-------
本教程介绍如何使用 AG-UI 实现状态管理，从而在客户端和服务器之间启用状态的双向同步。 这对于生成交互式应用程序（如生成 UI、实时仪表板或协作体验）至关重要。

## 先决条件

在开始之前，请确保了解：

- [AG-UI 入门](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/getting-started)
- [后端工具渲染](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/backend-tool-rendering)

## 什么是状态管理？

AG-UI 中的状态管理实现：

- **共享状态** ：客户端和服务器都维护应用程序状态的同步视图
- **双向同步** ：可以从客户端或服务器更新状态
- **实时更新** ：使用状态事件立即流式传输更改
- **预测更新** ：当 LLM 生成工具参数时的状态更新流（预期界面）
- **结构化数据** ：状态遵循 JSON 架构进行验证

### 用例

状态管理的价值体现在：

- **生成 UI** ：基于代理控制状态生成 UI 组件
- **表单生成** ：代理在收集信息时填充表单字段
- **进度跟踪** ：显示多步骤操作的实时进度
- **交互式仪表板** ：在代理处理数据时显示更新的数据
- **协作编辑** ：多个用户看到一致的状态更新

## 定义状态模型

首先，为状态结构定义 Pydantic 模型。 这可确保类型安全和验证：

```python
from enum import Enum
from pydantic import BaseModel, Field

class SkillLevel(str, Enum):
    """The skill level required for the recipe."""
    BEGINNER = "Beginner"
    INTERMEDIATE = "Intermediate"
    ADVANCED = "Advanced"

class CookingTime(str, Enum):
    """The cooking time of the recipe."""
    FIVE_MIN = "5 min"
    FIFTEEN_MIN = "15 min"
    THIRTY_MIN = "30 min"
    FORTY_FIVE_MIN = "45 min"
    SIXTY_PLUS_MIN = "60+ min"

class Ingredient(BaseModel):
    """An ingredient with its details."""
    icon: str = Field(..., description="Emoji icon representing the ingredient (e.g., 🥕)")
    name: str = Field(..., description="Name of the ingredient")
    amount: str = Field(..., description="Amount or quantity of the ingredient")

class Recipe(BaseModel):
    """A complete recipe."""
    title: str = Field(..., description="The title of the recipe")
    skill_level: SkillLevel = Field(..., description="The skill level required")
    special_preferences: list[str] = Field(
        default_factory=list, description="Dietary preferences (e.g., Vegetarian, Gluten-free)"
    )
    cooking_time: CookingTime = Field(..., description="The estimated cooking time")
    ingredients: list[Ingredient] = Field(..., description="Complete list of ingredients")
    instructions: list[str] = Field(..., description="Step-by-step cooking instructions")
```

## 状态模式

定义状态架构以指定状态的结构和类型：

```python
state_schema = {
    "recipe": {"type": "object", "description": "The current recipe"},
}
```

## 预测状态更新

将预测状态更新工具的参数流式传输到状态中，当 LLM 生成这些参数时，从而启用乐观 UI 更新。

```python
predict_state_config = {
    "recipe": {"tool": "update_recipe", "tool_argument": "recipe"},
}
```

此配置将 `recipe` 状态字段映射到 `recipe` 工具的参数 `update_recipe` 。 当代理调用该工具时，参数会实时流式传输到状态，因为 LLM 生成它们。

## 定义状态更新工具

创建接受 Pydantic 模型的工具函数：

```python
from agent_framework import tool

@tool
def update_recipe(recipe: Recipe) -> str:
    """Update the recipe with new or modified content.

    You MUST write the complete recipe with ALL fields, even when changing only a few items.
    When modifying an existing recipe, include ALL existing ingredients and instructions plus your changes.
    NEVER delete existing data - only add or modify.

    Args:
        recipe: The complete recipe object with all details

    Returns:
        Confirmation that the recipe was updated
    """
    return "Recipe updated."
```

## 使用状态管理创建代理

下面是使用状态管理的完整服务器实现：

```python
"""AG-UI server with state management."""

from agent_framework import Agent
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
import openai
from fastapi import FastAPI

# Create the chat agent with tools
agent = Agent(
    name="recipe_agent",
    instructions="""You are a helpful recipe assistant that creates and modifies recipes.

    CRITICAL RULES:
    1. You will receive the current recipe state in the system context
    2. To update the recipe, you MUST use the update_recipe tool
    3. When modifying a recipe, ALWAYS include ALL existing data plus your changes in the tool call
    4. NEVER delete existing ingredients or instructions - only add or modify
    5. After calling the tool, provide a brief conversational message (1-2 sentences)

    When creating a NEW recipe:
    - Provide all required fields: title, skill_level, cooking_time, ingredients, instructions
    - Use actual emojis for ingredient icons (🥕 🧄 🧅 🍅 🌿 🍗 🥩 🧀)
    - Leave special_preferences empty unless specified
    - Message: "Here's your recipe!" or similar

    When MODIFYING or IMPROVING an existing recipe:
    - Include ALL existing ingredients + any new ones
    - Include ALL existing instructions + any new/modified ones
    - Update other fields as needed
    - Message: Explain what you improved (e.g., "I upgraded the ingredients to premium quality")
    - When asked to "improve", enhance with:
      * Better ingredients (upgrade quality, add complementary flavors)
      * More detailed instructions
      * Professional techniques
      * Adjust skill_level if complexity changes
      * Add relevant special_preferences

    Example improvements:
    - Upgrade "chicken" → "organic free-range chicken breast"
    - Add herbs: basil, oregano, thyme
    - Add aromatics: garlic, shallots
    - Add finishing touches: lemon zest, fresh parsley
    - Make instructions more detailed and professional
    """,
    chat_client=OpenAIChatClient(api_key=api_key, model=model),
    tools=[update_recipe],
)

# Wrap agent with state management
recipe_agent = AgentFrameworkAgent(
    agent=agent,
    name="RecipeAgent",
    description="Creates and modifies recipes with streaming state updates",
    state_schema={
        "recipe": {"type": "object", "description": "The current recipe"},
    },
    predict_state_config={
        "recipe": {"tool": "update_recipe", "tool_argument": "recipe"},
    },
    confirmation_strategy=RecipeConfirmationStrategy(),
)

# Create FastAPI app
app = FastAPI(title="AG-UI Recipe Assistant")
add_agent_framework_fastapi_endpoint(app, recipe_agent, "/")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8888)
```

### 关键概念

- **Pydantic 模型** ：使用类型安全性和验证定义结构化状态
- **状态架构** ：指定状态字段类型的简单格式
- **预测状态配置** ：将状态字段映射到流式处理更新的工具参数
- **状态注入** ：当前状态自动注入为系统消息以提供上下文
- **完整更新** ：工具必须写入完整状态，而不仅仅是增量
- **确认策略** ：为您的领域（例如食谱、文档、任务规划等）自定义审批消息。

## 了解状态事件

### 状态快照事件

工具完成时发出的当前状态的完整快照：

```json
{
    "type": "STATE_SNAPSHOT",
    "snapshot": {
        "recipe": {
            "title": "Classic Pasta Carbonara",
            "skill_level": "Intermediate",
            "special_preferences": ["Authentic Italian"],
            "cooking_time": "30 min",
            "ingredients": [
                {"icon": "🍝", "name": "Spaghetti", "amount": "400g"},
                {"icon": "🥓", "name": "Guanciale or bacon", "amount": "200g"},
                {"icon": "🥚", "name": "Egg yolks", "amount": "4"},
                {"icon": "🧀", "name": "Pecorino Romano", "amount": "100g grated"},
                {"icon": "🧂", "name": "Black pepper", "amount": "To taste"}
            ],
            "instructions": [
                "Bring a large pot of salted water to boil",
                "Cut guanciale into small strips and fry until crispy",
                "Beat egg yolks with grated Pecorino and black pepper",
                "Cook spaghetti until al dente",
                "Reserve 1 cup pasta water, then drain pasta",
                "Remove pan from heat, add hot pasta to guanciale",
                "Quickly stir in egg mixture, adding pasta water to create creamy sauce",
                "Serve immediately with extra Pecorino and black pepper"
            ]
        }
    }
}
```

### 状态增量事件

使用 JSON Patch 格式的增量状态更新，作为 LLM 流工具参数发出：

```json
{
    "type": "STATE_DELTA",
    "delta": [
        {
            "op": "replace",
            "path": "/recipe",
            "value": {
                "title": "Classic Pasta Carbonara",
                "skill_level": "Intermediate",
                "cooking_time": "30 min",
                "ingredients": [
                    {"icon": "🍝", "name": "Spaghetti", "amount": "400g"}
                ],
                "instructions": ["Bring a large pot of salted water to boil"]
            }
        }
    ]
}
```

## 客户端实现

该 `agent_framework_ag_ui` 包提供 `AGUIChatClient` 用于连接到 AG-UI 服务器，使 Python 客户端的体验与.NET 相媲美。

```python
"""AG-UI client with state management."""

import asyncio
import json
import os
from typing import Any

import jsonpatch
from agent_framework import Agent, Message, Role
from agent_framework_ag_ui import AGUIChatClient

async def main():
    """Example client with state tracking."""
    server_url = os.environ.get("AGUI_SERVER_URL", "http://127.0.0.1:8888/")
    print(f"Connecting to AG-UI server at: {server_url}\n")

    # Create AG-UI chat client
    chat_client = AGUIChatClient(server_url=server_url)

    # Wrap with Agent for convenient API
    agent = Agent(
        name="ClientAgent",
        chat_client=chat_client,
        instructions="You are a helpful assistant.",
    )

    # Get a thread for conversation continuity
    thread = agent.create_session()

    # Track state locally
    state: dict[str, Any] = {}

    try:
        while True:
            message = input("\nUser (:q to quit, :state to show state): ")
            if not message.strip():
                continue

            if message.lower() in (":q", "quit"):
                break

            if message.lower() == ":state":
                print(f"\nCurrent state: {json.dumps(state, indent=2)}")
                continue

            print()
            # Stream the agent response with state
            async for update in agent.run(message, session=thread, stream=True):
                # Handle text content
                if update.text:
                    print(update.text, end="", flush=True)

                # Handle state updates
                for content in update.contents:
                    # STATE_SNAPSHOT events come as DataContent with application/json
                    if hasattr(content, 'media_type') and content.media_type == 'application/json':
                        # Parse state snapshot
                        state_data = json.loads(content.data.decode() if isinstance(content.data, bytes) else content.data)
                        state = state_data
                        print("\n[State Snapshot Received]")

                    # STATE_DELTA events are handled similarly
                    # Apply JSON Patch deltas to maintain state
                    if hasattr(content, 'delta') and content.delta:
                        patch = jsonpatch.JsonPatch(content.delta)
                        state = patch.apply(state)
                        print("\n[State Delta Applied]")

            print(f"\n\nCurrent state: {json.dumps(state, indent=2)}")
            print()

    except KeyboardInterrupt:
        print("\n\nExiting...")

if __name__ == "__main__":
    # Install dependencies: pip install agent-framework-ag-ui jsonpatch --pre
    asyncio.run(main())
```

### 主要优势

由 `AGUIChatClient` 提供：

- **简化的连接** ：自动处理 HTTP/SSE 通信
- **线程管理** ：用于聊天连续性的内置线程 ID 跟踪
- **代理集成** ：与熟悉的 API 无缝集成 `Agent`
- **状态处理** ：从服务器自动分析状态事件
- **与.NET 一致** ：跨语言的一致体验

## 使用确认策略

`confirmation_strategy` 参数允许您自定义您域的审批消息：

```python
from agent_framework_ag_ui import RecipeConfirmationStrategy

recipe_agent = AgentFrameworkAgent(
    agent=agent,
    state_schema={"recipe": {"type": "object", "description": "The current recipe"}},
    predict_state_config={"recipe": {"tool": "update_recipe", "tool_argument": "recipe"}},
    confirmation_strategy=RecipeConfirmationStrategy(),
)
```

可用策略：

- `DefaultConfirmationStrategy()` - 任何代理的通用消息
- `RecipeConfirmationStrategy()` - 食谱专用消息
- `DocumentWriterConfirmationStrategy()` - 文档编辑邮件
- `TaskPlannerConfirmationStrategy()` - 任务规划消息

还可以通过继承 `ConfirmationStrategy` 和实现所需的方法创建自定义策略。

在服务器和客户端运行的情况下：

```python
User (:q to quit, :state to show state): I want to make a classic Italian pasta carbonara

[Run Started]
[Calling Tool: update_recipe]
[State Updated]
[State Updated]
[State Updated]
[Tool Result: Recipe updated.]
Here's your recipe!
[Run Finished]

============================================================
CURRENT STATE
============================================================

recipe:
  title: Classic Pasta Carbonara
  skill_level: Intermediate
  special_preferences: ['Authentic Italian']
  cooking_time: 30 min
  ingredients:
    - 🍝 Spaghetti: 400g
    - 🥓 Guanciale or bacon: 200g
    - 🥚 Egg yolks: 4
    - 🧀 Pecorino Romano: 100g grated
    - 🧂 Black pepper: To taste
  instructions:
    1. Bring a large pot of salted water to boil
    2. Cut guanciale into small strips and fry until crispy
    3. Beat egg yolks with grated Pecorino and black pepper
    4. Cook spaghetti until al dente
    5. Reserve 1 cup pasta water, then drain pasta
    6. Remove pan from heat, add hot pasta to guanciale
    7. Quickly stir in egg mixture, adding pasta water to create creamy sauce
    8. Serve immediately with extra Pecorino and black pepper

============================================================
```

## 实际应用中的预测状态更新

使用预测状态更新 `predict_state_config` 时，客户端会在LLM实时生成工具参数的同时，在工具执行之前接收 `STATE_DELTA` 事件：

```json
// Agent starts generating tool call for update_recipe
// Client receives STATE_DELTA events as the recipe argument streams:

// First delta - partial recipe with title
{
  "type": "STATE_DELTA",
  "delta": [{"op": "replace", "path": "/recipe", "value": {"title": "Classic Pasta"}}]
}

// Second delta - title complete with more fields
{
  "type": "STATE_DELTA",
  "delta": [{"op": "replace", "path": "/recipe", "value": {
    "title": "Classic Pasta Carbonara",
    "skill_level": "Intermediate"
  }}]
}

// Third delta - ingredients starting to appear
{
  "type": "STATE_DELTA",
  "delta": [{"op": "replace", "path": "/recipe", "value": {
    "title": "Classic Pasta Carbonara",
    "skill_level": "Intermediate",
    "cooking_time": "30 min",
    "ingredients": [
      {"icon": "🍝", "name": "Spaghetti", "amount": "400g"}
    ]
  }}]
}

// ... more deltas as the LLM generates the complete recipe
```

这使客户端能够实时显示乐观 UI 更新，因为代理正在思考，为用户提供即时反馈。

可以通过设置 `require_confirmation=True` 将状态管理与审批工作流相结合：

```python
recipe_agent = AgentFrameworkAgent(
    agent=agent,
    state_schema={"recipe": {"type": "object", "description": "The current recipe"}},
    predict_state_config={"recipe": {"tool": "update_recipe", "tool_argument": "recipe"}},
    require_confirmation=True,  # Require approval for state changes
    confirmation_strategy=RecipeConfirmationStrategy(),
)
```

启用时：

1. 代理生成工具参数时的状态更新流（通过 `STATE_DELTA` 事件进行预测更新）
2. 代理在执行工具之前请求批准（通过 `FUNCTION_APPROVAL_REQUEST` 事件）
3. 如果已批准，该工具将执行并发出最终状态（通过 `STATE_SNAPSHOT` 事件）
4. 如果拒绝，则丢弃预测状态的更改

## 高级状态模式

### 具有多个字段的复杂状态

可以使用不同的工具管理多个状态字段：

```python
from pydantic import BaseModel

class TaskStep(BaseModel):
    """A single task step."""
    description: str
    status: str = "pending"
    estimated_duration: str = "5 min"

@tool
def generate_task_steps(steps: list[TaskStep]) -> str:
    """Generate task steps for a given task."""
    return f"Generated {len(steps)} steps."

@tool
def update_preferences(preferences: dict[str, Any]) -> str:
    """Update user preferences."""
    return "Preferences updated."

# Configure with multiple state fields
agent_with_multiple_state = AgentFrameworkAgent(
    agent=agent,
    state_schema={
        "steps": {"type": "array", "description": "List of task steps"},
        "preferences": {"type": "object", "description": "User preferences"},
    },
    predict_state_config={
        "steps": {"tool": "generate_task_steps", "tool_argument": "steps"},
        "preferences": {"tool": "update_preferences", "tool_argument": "preferences"},
    },
)
```

### 使用通配符作为工具参数

当工具返回复杂的嵌套数据时，用于 `"*"` 将所有工具参数映射到状态：

```python
@tool
def create_document(title: str, content: str, metadata: dict[str, Any]) -> str:
    """Create a document with title, content, and metadata."""
    return "Document created."

# Map all tool arguments to document state
predict_state_config = {
    "document": {"tool": "create_document", "tool_argument": "*"}
}
```

这会将整个工具调用（所有参数）映射到 `document` 状态字段。

## 最佳做法

定义类型安全的结构化模型：

```python
class Recipe(BaseModel):
    """Use Pydantic models for structured, validated state."""
    title: str
    skill_level: SkillLevel
    ingredients: list[Ingredient]
    instructions: list[str]
```

好处：

- **类型安全性** ：数据类型的自动验证
- **文档** ：字段说明用作文档
- **IDE 支持** ：自动完成和类型检查
- **序列化** ：自动 JSON 转换

### 状态更新完成

始终写入完整状态，而不仅仅是增量：

```python
@tool
def update_recipe(recipe: Recipe) -> str:
    """
    You MUST write the complete recipe with ALL fields.
    When modifying a recipe, include ALL existing ingredients and
    instructions plus your changes. NEVER delete existing data.
    """
    return "Recipe updated."
```

这可确保状态一致性和适当的预测更新。

### 匹配参数名称

确保工具参数名称与配置匹配 `tool_argument` ：

```python
# Tool parameter name
def update_recipe(recipe: Recipe) -> str:  # Parameter name: 'recipe'
    ...

# Must match in predict_state_config
predict_state_config = {
    "recipe": {"tool": "update_recipe", "tool_argument": "recipe"}  # Same name
}
```

### 在说明中提供上下文

包括有关状态管理的详细指南。

```python
agent = Agent(
    instructions="""
    CRITICAL RULES:
    1. You will receive the current recipe state in the system context
    2. To update the recipe, you MUST use the update_recipe tool
    3. When modifying a recipe, ALWAYS include ALL existing data plus your changes
    4. NEVER delete existing ingredients or instructions - only add or modify
    """,
    ...
)
```

### 使用确认策略

为您的域自定义审批消息：

```python
from agent_framework_ag_ui import RecipeConfirmationStrategy

recipe_agent = AgentFrameworkAgent(
    agent=agent,
    confirmation_strategy=RecipeConfirmationStrategy(),  # Domain-specific messages
)
```

现已了解所有核心 AG-UI 功能！ 接下来，您可以执行以下操作：

- 浏览 [Agent Framework 文档](https://learn.microsoft.com/zh-cn/agent-framework/overview/)
- 构建一个完整的应用程序，将所有 AG-UI 功能组合在一起
- 将 AG-UI 服务部署到生产环境

## 其他资源

- [AG-UI 概述](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/)
- [准备开始](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/getting-started)
- [后端工具渲染](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/backend-tool-rendering)