# NanoClaw 入门指引

## 概述

NanoClaw 是一个轻量级的 Agent 框架，专为简化 Agent 应用开发而设计。本文档将帮助您快速上手 NanoClaw，了解如何安装配置、创建第一个 Agent 以及使用各个核心模块。通过本文档，您将在 15 分钟内掌握 NanoClaw 的基本使用方法，并能够构建自己的 Agent 应用。

## 快速开始

### 前置要求

在开始之前，请确保您的开发环境满足以下要求：

- Python 3.10 或更高版本
- Docker（用于沙箱执行环境）
- OpenAI API Key

### 安装 NanoClaw

#### 1. 创建虚拟环境

首先创建一个独立的 Python 虚拟环境，这是最佳实践，可以避免依赖冲突：

```bash
# 创建虚拟环境
python -m venv nanoclaw-env

# 激活虚拟环境
# Linux/Mac 系统
source nanoclaw-env/bin/activate

# Windows 系统
nanoclaw-env\Scripts\activate
```

#### 2. 安装 NanoClaw

使用 pip 安装 NanoClaw 及所有依赖：

```bash
pip install nanoclaw
```

或者从源码安装，以便进行开发：

```bash
git clone https://github.com/your-org/NanoClaw.git
cd NanoClaw
pip install -e .
```

#### 3. 安装可选依赖

根据需要安装额外的依赖包：

```bash
# OpenAI 模型支持
pip install openai

# Docker 沙箱支持
pip install docker

# mem0 记忆支持
pip install mem0ai

# 可观测性支持
pip install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp
```

### 配置环境变量

创建 `.env` 文件，配置必要的环境变量：

```bash
# OpenAI 配置
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4o-mini

# NanoClaw 配置
NANOCLAW_DEBUG=true
NANOCLAW_LOG_LEVEL=INFO
```

### 创建第一个 Agent

创建一个简单的 Python 脚本来体验 Agent 的基本功能：

```python
# hello_agent.py

from nanoclaw.agent import Agent

# 创建 Agent 实例
agent = Agent(
    name="assistant",
    instructions="你是一个有帮助的助手"
)

# 与 Agent 对话
response = agent.chat("你好，请介绍一下你自己")
print(response)
```

运行脚本：

```bash
python hello_agent.py
```

如果一切正常，您将看到 Agent 的回复。恭喜您，已经成功运行了第一个 NanoClaw Agent。

## 核心模块入门

### Agent 管理模块

Agent 管理模块是 NanoClaw 的核心，负责创建和管理 Agent 实例。以下是一个完整的示例，展示了如何创建具有记忆和工具支持的 Agent：

```python
# agent_example.py

from nanoclaw.agent.manager import AgentManager
from nanoclaw.agent.memory import AgentMemory

# 创建 Agent 管理器
manager = AgentManager()

# 创建带记忆功能的 Agent
agent = manager.create_agent(
    agent_id="my_assistant",
    name="my_assistant",
    instructions="你是一个专业的编程助手"
)

# 添加短期记忆
agent.memory.add_short_term_memory({
    "content": "用户喜欢 Python 编程",
    "session_id": "session_001"
})

# 对话
response = agent.chat("帮我写一个排序算法")
print(response)

# 查看记忆
recent_memories = agent.memory.get_short_term_memory(limit=5)
print(f"记忆数量: {len(recent_memories)}")
```

### 工具模块

工具模块让 Agent 能够执行各种操作，如执行代码、搜索信息等。以下示例展示了如何使用内置工具：

```python
# tools_example.py

from nanoclaw.tools import register_builtin_tools, ToolExecutor

# 注册内置工具
register_builtin_tools()

# 创建工具执行器
executor = ToolExecutor()

# 执行计算器工具
result = executor.execute("calculator", {"expression": "2 + 3 * 4"})
print(f"计算结果: {result.result}")

# 执行网络搜索工具
result = executor.execute("web_search", {
    "query": "Python async tutorial",
    "limit": 3
})
for item in result.result:
    print(f"标题: {item.title}")
    print(f"链接: {item.url}")
```

### 自定义工具

您也可以创建自己的自定义工具：

