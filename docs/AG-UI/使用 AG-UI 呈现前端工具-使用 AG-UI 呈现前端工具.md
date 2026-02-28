---
标题: "使用 AG-UI 呈现前端工具"
链接: "https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/frontend-tools?pivots=programming-language-python"
作者: "[[moonbox3]]"
创建时间: "2026-02-28T16:12:12+08:00"
摘要: "本文指导开发者如何在 Microsoft 代理框架中使用 AG-UI 客户端定义并运行本地函数，实现 AI 代理与用户本地设备资源的交互。"
tags:
---
#摘要
本教程详细介绍了如何在 AG-UI 客户端中集成前端工具。前端工具是在客户端本地执行的函数，使 AI 代理能够与用户的本地环境交互、访问特定设备数据（如 GPS、传感器）或执行 UI 操作。文中分别针对 C# 和 Python 环境提供了详细的代码示例、注册步骤、通信流程说明以及最佳实践指南。
# 关键要素
- **执行逻辑**：前端工具在客户端定义和执行，由服务器通过协议协调何时调用。
- **应用场景**：读取本地传感器（GPS、温度）、访问客户端存储、执行 UI 操作（更改主题）或调用设备功能。
- **通信机制**：服务器通过 SSE（服务器发送事件）发送 `TOOL_CALL_REQUEST`，客户端执行后通过 POST 返回结果。
- **语言支持**：全面支持 .NET 8.0 (C#) 和 Python 3.10+ 环境。
- **无需服务器修改**：标准 AG-UI 服务器能够自动处理前端工具的编排，无需额外特殊配置。

-------
本教程介绍如何将前端函数工具添加到 AG-UI 客户端。 前端工具是在客户端执行的函数，允许 AI 代理与用户的本地环境交互、访问特定于客户端的数据或执行 UI作。 服务器协调何时调用这些工具，但执行完全发生在客户端上。

## 先决条件

在开始之前，请确保已完成 [入门](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/getting-started) 教程并具有：

- Python 3.10 或更高版本
- `httpx` 为实现 HTTP 客户端功能而安装
- 基本了解 AG-UI 客户端配置
- 已配置 Azure OpenAI 服务

## 什么是前端工具？

前端工具是以下的功能性工具：

- 在客户端上定义和注册
- 在客户端的环境中执行（不在服务器上）
- 允许 AI 代理与特定于客户端的资源进行交互
- 将结果返回给服务器，使代理合并到响应中

常见用例：

- 读取本地传感器数据
- 访问客户端存储或首选项
- 执行 UI操作
- 与设备特定的功能交互

## 创建前端工具

Python 中的前端工具与后端工具定义类似，但注册到客户端：

```python
from typing import Annotated
from pydantic import BaseModel, Field

class SensorReading(BaseModel):
    """Sensor reading from client device."""
    temperature: float
    humidity: float
    air_quality_index: int

def read_climate_sensors(
    include_temperature: Annotated[bool, Field(description="Include temperature reading")] = True,
    include_humidity: Annotated[bool, Field(description="Include humidity reading")] = True,
) -> SensorReading:
    """Read climate sensor data from the client device."""
    # Simulate reading from local sensors
    return SensorReading(
        temperature=22.5 if include_temperature else 0.0,
        humidity=45.0 if include_humidity else 0.0,
        air_quality_index=75,
    )

def change_background_color(color: Annotated[str, Field(description="Color name")] = "blue") -> str:
    """Change the console background color."""
    # Simulate UI change
    print(f"\n🎨 Background color changed to {color}")
    return f"Background changed to {color}"
```

下面是使用前端工具的完整客户端实现：

```python
"""AG-UI client with frontend tools."""

import asyncio
import json
import os
from typing import Annotated, AsyncIterator

import httpx
from pydantic import BaseModel, Field

class SensorReading(BaseModel):
    """Sensor reading from client device."""
    temperature: float
    humidity: float
    air_quality_index: int

# Define frontend tools
def read_climate_sensors(
    include_temperature: Annotated[bool, Field(description="Include temperature")] = True,
    include_humidity: Annotated[bool, Field(description="Include humidity")] = True,
) -> SensorReading:
    """Read climate sensor data from the client device."""
    return SensorReading(
        temperature=22.5 if include_temperature else 0.0,
        humidity=45.0 if include_humidity else 0.0,
        air_quality_index=75,
    )

def get_user_location() -> dict:
    """Get the user's current GPS location."""
    # Simulate GPS reading
    return {
        "latitude": 52.3676,
        "longitude": 4.9041,
        "accuracy": 10.0,
        "city": "Amsterdam",
    }

# Tool registry maps tool names to functions
FRONTEND_TOOLS = {
    "read_climate_sensors": read_climate_sensors,
    "get_user_location": get_user_location,
}

class AGUIClientWithTools:
    """AG-UI client with frontend tool support."""

    def __init__(self, server_url: str, tools: dict):
        self.server_url = server_url
        self.tools = tools
        self.thread_id: str | None = None

    async def send_message(self, message: str) -> AsyncIterator[dict]:
        """Send a message and handle streaming response with tool execution."""
        # Prepare tool declarations for the server
        tool_declarations = []
        for name, func in self.tools.items():
            tool_declarations.append({
                "name": name,
                "description": func.__doc__ or "",
                # Add parameter schema from function signature
            })

        request_data = {
            "messages": [
                {"role": "system", "content": "You are a helpful assistant with access to client tools."},
                {"role": "user", "content": message},
            ],
            "tools": tool_declarations,  # Send tool declarations to server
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
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        try:
                            event = json.loads(data)

                            # Handle tool call requests from server
                            if event.get("type") == "TOOL_CALL_REQUEST":
                                await self._handle_tool_call(event, client)
                            else:
                                yield event

                            # Capture thread_id
                            if event.get("type") == "RUN_STARTED" and not self.thread_id:
                                self.thread_id = event.get("threadId")

                        except json.JSONDecodeError:
                            continue

    async def _handle_tool_call(self, event: dict, client: httpx.AsyncClient):
        """Execute frontend tool and send result back to server."""
        tool_name = event.get("toolName")
        tool_call_id = event.get("toolCallId")
        arguments = event.get("arguments", {})

        print(f"\n\033[95m[Client Tool Call: {tool_name}]\033[0m")
        print(f"  Arguments: {arguments}")

        try:
            # Execute the tool
            tool_func = self.tools.get(tool_name)
            if not tool_func:
                raise ValueError(f"Unknown tool: {tool_name}")

            result = tool_func(**arguments)

            # Convert Pydantic models to dict
            if hasattr(result, "model_dump"):
                result = result.model_dump()

            print(f"\033[94m[Client Tool Result: {result}]\033[0m")

            # Send result back to server
            await client.post(
                f"{self.server_url}/tool_result",
                json={
                    "tool_call_id": tool_call_id,
                    "result": result,
                },
            )

        except Exception as e:
            print(f"\033[91m[Tool Error: {e}]\033[0m")
            # Send error back to server
            await client.post(
                f"{self.server_url}/tool_result",
                json={
                    "tool_call_id": tool_call_id,
                    "error": str(e),
                },
            )

async def main():
    """Main client loop with frontend tools."""
    server_url = os.environ.get("AGUI_SERVER_URL", "http://127.0.0.1:8888/")
    print(f"Connecting to AG-UI server at: {server_url}\n")

    client = AGUIClientWithTools(server_url, FRONTEND_TOOLS)

    try:
        while True:
            message = input("\nUser (:q or quit to exit): ")
            if not message.strip():
                continue

            if message.lower() in (":q", "quit"):
                break

            print()
            async for event in client.send_message(message):
                event_type = event.get("type", "")

                if event_type == "RUN_STARTED":
                    print(f"\033[93m[Run Started]\033[0m")

                elif event_type == "TEXT_MESSAGE_CONTENT":
                    print(f"\033[96m{event.get('delta', '')}\033[0m", end="", flush=True)

                elif event_type == "RUN_FINISHED":
                    print(f"\n\033[92m[Run Finished]\033[0m")

                elif event_type == "RUN_ERROR":
                    error_msg = event.get("message", "Unknown error")
                    print(f"\n\033[91m[Error: {error_msg}]\033[0m")

            print()

    except KeyboardInterrupt:
        print("\n\nExiting...")
    except Exception as e:
        print(f"\n\033[91mError: {e}\033[0m")

if __name__ == "__main__":
    asyncio.run(main())
```

## 前端工具的工作原理

### 协议流

1. **客户端注册** ：客户端向服务器发送工具声明（名称、说明、参数）
2. **服务器业务流程** ：AI 代理根据用户请求决定何时调用前端工具
3. **工具调用请求** ：服务器通过 SSE 将事件发送到 `TOOL_CALL_REQUEST` 客户端
4. **客户端执行** ：客户端在本地执行该工具
5. **结果提交** ：客户端通过 POST 请求将结果发送回服务器
6. **代理处理** ：服务器合并结果并继续响应

### 关键事件

- **`TOOL_CALL_REQUEST`** ：服务器请求执行前端工具
- **`TOOL_CALL_RESULT`** ：客户端提交执行结果（通过 HTTP POST）

## 预期输出

```
User (:q or quit to exit): What's the temperature reading from my sensors?

[Run Started]

[Client Tool Call: read_climate_sensors]
  Arguments: {'include_temperature': True, 'include_humidity': True}
[Client Tool Result: {'temperature': 22.5, 'humidity': 45.0, 'air_quality_index': 75}]

Based on your sensor readings, the current temperature is 22.5°C and the 
humidity is at 45%. These are comfortable conditions!
[Run Finished]
```

## 服务器设置

入门教程中的标准 AG-UI 服务器自动支持前端工具。 服务器端不需要更改 - 它会自动处理工具编排。

## 最佳做法

### 安全性

```python
def access_sensitive_data() -> str:
    """Access user's sensitive data."""
    # Always check permissions first
    if not has_permission():
        return "Error: Permission denied"

    try:
        # Access data
        return "Data retrieved"
    except Exception as e:
        # Don't expose internal errors
        return "Unable to access data"
```
```python
def read_file(path: str) -> str:
    """Read a local file."""
    try:
        with open(path, "r") as f:
            return f.read()
    except FileNotFoundError:
        return f"Error: File not found: {path}"
    except PermissionError:
        return f"Error: Permission denied: {path}"
    except Exception as e:
        return f"Error reading file: {str(e)}"
```

### 异步操作

```python
async def capture_photo() -> str:
    """Capture a photo from device camera."""
    # Simulate camera access
    await asyncio.sleep(1)
    return "photo_12345.jpg"
```

## Troubleshooting

### 未调用的工具

1. 确保将工具声明发送到服务器
2. 验证工具说明明确指示用途
3. 检查服务器日志以获取工具注册
1. 添加全面的错误处理
2. 在处理之前验证参数
3. 返回用户友好的错误消息
4. 记录错误以进行调试

### 类型问题

1. 使用 Pydantic 模型来处理复杂类型
2. 在序列化之前将模型转换为字典
3. 显式处理类型转换
- **[后端工具渲染](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/backend-tool-rendering)** ：与服务器端工具组合使用

## 其他资源

- [AG-UI 概述](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/)
- [入门教程](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/getting-started)
- [代理框架文档](https://learn.microsoft.com/zh-cn/agent-framework/overview/)