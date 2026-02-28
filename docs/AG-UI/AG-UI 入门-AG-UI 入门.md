---
标题: "AG-UI 入门"
链接: "https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/getting-started?pivots=programming-language-python"
作者: "[[moonbox3]]"
创建时间: "2026-02-28T16:04:52+08:00"
摘要: "本教程旨在指导开发者使用 .NET 或 Python，基于 AG-UI 协议构建并测试具备流式响应能力的 AI 代理服务器与客户端系统。"
tags:
---
#摘要
本文介绍了如何使用 Microsoft 代理框架和 AG-UI 协议构建服务器与客户端应用程序。内容涵盖了 .NET 和 Python 两种语言的实现细节，指导用户通过创建托管 AI 代理的服务器以及与之交互的流式客户端，实现基于 HTTP 和 SSE（服务器发送事件）的完整对话系统。
# 关键要素
- **核心协议**：AG-UI 协议用于 AI 代理的服务器-客户端通信，支持流式响应。
- **技术栈**：提供 .NET 8.0+（ASP.NET Core）和 Python 3.10+（FastAPI）的实现方案。
- **通信机制**：使用 HTTP POST 发送请求，利用 SSE（Server-Sent Events）进行结果流式回传。
- **关键组件**：包括 `AGUIChatClient`（客户端）和相应的服务器端路由映射工具。
- **会话管理**：通过 `ConversationId` (Thread ID) 维持对话的连续性。
- **身份验证**：依赖 Azure OpenAI 服务及 `DefaultAzureCredential` 进行安全访问。

-------
本教程演示如何通过.NET 或 Python 和代理框架使用 AG-UI 协议生成服务器和客户端应用程序。 你将学习如何创建一个托管 AI 智能代理的 AG-UI 服务器，以及一个与之连接进行交互式对话的客户端。

## 你将构建的内容

在本教程结束时，你将拥有：

- 托管可通过 HTTP 访问的 AI 代理的 AG-UI 服务器
- 连接到服务器并流式传输响应的客户端应用程序
- 了解 AG-UI 协议如何与代理框架协作


## 先决条件

在开始之前，请确保具有以下各项：

- Python 3.10 或更高版本
- OpenAI API 密钥

AG-UI 服务器运行和托管你的智能代理，并使用 FastAPI 通过 HTTP 端点公开它。

### 安装所需的包

安装服务器所需的包：

```bash
pip install agent-framework-ag-ui --pre
```

或使用紫外线：

```bash
uv pip install agent-framework-ag-ui --prerelease=allow
```

这将自动安装 `agent-framework-core` 、 `fastapi` 和 `uvicorn` 作为依赖项。

### 服务器代码

创建名为 `server.py` ： 的文件

```python
"""AG-UI server example."""

import os

from agent_framework import Agent
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
import openai
from fastapi import FastAPI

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

# Create the AI agent
agent = Agent(
    name="AGUIAssistant",
    instructions="You are a helpful assistant.",
    chat_client=chat_client,
)

# Create FastAPI app
app = FastAPI(title="AG-UI Server")

# Register the AG-UI endpoint
add_agent_framework_fastapi_endpoint(app, agent, "/")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8888)
```

### 关键概念

- **`add_agent_framework_fastapi_endpoint`** ：注册 AG-UI 端点，具有自动请求/响应处理功能和 SSE 流式传输功能
- **`Agent`** ：将处理传入请求的 Agent Framework 代理
- **FastAPI 集成** ：使用 FastAPI 的本机异步支持进行响应流式处理
- **说明** ：代理是使用默认指令创建的，客户端消息可以覆盖默认指令
- **配置** ： `AzureOpenAIChatClient` 从环境变量读取或直接接受参数

### 配置并运行服务器

设置所需的环境变量：

```bash
export OPENAI_API_KEY="your-openai-api-key"
export OPENAI_MODEL="gpt-4o-mini"
```

