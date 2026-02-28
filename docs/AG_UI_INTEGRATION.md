# ag-ui 集成说明

## 概述

ag-ui（Agent User Interaction Protocol）是一个标准化 Agent 与前端交互的协议，基于 Microsoft Agent Framework 实现。NanoClaw 项目使用 `agent-framework-ag-ui` 包进行 AG-UI 集成。

## 安装配置

### 安装 agent-framework-ag-ui 包

```bash
pip install agent-framework-ag-ui --pre
```

或使用 uv：

```bash
uv pip install agent-framework-ag-ui --prerelease=allow
```

这将自动安装 `agent-framework-core`、`fastapi` 和 `uvicorn` 作为依赖项。

### 项目依赖配置

```python
install_requires=[
    "agent-framework",
    "agent-framework-ag-ui",
    "azure-identity",
    "fastapi",
    "uvicorn",
]
```

## 核心概念

### 协议基础

- **通信机制**：HTTP POST 发送请求，SSE（Server-Sent Events）流式传输响应
- **请求格式**：`{"messages": [...], "thread_id": "..."}`
- **响应格式**：SSE 事件流，`data: {json}\n\n`
- **会话管理**：通过 threadId 维护对话连续性

### 事件类型

| 事件类型 | 说明 |
|---------|------|
| RUN_STARTED | Agent 开始处理请求 |
| TEXT_MESSAGE_START | 文本消息开始 |
| TEXT_MESSAGE_CONTENT | 文本内容（增量流式） |
| TEXT_MESSAGE_END | 文本消息结束 |
| TOOL_CALL_START | 工具调用开始 |
| TOOL_CALL_ARGS | 工具参数（增量流式） |
| TOOL_CALL_END | 工具调用结束 |
| TOOL_CALL_RESULT | 工具执行结果 |
| STATE_SNAPSHOT | 状态完整快照 |
| STATE_DELTA | 增量状态更新 |
| RUN_FINISHED | 运行完成 |
| RUN_ERROR | 运行错误 |

## AG-UI 服务器

### 基础服务器实现

```python
# nanoclaw/agui/server.py

import os
from agent_framework import Agent
from agent_framework.azure import AzureOpenAIChatClient
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
from azure.identity import AzureCliCredential
from fastapi import FastAPI

endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
deployment_name = os.environ.get("AZURE_OPENAI_DEPLOYMENT_NAME")

if not endpoint:
    raise ValueError("AZURE_OPENAI_ENDPOINT environment variable is required")
if not deployment_name:
    raise ValueError("AZURE_OPENAI_DEPLOYMENT_NAME environment variable is required")

chat_client = AzureOpenAIChatClient(
    credential=AzureCliCredential(),
    endpoint=endpoint,
    deployment_name=deployment_name,
)

agent = Agent(
    name="AGUIAssistant",
    instructions="You are a helpful assistant.",
    chat_client=chat_client,
)

app = FastAPI(title="AG-UI Server")
add_agent_framework_fastapi_endpoint(app, agent, "/")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8888)
```

### 多 Agent 服务器

```python
# nanoclaw/agui/multi_agent_server.py

from agent_framework import Agent
from agent_framework.azure import AzureOpenAIChatClient
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
from fastapi import FastAPI

weather_agent = Agent(name="weather", chat_client=chat_client, instructions="You are a weather assistant.")
finance_agent = Agent(name="finance", chat_client=chat_client, instructions="You are a finance assistant.")

app = FastAPI()

add_agent_framework_fastapi_endpoint(app, weather_agent, "/weather")
add_agent_framework_fastapi_endpoint(app, finance_agent, "/finance")
```

### CORS 配置

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
add_agent_framework_fastapi_endpoint(app, agent, "/")
```

## AG-UI 客户端

### 基础客户端实现

```python
# nanoclaw/agui/client.py

import asyncio
import os
from agent_framework import Agent
from agent_framework_ag_ui import AGUIChatClient