```python
# custom_tool_example.py

from nanoclaw.tools import BaseTool, ToolRegistry

class WeatherTool(BaseTool):
    def __init__(self):
        super().__init__(
            name="weather",
            description="获取指定城市的天气信息",
            category="information"
        )
    
    def execute(self, city: str, **kwargs):
        # 实际实现中，这里会调用天气 API
        return {
            "city": city,
            "weather": "晴天",
            "temperature": "22°C",
            "humidity": "45%"
        }
    
    def get_schema(self):
        return {
            "type": "function",
            "function": {
                "name": "weather",
                "description": "获取指定城市的天气信息",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "城市名称"
                        }
                    },
                    "required": ["city"]
                }
            }
        }

# 注册工具
registry = ToolRegistry()
registry.register(WeatherTool())

# 使用工具
result = registry.get("weather").execute(city="北京")
print(f"北京天气: {result}")
```

### 记忆模块

记忆模块让 Agent 能够记住之前的交互内容，支持短期记忆和长期记忆：

```python
# memory_example.py

from nanoclaw.agent.memory import AgentMemory

# 创建记忆实例
memory = AgentMemory(
    provider="chroma",
    embedding_model="gpt-4o-mini"
)

# 添加短期记忆
memory.add_short_term_memory({
    "content": "用户问关于 Python 的问题",
    "session_id": "session_001",
    "timestamp": "2024-01-01T10:00:00Z"
})

# 添加长期记忆
memory.add_long_term_memory(
    key="user_preference",
    value="用户喜欢使用 Python 3.10+"
)

# 搜索记忆
results = memory.search_memory("Python")
print(f"搜索到 {len(results)} 条相关记忆")

# 获取统计信息
stats = memory.get_memory_stats()
print(f"短期记忆: {stats['short_term_count']} 条")
print(f"长期记忆: {stats['long_term_count']} 条")
```

### 沙箱模块

沙箱模块提供安全的代码执行环境，适合运行不受信任的代码：

```python
# sandbox_example.py

from nanoclaw.sandbox import Sandbox, SandboxConfig

# 创建沙箱实例
sandbox = Sandbox()

# 创建执行会话
session = sandbox.create_session()

# 执行 Python 代码
result = session.execute("""
import json
data = {"message": "Hello from sandbox!", "numbers": [1, 2, 3, 4, 5]}
print(json.dumps(data))
sum(data["numbers"])
""", language="python")

print(f"执行成功: {result['success']}")
print(f"输出: {result['stdout']}")
print(f"结果: {result.get('result')}")

# 执行 Shell 命令
result = session.execute("echo 'Hello World' && date", language="bash")
print(f"Shell 输出: {result['stdout']}")

# 清理会话
session.destroy()
```

### 可观测性模块

可观测性模块帮助您监控 Agent 的运行状态：

```python
# observability_example.py

from nanoclaw.observability import trace, monitor, Logging

# 使用装饰器追踪函数
@trace(name="my_function", attributes={"service": "example"})
def my_function():
    return "Function executed"

# 异步函数追踪
@trace(name="async_operation")
async def async_operation():
    import asyncio
    await asyncio.sleep(0.1)
    return "Async operation done"

# 使用监控装饰器
@monitor(name="data_processing", tags={"env": "production"})
def process_data(data):
    return {"processed": True, "data": data}

# 使用日志
logger = Logging()
logger.info("Application started", user_id="user123")

# 运行
import asyncio
result = my_function()
async_result = asyncio.run(async_operation())
processed = process_data({"key": "value"})
```

### AG-UI 模块

AG-UI 模块提供 Web 界面与 Agent 交互：

```python
# agui_server_example.py

import os
from agent_framework import Agent
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
import openai
from fastapi import FastAPI

# 配置
api_key = os.getenv("OPENAI_API_KEY")
model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# 配置 OpenAI
openai.api_key = api_key

# 创建聊天客户端
class OpenAIChatClient:
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model
    
    def get_response(self, messages, stream=False, options=None, **kwargs):
        openai_kwargs = {k: v for k, v in kwargs.items() if k not in ['options', 'middleware', 'session']}
        
        def convert_messages(messages):
            converted = []
            for msg in messages:
                if hasattr(msg, 'role') and hasattr(msg, 'text'):
                    converted.append({
                        "role": msg.role,
                        "content": msg.text
                    })
                elif isinstance(msg, dict):
                    converted.append(msg)
            return converted
        
        converted_messages = convert_messages(messages)
        
        if stream:
            return openai.chat.completions.create(
                model=self.model,
                messages=converted_messages,
                stream=True,
                **openai_kwargs
            )
        else:
            return openai.chat.completions.create(
                model=self.model,
                messages=converted_messages,
                **openai_kwargs
            )

chat_client = OpenAIChatClient(api_key=api_key, model=model)

# 创建 Agent
agent = Agent(
    name="AGUIAssistant",
    instructions="你是一个有帮助的助手。",
    chat_client=chat_client,
)

# 创建 FastAPI 应用
app = FastAPI(title="AG-UI Server")

# 添加 AG-UI 端点
add_agent_framework_fastapi_endpoint(app, agent, "/")

# 运行服务器
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8888)
```

