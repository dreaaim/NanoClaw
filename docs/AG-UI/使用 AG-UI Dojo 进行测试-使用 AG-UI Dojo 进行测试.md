---
标题: "使用 AG-UI Dojo 进行测试"
链接: "https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/testing-with-dojo?pivots=programming-language-python"
作者: "[[moonbox3]]"
创建时间: "2026-02-28T16:14:46+08:00"
摘要: "本指南介绍了如何配置和使用 AG-UI Dojo 交互式环境，以测试、调试和演示 Microsoft Agent Framework 代理的各项功能。"
tags:
---
#摘要
本文详细介绍了如何使用 AG-UI Dojo 应用程序来测试和探索基于 Microsoft Agent Framework 的代理。内容涵盖了环境准备（Python、uv、Node.js等）、安装步骤、前后端服务器的启动流程，以及如何通过 Dojo 界面连接并测试 7 种不同的 AG-UI 核心功能。此外，文章还提供了集成自定义代理的代码示例、项目结构说明及常见连接问题的排查指南。
# 关键要素
- **核心工具**：AG-UI Dojo 是一个用于交互式测试 AG-UI 协议代理的可视化环境。
- **技术栈**：要求 Python 3.10+、uv（依赖管理）、Node.js/pnpm（前端）及 OpenAI/Azure API。
- **展示功能**：支持测试代理聊天、工具渲染、人类参与（HITL）、生成式 UI、共享状态等 7 大功能。
- **自定义测试**：开发者可通过 FastAPI 端点将自己的代理接入 Dojo 进行调试。
- **默认配置**：后端服务通常运行在 `localhost:8888`，前端运行在 `localhost:3000`。

-------
[AG-UI Dojo 应用程序](https://dojo.ag-ui.com/) 提供了一个交互式环境，用于测试和探索实现 AG-UI 协议的 Microsoft Agent Framework 代理。 Dojo 提供了一个可视界面，用于连接到代理并与所有 7 个 AG-UI 功能进行交互。

## 先决条件

在开始之前，请确保具备：

- Python 3.10 或更高版本
- [uv](https://docs.astral.sh/uv/) 用于依赖项管理
- OpenAI API 密钥或 Azure OpenAI 终结点
- Node.js 和 pnpm （用于运行 Dojo 前端）

## Installation

首先，克隆包含 Dojo 应用程序和 Microsoft Agent Framework 集成示例的 AG-UI 存储库：

```bash
git clone https://github.com/ag-oss/ag-ui.git
cd ag-ui
```

### 2.导航到示例目录

```bash
cd integrations/microsoft-agent-framework/python/examples
```

使用 `uv` 来安装所需的依赖项。

```bash
uv sync
```

### 4\. 配置环境变量

`.env` 从提供的模板创建文件：

```bash
cp .env.example .env
```

请编辑`.env` 文件并添加您的API认证信息。

```python
# For OpenAI
OPENAI_API_KEY=your_api_key_here
OPENAI_CHAT_MODEL_ID="gpt-4.1"
```

### 1.启动后端服务器

在示例目录中，使用示例代理启动后端服务器：

```bash
cd integrations/microsoft-agent-framework/python/examples
uv run dev
```

默认情况下，服务器将启动 `http://localhost:8888` 。

打开新的终端窗口，导航到 AG-UI 存储库的根目录，然后导航到 Dojo 应用程序目录：

```bash
cd apps/dojo
pnpm install
pnpm dev
```

Dojo 前端将在 `http://localhost:3000`.

### 3.连接到代理

1. 在浏览器中打开 `http://localhost:3000`
2. 将服务器 URL 配置为 `http://localhost:8888`
3. 从下拉列表中选择“Microsoft代理框架（Python）
4. 开始探索示例代理

## 可用示例代理

集成示例通过不同的代理终结点演示所有 7 个 AG-UI 功能：

## 测试自己的代理

若要使用 Dojo 测试自己的代理，请执行以下操作：

### 1.创建代理

按照 [入门](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/getting-started) 指南创建新的代理：

```
按照入门指南创建新的代理：

```python
from agent_framework import Agent
import openai

# Create your agent
api_key = os.getenv("OPENAI_API_KEY")
model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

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

agent = Agent(
    name="my_test_agent",
    chat_client=chat_client,
    system_message="You are a helpful assistant.",
)
```
```

### 2.将代理添加到服务器

在 FastAPI 应用程序中，注册代理终结点：

```python
from fastapi import FastAPI
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
import uvicorn

app = FastAPI()

# Register your agent
add_agent_framework_fastapi_endpoint(
    app=app,
    path="/my_agent",
    agent=agent,
)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8888)
```
1. 启动服务器
2. 打开 Dojo 在 `http://localhost:3000`
3. 将服务器 URL 设置为 `http://localhost:8888`
4. 代理将在终结点下拉列表中显示为“my\_agent”
5. 选择它并开始测试

## 项目结构

AG-UI 存储库的集成示例遵循以下结构：

```bash
integrations/microsoft-agent-framework/python/examples/
├── agents/
│   ├── agentic_chat/                  # Feature 1: Basic chat agent
│   ├── backend_tool_rendering/        # Feature 2: Backend tool rendering
│   ├── human_in_the_loop/             # Feature 3: Human-in-the-loop
│   ├── agentic_generative_ui/         # Feature 4: Streaming state updates
│   ├── tool_based_generative_ui/      # Feature 5: Custom UI components
│   ├── shared_state/                  # Feature 6: Bidirectional state sync
│   ├── predictive_state_updates/      # Feature 7: Predictive state updates
│   └── dojo.py                        # FastAPI application setup
├── pyproject.toml                     # Dependencies and scripts
├── .env.example                       # Environment variable template
└── README.md                          # Integration examples documentation
```

## Troubleshooting

### 服务器连接问题

如果 Dojo 无法连接到你的服务器：

- 验证服务器是否在正确的端口上运行（默认值：8888）
- 检查 Dojo 中的服务器 URL 是否与服务器地址匹配
- 确保没有防火墙阻止连接
- 在浏览器控制台中查找 CORS 错误

### 代理未显示

如果代理未显示在 Dojo 下拉列表中：

- 验证代理终结点是否已正确注册
- 检查服务器日志中是否存在任何启动错误
- 确保 `add_agent_framework_fastapi_endpoint` 呼叫已成功完成

### 环境变量问题

如果看到身份验证错误：

- `.env` 验证文件是否位于正确的目录中
- 检查是否已设置所有必需的环境变量
- 确保 API 密钥和终结点有效
- 更改环境变量后重启服务器
- 浏览 [示例代理](https://github.com/ag-ui-protocol/ag-ui/tree/main/integrations/microsoft-agent-framework/python/examples/agents) 以查看实现模式
- 了解如何通过 [后端工具呈现](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/backend-tool-rendering) 自定义工具用户界面

## 其他资源

- [AG-UI 文档](https://docs.ag-ui.com/introduction)
- [AG-UI GitHub 存储库](https://github.com/ag-ui-protocol/ag-ui)
- [Dojo 应用程序](https://dojo.ag-ui.com/)
- [Microsoft Agent Framework 集成示例](https://github.com/ag-ui-protocol/ag-ui/tree/main/integrations/microsoft-agent-framework)

即将推出。