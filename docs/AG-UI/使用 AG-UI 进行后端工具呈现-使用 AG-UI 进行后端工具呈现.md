---
标题: "使用 AG-UI 进行后端工具呈现"
链接: "https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/backend-tool-rendering?pivots=programming-language-python"
作者: "[[moonbox3]]"
创建时间: "2026-02-28T16:11:23+08:00"
摘要: "本文指导开发者如何在 Microsoft 代理框架中通过 AG-UI 实现服务器端函数工具的定义、执行及其结果的实时流式传输。"
tags:
---
#摘要
本教程详细介绍了如何向 AG-UI 代理添加后端函数工具（支持 C# 和 Python）。这些工具在服务器端执行，其调用过程和结果会实时流式传输到客户端。内容涵盖了环境配置、服务器与客户端的实现代码、工具事件的处理以及最佳开发实践。
# 关键要素
- **定义**：后端工具在服务器上运行，由 AI 代理根据需求调用，结果实时推送到客户端。
- **技术栈**：支持 .NET 8.0+ (C#) 和 Python 3.10+ 环境。
- **核心组件**：C# 使用 `AIFunctionFactory` 创建工具；Python 使用 `@tool` 装饰器定义工具。
- **实时交互**：客户端通过监视 `FunctionCallContent` 和 `FunctionResultContent` 等事件来跟踪工具执行进度。
- **安全性与一致性**：服务器端执行确保了敏感操作的安全，并保证所有客户端共享相同的工具逻辑。

-------


本教程介绍如何将函数工具添加到 AG-UI 代理。 函数工具是代理可以调用的自定义 Python 函数来执行特定任务，例如检索数据、执行计算或与外部系统交互。 使用 AG-UI，这些工具在后端执行，其结果会自动流式传输到客户端。

## 先决条件

在开始之前，请确保已完成 [入门](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/getting-started) 教程并具有：

- Python 3.10 或更高版本
- `agent-framework-ag-ui` 安装
- 已配置 Azure OpenAI 服务
- 基本了解 AG-UI 服务器和客户端设置

## 什么是后端工具渲染？

后端工具呈现意味着：

- 函数工具在服务器上定义
- AI 代理决定何时调用这些工具
- 在服务器端（后端）运行的工具
- 工具调用事件和结果实时流式传输到客户端
- 客户端接收有关工具执行进度的更新

此方法提供：

- **安全性** ：敏感操作会在服务器上执行
- **一致性** ：所有客户端都使用相同的工具实现
- **透明度** ：客户端可以显示工具执行进度
- **灵活性** ：在不更改客户端代码的情况下更新工具

## 创建函数工具

### 基本功能工具

可以使用修饰器将任何 Python 函数转换为工具 `@tool` ：

```python
from typing import Annotated
from pydantic import Field
from agent_framework import tool

@tool
def get_weather(
    location: Annotated[str, Field(description="The city")],
) -> str:
    """Get the current weather for a location."""
    # In a real application, you would call a weather API
    return f"The weather in {location} is sunny with a temperature of 22°C."
```

### 关键概念

- **`@tool` 修饰器** ：将函数标记为可用于代理
- **类型注释** ：提供参数的类型信息
- **`Annotated` 和 `Field`** ：添加说明以帮助代理了解参数
- **Docstring** ：描述函数的作用（帮助代理决定何时使用它）
- **返回值** ：结果返回到代理（并流式传输到客户端）

### 多功能工具

可以提供多个工具，为代理提供更多功能：

```python
from typing import Any
from agent_framework import tool

@tool
def get_weather(
    location: Annotated[str, Field(description="The city.")],
) -> str:
    """Get the current weather for a location."""
    return f"The weather in {location} is sunny with a temperature of 22°C."

@tool
def get_forecast(
    location: Annotated[str, Field(description="The city.")],
    days: Annotated[int, Field(description="Number of days to forecast")] = 3,
) -> dict[str, Any]:
    """Get the weather forecast for a location."""
    return {
        "location": location,
        "days": days,
        "forecast": [
            {"day": 1, "weather": "Sunny", "high": 24, "low": 18},
            {"day": 2, "weather": "Partly cloudy", "high": 22, "low": 17},
            {"day": 3, "weather": "Rainy", "high": 19, "low": 15},
        ],
    }
```

下面是使用函数工具的完整服务器实现：

```python
"""AG-UI server with backend tool rendering."""

import os
from typing import Annotated, Any

from agent_framework import Agent, tool
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
import openai
from fastapi import FastAPI
from pydantic import Field

# Define function tools
@tool
def get_weather(
    location: Annotated[str, Field(description="The city")],
) -> str:
    """Get the current weather for a location."""
    # Simulated weather data
    return f"The weather in {location} is sunny with a temperature of 22°C."

@tool
def search_restaurants(
    location: Annotated[str, Field(description="The city to search in")],
    cuisine: Annotated[str, Field(description="Type of cuisine")] = "any",
) -> dict[str, Any]:
    """Search for restaurants in a location."""
    # Simulated restaurant data
    return {
        "location": location,
        "cuisine": cuisine,
        "results": [
            {"name": "The Golden Fork", "rating": 4.5, "price": "$$"},
            {"name": "Bella Italia", "rating": 4.2, "price": "$$$"},
            {"name": "Spice Garden", "rating": 4.7, "price": "$$"},
        ],
    }

# Read required configuration
api_key = os.environ.get("OPENAI_API_KEY")
model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable is required")

openai.api_key = api_key

class OpenAIChatClient:
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model
    
    def get_response(self, messages, stream=False, **kwargs):
        if stream:
            return openai.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=True,
                **kwargs
            )
        else:
            return openai.chat.completions.create(
                model=self.model,
                messages=messages,
                **kwargs
            )

chat_client = OpenAIChatClient(api_key=api_key, model=model)

# Create agent with tools
agent = Agent(
    name="TravelAssistant",
    instructions="You are a helpful travel assistant. Use the available tools to help users plan their trips.",
    chat_client=chat_client,
    tools=[get_weather, search_restaurants],
)

# Create FastAPI app
app = FastAPI(title="AG-UI Travel Assistant")
add_agent_framework_fastapi_endpoint(app, agent, "/")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8888)
```

## 了解工具事件

代理调用工具时，客户端会收到多个事件：

### 工具调用事件

```python
# 1. TOOL_CALL_START - Tool execution begins
{
    "type": "TOOL_CALL_START",
    "toolCallId": "call_abc123",
    "toolCallName": "get_weather"
}

# 2. TOOL_CALL_ARGS - Tool arguments (may stream in chunks)
{
    "type": "TOOL_CALL_ARGS",
    "toolCallId": "call_abc123",
    "delta": "{\"location\": \"Paris, France\"}"
}

# 3. TOOL_CALL_END - Arguments complete
{
    "type": "TOOL_CALL_END",
    "toolCallId": "call_abc123"
}

# 4. TOOL_CALL_RESULT - Tool execution result
{
    "type": "TOOL_CALL_RESULT",
    "toolCallId": "call_abc123",
    "content": "The weather in Paris, France is sunny with a temperature of 22°C."
}
```

## 增强的工具事件客户端

这里有一个使用 `AGUIChatClient` 来显示工具执行的增强客户端：

```python
"""AG-UI client with tool event handling."""

import asyncio
import os

from agent_framework import Agent, ToolCallContent, ToolResultContent
from agent_framework_ag_ui import AGUIChatClient

async def main():
    """Main client loop with tool event display."""
    server_url = os.environ.get("AGUI_SERVER_URL", "http://127.0.0.1:8888/")
    print(f"Connecting to AG-UI server at: {server_url}\n")

    # Create AG-UI chat client
    chat_client = AGUIChatClient(server_url=server_url)

    # Create agent with the chat client
    agent = Agent(
        name="ClientAgent",
        chat_client=chat_client,
        instructions="You are a helpful assistant.",
    )

    # Get a thread for conversation continuity
    thread = agent.create_session()

    try:
        while True:
            message = input("\nUser (:q or quit to exit): ")
            if not message.strip():
                continue

            if message.lower() in (":q", "quit"):
                break

            print("\nAssistant: ", end="", flush=True)
            async for update in agent.run(message, session=thread, stream=True):
                # Display text content
                if update.text:
                    print(f"\033[96m{update.text}\033[0m", end="", flush=True)

                # Display tool calls and results
                for content in update.contents:
                    if isinstance(content, ToolCallContent):
                        print(f"\n\033[95m[Calling tool: {content.name}]\033[0m")
                    elif isinstance(content, ToolResultContent):
                        result_text = content.result if isinstance(content.result, str) else str(content.result)
                        print(f"\033[94m[Tool result: {result_text}]\033[0m")

            print("\n")

    except KeyboardInterrupt:
        print("\n\nExiting...")
    except Exception as e:
        print(f"\n\033[91mError: {e}\033[0m")

if __name__ == "__main__":
    asyncio.run(main())
```

在增强的服务器和客户端正在运行的情况下：

```
User (:q or quit to exit): What's the weather like in Paris and suggest some Italian restaurants?

[Run Started]
[Tool Call: get_weather]
[Tool Result: The weather in Paris, France is sunny with a temperature of 22°C.]
[Tool Call: search_restaurants]
[Tool Result: {"location": "Paris", "cuisine": "Italian", "results": [...]}]
Based on the current weather in Paris (sunny, 22°C) and your interest in Italian cuisine,
I'd recommend visiting Bella Italia, which has a 4.2 rating. The weather is perfect for
outdoor dining!
[Run Finished]
```

## 工具实现最佳做法

在工具中优雅地处理错误：

```python
@tool
def get_weather(
    location: Annotated[str, Field(description="The city.")],
) -> str:
    """Get the current weather for a location."""
    try:
        # Call weather API
        result = call_weather_api(location)
        return f"The weather in {location} is {result['condition']} with temperature {result['temp']}°C."
    except Exception as e:
        return f"Unable to retrieve weather for {location}. Error: {str(e)}"
```

### 丰富的返回类型

适当时返回结构化数据：

```python
@tool
def analyze_sentiment(
    text: Annotated[str, Field(description="The text to analyze")],
) -> dict[str, Any]:
    """Analyze the sentiment of text."""
    # Perform sentiment analysis
    return {
        "text": text,
        "sentiment": "positive",
        "confidence": 0.87,
        "scores": {
            "positive": 0.87,
            "neutral": 0.10,
            "negative": 0.03,
        },
    }
```

### 描述性文档

提供明确的说明，以帮助代理了解何时使用工具：

```python
@tool
def book_flight(
    origin: Annotated[str, Field(description="Departure city and airport code, e.g., 'New York, JFK'")],
    destination: Annotated[str, Field(description="Arrival city and airport code, e.g., 'London, LHR'")],
    date: Annotated[str, Field(description="Departure date in YYYY-MM-DD format")],
    passengers: Annotated[int, Field(description="Number of passengers")] = 1,
) -> dict[str, Any]:
    """
    Book a flight for specified passengers from origin to destination.

    This tool should be used when the user wants to book or reserve airline tickets.
    Do not use this for searching flights - use search_flights instead.
    """
    # Implementation
    pass
```

## 具有类的工具组织

对于相关工具，请在类中组织它们：

```python
from agent_framework import tool

class WeatherTools:
    """Collection of weather-related tools."""

    def __init__(self, api_key: str):
        self.api_key = api_key

    @tool
    def get_current_weather(
        self,
        location: Annotated[str, Field(description="The city.")],
    ) -> str:
        """Get current weather for a location."""
        # Use self.api_key to call API
        return f"Current weather in {location}: Sunny, 22°C"

    @tool
    def get_forecast(
        self,
        location: Annotated[str, Field(description="The city.")],
        days: Annotated[int, Field(description="Number of days")] = 3,
    ) -> dict[str, Any]:
        """Get weather forecast for a location."""
        # Use self.api_key to call API
        return {"location": location, "forecast": [...]}

# Create tools instance
weather_tools = WeatherTools(api_key="your-api-key")

# Create agent with class-based tools
agent = Agent(
    name="WeatherAgent",
    instructions="You are a weather assistant.",
    chat_client=AzureOpenAIChatClient(...),
    tools=[
        weather_tools.get_current_weather,
        weather_tools.get_forecast,
    ],
)
```

现在你了解后端工具的渲染后，你可以：

- **[创建高级工具](https://learn.microsoft.com/zh-cn/agent-framework/agents/tools/function-tools)** ：详细了解如何使用 Agent Framework 创建函数工具

## 其他资源

- [AG-UI 概述](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/)
- [AG-UI 入门](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/getting-started)
- [函数工具教程](https://learn.microsoft.com/zh-cn/agent-framework/agents/tools/function-tools)