运行服务器：

```bash
python server.py
```

或者直接使用 uvicorn：

```bash
uvicorn server:app --host 127.0.0.1 --port 8888
```

服务器将开始侦听 `http://127.0.0.1:8888` 。

AG-UI 客户端连接到远程服务器并显示流式响应。

### 安装所需的包

已安装 AG-UI 包，其中包括 `AGUIChatClient` ：

```bash
# Already installed with agent-framework-ag-ui
pip install agent-framework-ag-ui --pre
```

### 客户端代码

创建名为 `client.py` ： 的文件

```python
"""AG-UI client example."""

import asyncio
import os

from agent_framework import Agent
from agent_framework_ag_ui import AGUIChatClient

async def main():
    """Main client loop."""
    # Get server URL from environment or use default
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
            # Get user input
            message = input("\nUser (:q or quit to exit): ")
            if not message.strip():
                print("Request cannot be empty.")
                continue

            if message.lower() in (":q", "quit"):
                break

            # Stream the agent response
            print("\nAssistant: ", end="", flush=True)
            async for update in agent.run(message, session=thread, stream=True):
                # Print text content as it streams
                if update.text:
                    print(f"\033[96m{update.text}\033[0m", end="", flush=True)

            print("\n")

    except KeyboardInterrupt:
        print("\n\nExiting...")
    except Exception as e:
        print(f"\n\033[91mAn error occurred: {e}\033[0m")

if __name__ == "__main__":
    asyncio.run(main())
```

### 关键概念

- **Server-Sent 事件（SSE）：协议使用 SSE** 格式（ `data: {json}\n\n` ）
- **事件类型** ：不同的事件提供元数据和内容（带下划线的大写）：
	- `RUN_STARTED` ：代理已开始处理
	- `TEXT_MESSAGE_START` ：来自代理的短信开头
	- `TEXT_MESSAGE_CONTENT` ：从代理流式传输的增量文本（包含 `delta` 字段）
	- `TEXT_MESSAGE_END` ：短信结束
	- `RUN_FINISHED` ：成功完成
	- `RUN_ERROR` ：错误信息
- **字段命名** ：事件字段使用 camelCase（例如， `threadId` 、 `runId` 、 `messageId` ）
- **线程管理** ：在跨 `threadId` 的请求中维护会话上下文
- **客户端说明** ：系统消息从客户端发送

### 配置并运行客户端

（可选）设置自定义服务器 URL：

```bash
export AGUI_SERVER_URL="http://127.0.0.1:8888/"
```

运行客户端（在单独的终端中）：

```bash
python client.py
```

## 步骤 3：测试完整系统

运行服务器和客户端后，现在可以测试完整的系统。

### 预期输出

```
$ python client.py
Connecting to AG-UI server at: http://127.0.0.1:8888/

User (:q or quit to exit): What is 2 + 2?

[Run Started - Thread: abc123, Run: xyz789]
2 + 2 equals 4.
[Run Finished - Thread: abc123, Run: xyz789]

User (:q or quit to exit): Tell me a fun fact about space

[Run Started - Thread: abc123, Run: def456]
Here's a fun fact: A day on Venus is longer than its year! Venus takes
about 243 Earth days to rotate once on its axis, but only about 225 Earth
days to orbit the Sun.
[Run Finished - Thread: abc123, Run: def456]

User (:q or quit to exit): :q
```

### 颜色编码输出

客户端显示具有不同颜色的不同内容类型：

- **黄色** ：运行开始通知
- **蓝绿色** ：代理文本响应（实时流式传输）
- **绿色** ：运行完成通知
- **红色** ：错误消息

在运行客户端之前，可以使用 curl 手动测试服务器：

```bash
curl -N http://127.0.0.1:8888/ \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{
    "messages": [
      {"role": "user", "content": "What is 2 + 2?"}
    ]
  }'
```

您将会看到服务器发送事件的流处理：