async def main():
    server_url = os.environ.get("AGUI_SERVER_URL", "http://127.0.0.1:8888/")
    print(f"Connecting to AG-UI server at: {server_url}\n")

    chat_client = AGUIChatClient(server_url=server_url)
    agent = Agent(
        name="ClientAgent",
        chat_client=chat_client,
        instructions="You are a helpful assistant.",
    )

    thread = agent.create_session()

    while True:
        message = input("\nUser (:q to quit): ")
        if message.lower() in (":q", "quit"):
            break

        print("\nAssistant: ", end="", flush=True)
        async for update in agent.run(message, session=thread, stream=True):
            if update.text:
                print(update.text, end="", flush=True)
        print()

if __name__ == "__main__":
    asyncio.run(main())
```

### 带工具事件处理的客户端

```python
# nanoclaw/agui/client_with_tools.py

import asyncio
import os
from agent_framework import Agent, ToolCallContent, ToolResultContent
from agent_framework_ag_ui import AGUIChatClient

async def main():
    server_url = os.environ.get("AGUI_SERVER_URL", "http://127.0.0.1:8888/")
    chat_client = AGUIChatClient(server_url=server_url)
    agent = Agent(
        name="ClientAgent",
        chat_client=chat_client,
        instructions="You are a helpful assistant.",
    )
    thread = agent.create_session()

    message = input("\nUser: ")
    async for update in agent.run(message, session=thread, stream=True):
        if update.text:
            print(update.text, end="", flush=True)
        for content in update.contents:
            if isinstance(content, ToolCallContent):
                print(f"\n[Calling tool: {content.name}]")
            elif isinstance(content, ToolResultContent):
                result = content.result if isinstance(content.result, str) else str(content.result)
                print(f"[Tool result: {result}]")

if __name__ == "__main__":
    asyncio.run(main())
```

## 前端工具（Frontend Tools）

前端工具在客户端本地执行，允许 Agent 与用户本地环境交互。

### 定义前端工具

```python
# nanoclaw/agui/tools/frontend.py

from typing import Annotated
from pydantic import BaseModel, Field

class SensorReading(BaseModel):
    temperature: float
    humidity: float
    air_quality_index: int

def read_climate_sensors(
    include_temperature: Annotated[bool, Field(description="Include temperature")] = True,
    include_humidity: Annotated[bool, Field(description="Include humidity")] = True,
) -> SensorReading:
    """读取客户端传感器数据"""
    return SensorReading(
        temperature=22.5 if include_temperature else 0.0,
        humidity=45.0 if include_humidity else 0.0,
        air_quality_index=75,
    )

def get_user_location() -> dict:
    """获取用户 GPS 位置"""
    return {
        "latitude": 52.3676,
        "longitude": 4.9041,
        "accuracy": 10.0,
        "city": "Amsterdam",
    }

FRONTEND_TOOLS = {
    "read_climate_sensors": read_climate_sensors,
    "get_user_location": get_user_location,
}
```

### 前端工具客户端

```python
# nanoclaw/agui/client_with_frontent_tools.py

import asyncio
import json
import os
import httpx
from typing import AsyncIterator

class AGUIClientWithFrontendTools:
    def __init__(self, server_url: str, tools: dict):
        self.server_url = server_url
        self.tools = tools
        self.thread_id = None

    async def send_message(self, message: str) -> AsyncIterator[dict]:
        tool_declarations = []
        for name, func in self.tools.items():
            tool_declarations.append({
                "name": name,
                "description": func.__doc__ or "",
            })

        request_data = {
            "messages": [
                {"role": "system", "content": "You are a helpful assistant with client tools."},
                {"role": "user", "content": message},
            ],
            "tools": tool_declarations,
        }

        if self.thread_id:
            request_data["thread_id"] = self.thread_id

        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST",
                self.server_url,
                json=request_data,
                headers={"Accept": "text/event-stream"},
            ) as response:
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        try:
                            event = json.loads(data)
                            if event.get("type") == "TOOL_CALL_REQUEST":
                                await self._handle_tool_call(event, client)
                            else:
                                yield event
                            if event.get("type") == "RUN_STARTED" and not self.thread_id:
                                self.thread_id = event.get("threadId")
                        except json.JSONDecodeError:
                            continue

    async def _handle_tool_call(self, event: dict, client: httpx.AsyncClient):
        tool_name = event.get("toolName")
        tool_call_id = event.get("toolCallId")
        arguments = event.get("arguments", {})

        print(f"\n[Client Tool Call: {tool_name}]")
        print(f"  Arguments: {arguments}")

        try:
            tool_func = self.tools.get(tool_name)
            if not tool_func:
                raise ValueError(f"Unknown tool: {tool_name}")
            result = tool_func(**arguments)
            if hasattr(result, "model_dump"):
                result = result.model_dump()
            print(f"[Client Tool Result: {result}]")
            await client.post(
                f"{self.server_url}/tool_result",
                json={"tool_call_id": tool_call_id, "result": result},
            )
        except Exception as e:
            print(f"[Tool Error: {e}]")
            await client.post(
                f"{self.server_url}/tool_result",
                json={"tool_call_id": tool_call_id, "error": str(e)},
            )
