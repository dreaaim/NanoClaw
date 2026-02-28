# AG-UI Dojo 安装和运行指南

本指南详细介绍了如何在 NanoClaw 项目中安装、配置和运行 AG-UI Dojo，以便测试和调试 AG-UI 功能。

## 1. 环境变量配置

### 1.1 必需的环境变量

AG-UI Dojo 测试需要以下环境变量：

| 环境变量 | 描述 | 默认值 | 是否必需 |
|---------|------|-------|--------|
| `OPENAI_API_KEY` | OpenAI API 密钥 | 无 | 是 |
| `OPENAI_MODEL` | 要使用的 OpenAI 模型 | gpt-4o-mini | 否 |

### 1.2 配置方法

#### 方法一：直接设置环境变量

在 Windows 命令提示符中：
```cmd
set OPENAI_API_KEY=your_api_key_here
set OPENAI_MODEL=gpt-4o-mini
```

在 PowerShell 中：
```powershell
$env:OPENAI_API_KEY="your_api_key_here"
$env:OPENAI_MODEL="gpt-4o-mini"
```

在 Linux/macOS 中：
```bash
export OPENAI_API_KEY=your_api_key_here
export OPENAI_MODEL=gpt-4o-mini
```

#### 方法二：使用 .env 文件

创建 `.env` 文件并添加以下内容：
```
# OpenAI 配置
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

## 2. 依赖项配置

### 2.1 安装必需的依赖

NanoClaw 项目已经在 `setup.py` 中包含了 AG-UI 相关的依赖项。您可以通过以下命令安装所有依赖：

```bash
pip install -e .
```

### 2.2 依赖项列表

| 依赖项 | 版本 | 用途 |
|-------|------|------|
| agent-framework | 最新 | Microsoft Agent Framework |
| agent-framework-ag-ui | 最新 | Agent Framework AG-UI 集成 |
| openai | 最新 | OpenAI SDK |
| fastapi | 最新 | FastAPI 服务器 |
| uvicorn | 最新 | ASGI 服务器 |

## 3. AG-UI Dojo 安装步骤

### 3.1 克隆 AG-UI 存储库

```bash
git clone https://github.com/ag-oss/ag-ui.git
cd ag-ui
```

### 3.2 安装 Dojo 前端依赖

```bash
cd apps/dojo
pnpm install
```

### 3.3 启动 Dojo 前端

```bash
pnpm dev
```

Dojo 前端将在 `http://localhost:3000` 启动。

## 4. 运行 NanoClaw AG-UI 服务器

### 4.1 方法一：使用示例脚本

NanoClaw 项目提供了 AG-UI Dojo 测试示例脚本：

```bash
# 设置环境变量
$env:OPENAI_API_KEY="your_api_key_here"
$env:OPENAI_MODEL="gpt-4o-mini"

# 运行示例脚本
python examples/agui_dojo_test.py
```

### 4.2 方法二：使用内置服务器

NanoClaw 还提供了内置的 AG-UI 服务器：

```bash
# 设置环境变量
$env:OPENAI_API_KEY="your_api_key_here"
$env:OPENAI_MODEL="gpt-4o-mini"

# 运行内置服务器
python -m nanoclaw.agui.server
```

服务器将在 `http://localhost:8888` 启动。

## 5. 连接到 AG-UI Dojo

1. 打开浏览器并访问 `http://localhost:3000`
2. 在 Dojo 界面中，配置服务器 URL 为 `http://localhost:8888`
3. 从下拉列表中选择 "Microsoft 代理框架（Python）"
4. 点击 "Connect" 按钮连接到 NanoClaw AG-UI 服务器
5. 开始测试和探索 AG-UI 功能

## 6. 测试环境连接

### 6.1 验证服务器状态

访问 `http://localhost:8888/health` 检查服务器健康状态：

```json
{
  "status": "healthy",
  "service": "NanoClaw AG-UI Server"
}
```

### 6.2 测试 AG-UI 功能

在 Dojo 界面中，您可以测试以下 AG-UI 核心功能：

1. **基础聊天**：与代理进行基本对话
2. **工具渲染**：测试工具调用和响应
3. **人类参与（HITL）**：测试需要人类确认的场景
4. **生成式 UI**：测试流式状态更新
5. **基于工具的生成式 UI**：测试自定义 UI 组件
6. **共享状态**：测试双向状态同步
7. **预测性状态更新**：测试预测性状态更新