启动服务器后，可以通过浏览器访问 http://localhost:8888 来与 Agent 交互。

## 完整示例项目

以下是一个完整的示例项目，展示了如何将各个模块组合在一起：

```python
# full_example.py

import os
from nanoclaw.agent.manager import AgentManager
from nanoclaw.agent.memory import AgentMemory
from nanoclaw.tools import register_builtin_tools, ToolExecutor
from nanoclaw.sandbox import Sandbox
from nanoclaw.observability import trace, init_from_config

# 初始化配置
init_from_config({
    "console": {},
    "log_level": "INFO"
})

# 注册工具
register_builtin_tools()

# 创建沙箱
sandbox = Sandbox()

# 创建记忆
memory = AgentMemory()

# 创建 Agent 管理器
manager = AgentManager()

# 创建 Agent
agent = manager.create_agent(
    agent_id="assistant",
    name="assistant",
    instructions="你是一个有帮助的编程助手，可以用 Python 帮用户解决问题。"
)

# 定义代码执行工具
@trace(name="execute_code")
def execute_python_code(code: str):
    session = sandbox.create_session()
    result = session.execute(code, language="python")
    session.destroy()
    return result

# 注册到工具执行器
executor = ToolExecutor()
executor.register("execute_python", execute_python_code)

# 对话循环
def chat():
    print("欢迎使用 NanoClaw 助手！输入 'quit' 退出。")
    
    while True:
        user_input = input("\n你: ").strip()
        
        if user_input.lower() == "quit":
            print("再见！")
            break
        
        if not user_input:
            continue
        
        # 添加到记忆
        agent.memory.add_short_term_memory({
            "content": f"用户说: {user_input}",
            "session_id": "main"
        })
        
        # 如果用户请求执行代码
        if user_input.startswith("执行:"):
            code = user_input[3:].strip()
            result = execute_python_code(code)
            print(f"\n执行结果: {result.get('stdout', result.get('stderr', ''))}")
        else:
            # 普通对话
            response = agent.chat(user_input)
            print(f"\n助手: {response}")

if __name__ == "__main__":
    chat()
```

## 常见问题

### Q1: 如何配置 OpenAI？

确保设置以下环境变量：

```bash
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4o-mini
```

### Q2: 沙箱无法启动怎么办？

检查 Docker 是否正在运行：

```bash
docker ps
```

如果 Docker 未运行，启动 Docker 服务。

### Q3: 如何调试 Agent 的行为？

启用调试模式：

```python
from nanoclaw.core.config import Config

config = Config()
config.debug = True
config.log_level = "DEBUG"
```

### Q4: 记忆存储如何选择？

- **开发环境**：使用内存或 SQLite
- **生产环境**：使用 Chroma 或 PostgreSQL

### Q5: 如何扩展 Agent 的工具？

创建自定义工具类并注册到 ToolRegistry：

```python
from nanoclaw.tools import BaseTool, ToolRegistry

class MyTool(BaseTool):
    def execute(self, **kwargs):
        # 实现逻辑
        return result

registry = ToolRegistry()
registry.register(MyTool())
```

## 下一步

恭喜您已经完成了 NanoClaw 的入门学习！接下来您可以：

- 阅读 [设计文档](./DESIGN.md) 了解架构细节
- 查看 [配置说明](./CONFIG.md) 了解完整配置选项
- 阅读 [部署文档](./DEPLOYMENT.md) 了解生产环境部署
- 查看 [API 参考](./api/) 了解详细接口
- 参与 [贡献指南](./CONTRIBUTING.md) 为项目贡献代码

## 相关文档

- [配置说明](./CONFIG.md)
- [部署文档](./DEPLOYMENT.md)
- [设计文档](./DESIGN.md)
- [项目结构](./PROJECT_STRUCTURE.md)
- [工具模块](./TOOLS.md)
- [记忆模块](./MEMORY.md)
- [沙箱模块](./SANDBOX.md)
- [可观测性模块](./OBSERVABILITY.md)