```

### 前端工具执行流程

1. 客户端向服务器发送工具声明
2. Agent 决定调用前端工具
3. 服务器发送 `TOOL_CALL_REQUEST` 事件
4. 客户端执行工具
5. 客户端通过 POST 提交结果

### 常见用例

- 读取本地传感器数据（GPS、温度）
- 访问客户端存储或首选项
- 执行 UI 操作
- 与设备特定功能交互

## 后端工具（Backend Tools）

后端工具在服务器端执行，结果实时流式传输到客户端。

### 定义后端工具

```python
# nanoclaw/agui/tools/backend.py

from typing import Annotated, Any
from agent_framework import tool
from pydantic import Field

@tool
def get_weather(
    location: Annotated[str, Field(description="The city")],
) -> str:
    """获取指定位置的天气"""
    return f"The weather in {location} is sunny with 22°C."

@tool
def search_restaurants(
    location: Annotated[str, Field(description="The city to search in")],
    cuisine: Annotated[str, Field(description="Type of cuisine")] = "any",
) -> dict[str, Any]:
    """搜索餐厅"""
    return {
        "location": location,
        "cuisine": cuisine,
        "results": [
            {"name": "The Golden Fork", "rating": 4.5, "price": "$$"},
            {"name": "Bella Italia", "rating": 4.2, "price": "$$$"},
        ],
    }
```

### 带工具的服务器

```python
# nanoclaw/agui/server_with_tools.py

from agent_framework import Agent
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
from nanoclaw.agui.tools.backend import get_weather, search_restaurants

agent = Agent(
    name="TravelAssistant",
    instructions="You are a helpful travel assistant. Use available tools.",
    chat_client=chat_client,
    tools=[get_weather, search_restaurants],
)

app = FastAPI()
add_agent_framework_fastapi_endpoint(app, agent, "/")
```

### 类组织工具

```python
# nanoclaw/agui/tools/weather.py

from typing import Annotated
from agent_framework import tool
from pydantic import Field

class WeatherTools:
    def __init__(self, api_key: str):
        self.api_key = api_key

    @tool
    def get_current_weather(
        self,
        location: Annotated[str, Field(description="The city.")],
    ) -> str:
        """获取当前位置的天气"""
        return f"Current weather in {location}: Sunny, 22°C"

    @tool
    def get_forecast(
        self,
        location: Annotated[str, Field(description="The city.")],
        days: Annotated[int, Field(description="Number of days")] = 3,
    ) -> dict:
        """获取天气预报"""
        return {"location": location, "days": days, "forecast": [...]}

weather_tools = WeatherTools(api_key="your-api-key")
agent = Agent(
    name="WeatherAgent",
    chat_client=chat_client,
    tools=[
        weather_tools.get_current_weather,
        weather_tools.get_forecast,
    ],
)
```

### 工具事件流

```
TOOL_CALL_START: {"type": "TOOL_CALL_START", "toolCallId": "call_abc123", "toolCallName": "get_weather"}
TOOL_CALL_ARGS:   {"type": "TOOL_CALL_ARGS", "toolCallId": "call_abc123", "delta": "{\"location\": \"Paris\"}"}
TOOL_CALL_END:    {"type": "TOOL_CALL_END", "toolCallId": "call_abc123"}
TOOL_CALL_RESULT: {"type": "TOOL_CALL_RESULT", "toolCallId": "call_abc123", "content": "The weather in Paris is..."}
```

## 状态管理（State Management）

状态管理实现客户端与服务器之间的双向同步。

### 定义状态模型

```python
# nanoclaw/agui/state/models.py

from enum import Enum
from pydantic import BaseModel, Field