```
data: {"type":"RUN_STARTED","threadId":"...","runId":"..."}

data: {"type":"TEXT_MESSAGE_START","messageId":"...","role":"assistant"}

data: {"type":"TEXT_MESSAGE_CONTENT","messageId":"...","delta":"The"}

data: {"type":"TEXT_MESSAGE_CONTENT","messageId":"...","delta":" answer"}

...

data: {"type":"TEXT_MESSAGE_END","messageId":"..."}

data: {"type":"RUN_FINISHED","threadId":"...","runId":"..."}
```

## 工作原理

### 服务器端流程

1. 客户端发送包含消息的 HTTP POST 请求
2. FastAPI 终结点接收请求
3. `AgentFrameworkAgent` 封装器管理执行
4. 代理使用代理框架处理消息
5. `AgentFrameworkEventBridge` 将代理更新转换为 AG-UI 事件
6. 响应作为服务器发送事件（SSE）被流式传输回
7. 运行完成后，连接将关闭

### 客户端流

1. 客户端将 HTTP POST 请求发送到服务器终结点
2. 服务器使用 SSE 流进行响应
3. 客户端将传入 `data:` 行分析为 JSON 事件
4. 每个事件都根据其类型显示
5. `threadId` 捕获以保持会话连续性
6. 当 `RUN_FINISHED` 事件到达时，流完成

### 协议详细信息

AG-UI 协议使用：

- 用于发送请求的 HTTP POST
- 用于流式处理响应的服务器传送事件（SSE）
- 使用 JSON 进行事件序列化
- 用于维护会话上下文的线程 ID
- 运行 ID 以跟踪单个执行
- 事件类型命名：使用大写并用下划线分隔（例如， `RUN_STARTED` ， `TEXT_MESSAGE_CONTENT` ）
- 字段命名：camelCase（例如， `threadId` 、 `runId` 、 `messageId` ）

## 常见模式

### 自定义服务器配置

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# Add CORS for web clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

add_agent_framework_fastapi_endpoint(app, agent, "/agent")
```

### 多个代理

```python
app = FastAPI()

weather_agent = Agent(name="weather", ...)
finance_agent = Agent(name="finance", ...)

add_agent_framework_fastapi_endpoint(app, weather_agent, "/weather")
add_agent_framework_fastapi_endpoint(app, finance_agent, "/finance")
```
```python
try:
    async for event in client.send_message(message):
        if event.get("type") == "RUN_ERROR":
            error_msg = event.get("message", "Unknown error")
            print(f"Error: {error_msg}")
            # Handle error appropriately
except httpx.HTTPError as e:
    print(f"HTTP error: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

## Troubleshooting

### 连接被拒绝

在启动客户端之前，请确保服务器正在运行：

```bash
# Terminal 1
python server.py

# Terminal 2 (after server starts)
python client.py
```

确保使用 Azure 进行身份验证：

```bash
az login
```

验证 Azure OpenAI 资源上是否分配了正确的角色。

### 流媒体无法播放

检查你的客户端程序的超时设置是否足够：

```python
httpx.AsyncClient(timeout=60.0)  # 60 seconds should be enough
```

对于长时间运行的软件代理，请相应地增加超时。

### 线程上下文丢失

客户端会自动管理线程连续性。 如果上下文丢失：

1. 请检查 `threadId` 是否正在从 `RUN_STARTED` 事件中捕获
2. 确保跨消息使用相同的客户端实例
3. 验证服务器是否在后续请求中接收 `thread_id`

了解 AG-UI 的基础知识后，可以：

- **[添加后端工具](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/backend-tool-rendering)** ：为域创建自定义函数工具

## 其他资源

- [AG-UI 概述](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/)
- [代理框架文档](https://learn.microsoft.com/zh-cn/agent-framework/overview/)
- [AG-UI 协议规范](https://docs.ag-ui.com/)