## 7. 自定义代理测试

### 7.1 创建自定义代理

```python
from agent_framework import Agent
from nanoclaw.agui.tools.backend import get_weather, search_restaurants

# 创建 OpenAI 聊天客户端
class OpenAIChatClient:
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model
        import openai
        openai.api_key = api_key
    
    # 实现必要的方法...

# 创建代理
agent = Agent(
    name="my_custom_agent",
    instructions="You are a helpful assistant.",
    client=OpenAIChatClient(api_key=api_key, model=model),
    tools=[get_weather, search_restaurants]
)
```

### 7.2 注册代理端点

```python
from fastapi import FastAPI
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
import uvicorn

app = FastAPI()

# 注册代理端点
add_agent_framework_fastapi_endpoint(
    app=app,
    agent=agent,
    path="/my_agent"
)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8888)
```

## 8. 故障排除

### 8.1 服务器连接问题

- 验证服务器是否在正确的端口上运行（默认：8888）
- 检查 Dojo 中的服务器 URL 是否与服务器地址匹配
- 确保没有防火墙阻止连接
- 在浏览器控制台中查找 CORS 错误

### 8.2 代理未显示

- 验证代理终结点是否已正确注册
- 检查服务器日志中是否存在任何启动错误
- 确保 `add_agent_framework_fastapi_endpoint` 调用已成功完成

### 8.3 环境变量问题

- 验证 `.env` 文件是否位于正确的目录中
- 检查是否已设置所有必需的环境变量
- 确保 API 密钥和终结点有效
- 更改环境变量后重启服务器

## 9. 项目结构

NanoClaw 项目中的 AG-UI 相关文件结构：

```
nanoclaw/
├── agui/
│   ├── tools/            # AG-UI 工具实现
│   │   └── backend.py    # 后端工具实现
│   ├── server.py         # AG-UI 服务器
│   └── server_with_state.py # 带状态管理的 AG-UI 服务器
├── examples/
│   └── agui_dojo_test.py # AG-UI Dojo 测试示例
└── tests/
    ├── test_ag_ui.py     # AG-UI 测试
    └── test_agui_integration.py # AG-UI 集成测试
```

## 10. 其他资源

- [AG-UI 官方文档](https://docs.ag-ui.com/introduction)
- [AG-UI GitHub 存储库](https://github.com/ag-ui-protocol/ag-ui)
- [Dojo 应用程序](https://dojo.ag-ui.com/)
- [Microsoft Agent Framework 文档](https://learn.microsoft.com/en-us/agent-framework/)

## 11. 常见问题

### Q: 为什么 Dojo 无法连接到我的服务器？
A: 请检查以下几点：
   1. 服务器是否正在运行
   2. 服务器 URL 是否正确
   3. 是否存在 CORS 配置问题
   4. 防火墙是否阻止了连接

### Q: 如何添加自定义工具到 AG-UI 代理？
A: 您可以在创建 Agent 实例时通过 `tools` 参数添加自定义工具，例如：
   ```python
   agent = Agent(
       name="my_agent",
       instructions="You are a helpful assistant.",
       client=chat_client,
       tools=[my_custom_tool1, my_custom_tool2]
   )
   ```

### Q: 如何测试 AG-UI 的状态管理功能？
A: 您可以使用 `nanoclaw.agui.server_with_state` 模块来启动带状态管理的服务器，或者在 Dojo 中测试 "共享状态" 和 "预测性状态更新" 功能。

## 12. 示例命令

### 启动 AG-UI 服务器

```powershell
# 设置环境变量
$env:OPENAI_API_KEY="your_api_key_here"
$env:OPENAI_MODEL="gpt-4o-mini"

# 运行 Dojo 测试示例
python examples/agui_dojo_test.py

# 或者运行内置服务器
python -m nanoclaw.agui.server
```

### 启动 Dojo 前端

```bash
# 在 ag-ui 存储库中
cd apps/dojo
pnpm dev
```

### 验证服务器状态

```bash
curl http://localhost:8888/health
```

---

通过本指南，您应该能够成功安装、配置和运行 AG-UI Dojo，以测试和调试 NanoClaw 的 AG-UI 功能。如果您遇到任何问题，请参考故障排除部分或查看相关文档。