class SkillLevel(str, Enum):
    BEGINNER = "Beginner"
    INTERMEDIATE = "Intermediate"
    ADVANCED = "Advanced"

class Ingredient(BaseModel):
    icon: str = Field(..., description="Emoji icon")
    name: str = Field(..., description="Ingredient name")
    amount: str = Field(..., description="Amount")

class Recipe(BaseModel):
    title: str
    skill_level: SkillLevel
    cooking_time: str
    ingredients: list[Ingredient]
    instructions: list[str]
```

### 状态更新工具

```python
# nanoclaw/agui/state/tools.py

from agent_framework import tool

@tool
def update_recipe(recipe: Recipe) -> str:
    """更新食谱

    必须写入完整的食谱，包括所有字段，即使只修改少量内容。
    """
    return "Recipe updated."
```

### 带状态管理的服务器

```python
# nanoclaw/agui/server_with_state.py

from agent_framework_ag_ui import (
    AgentFrameworkAgent,
    RecipeConfirmationStrategy,
    add_agent_framework_fastapi_endpoint,
)

recipe_agent = AgentFrameworkAgent(
    agent=agent,
    name="RecipeAgent",
    description="Creates and modifies recipes with streaming state updates",
    state_schema={
        "recipe": {"type": "object", "description": "The current recipe"}
    },
    predict_state_config={
        "recipe": {"tool": "update_recipe", "tool_argument": "recipe"}
    },
    confirmation_strategy=RecipeConfirmationStrategy(),
)

app = FastAPI()
add_agent_framework_fastapi_endpoint(app, recipe_agent, "/")
```

### 状态事件

**STATE_SNAPSHOT**：
```json
{
    "type": "STATE_SNAPSHOT",
    "snapshot": {
        "recipe": {
            "title": "Classic Pasta Carbonara",
            "skill_level": "Intermediate",
            "ingredients": [...]
        }
    }
}
```

**STATE_DELTA**：
```json
{
    "type": "STATE_DELTA",
    "delta": [
        {"op": "replace", "path": "/recipe", "value": {...}}
    ]
}
```

### 确认策略

```python
from agent_framework_ag_ui import (
    DefaultConfirmationStrategy,
    RecipeConfirmationStrategy,
    DocumentWriterConfirmationStrategy,
    TaskPlannerConfirmationStrategy,
)
```

### 带审批工作流

```python
recipe_agent = AgentFrameworkAgent(
    agent=agent,
    state_schema={"recipe": {"type": "object"}},
    predict_state_config={"recipe": {"tool": "update_recipe", "tool_argument": "recipe"}},
    require_confirmation=True,
    confirmation_strategy=RecipeConfirmationStrategy(),
)
```

## 配置与环境变量

### 服务器配置

```bash
export AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
export AZURE_OPENAI_DEPLOYMENT_NAME="gpt-4o-mini"
```

### 客户端配置

```bash
export AGUI_SERVER_URL="http://127.0.0.1:8888/"
```

## 运行

### 运行服务器

```bash
python -m nanoclaw.agui.server
# 或
uvicorn nanoclaw.agui.server:app --host 127.0.0.1 --port 8888
```

### 运行客户端

```bash
python -m nanoclaw.agui.client
```

### 测试服务器

```bash
curl -N http://127.0.0.1:8888/ \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{"messages": [{"role": "user", "content": "Hello"}]}'
```

## 安全考虑

### 信任边界

- **最终用户（不受信任）**：仅提供有限的定义输入
- **受信任的前端服务器**：在最终用户与 AG-UI 服务器之间调解
- **AG-UI 服务器（受信任）**：处理经过验证的协议消息

### 潜在威胁

1. 消息列表注入
2. 客户端工具注入
3. 状态注入
4. 上下文注入

### 防御策略

- 输入验证和清理
- 敏感数据筛选
- 会话安全管理（加密安全的会话 ID）
- 工具权限检查
- 状态验证

## 最佳实践

1. 使用异步接口（async/await）
2. 合理配置环境变量
3. 使用 Azure 身份验证（AzureCliCredential）
4. 处理流式响应
5. 线程管理用于会话连续性
6. 错误处理
7. 工具使用 Pydantic 模型验证
8. 状态使用类型安全的 Pydantic 模型
