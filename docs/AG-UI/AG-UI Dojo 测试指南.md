# AG-UI Dojo 测试指南

本文档详细介绍了如何使用 AG-UI Dojo 测试和探索 NanoClaw 中的 AG-UI 功能，包括环境准备、服务器配置、Dojo 连接以及各种 AG-UI 功能的测试方法。

## 1. 环境准备

### 1.1 系统要求

- Python 3.10 或更高版本
- Node.js 16.x 或更高版本
- pnpm（用于运行 Dojo 前端）
- OpenAI API 密钥或 Azure OpenAI 终结点

### 1.2 依赖安装

首先，确保安装了所有必要的依赖项：

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 或使用 uv 进行依赖管理
uv sync

# 安装 pnpm（如果尚未安装）
npm install -g pnpm
```

## 2. 安装 AG-UI Dojo

### 2.1 克隆 AG-UI 存储库

```bash
git clone https://github.com/ag-oss/ag-ui.git
cd ag-ui
```

### 2.2 安装 Dojo 前端依赖

```bash
cd apps/dojo
pnpm install
```

## 3. 配置 NanoClaw AG-UI 服务器

### 3.1 设置环境变量

创建并配置 `.env` 文件：

```bash
cp .env.example .env
```

编辑 `.env` 文件，添加您的 API 密钥：

```
# OpenAI 配置
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini

# 或 Azure OpenAI 配置
# AZURE_OPENAI_ENDPOINT=your_endpoint_here
# AZURE_OPENAI_API_KEY=your_api_key_here
# AZURE_OPENAI_CHAT_DEPLOYMENT_NAME=your_deployment_here
```

### 3.2 启动 NanoClaw AG-UI 服务器

使用以下命令启动服务器：

```bash
# 使用示例测试服务器
python examples/agui_dojo_test.py

# 或使用主服务器
python -m nanoclaw.agui.server
```

默认情况下，服务器将运行在 `http://localhost:8888`。

## 4. 启动 AG-UI Dojo

在另一个终端窗口中，启动 Dojo 前端：

```bash
cd ag-ui/apps/dojo
pnpm dev
```

Dojo 前端将在 `http://localhost:3000` 运行。

## 5. 连接到 NanoClaw 代理

1. 在浏览器中打开 `http://localhost:3000`
2. 在 Dojo 界面中，将服务器 URL 配置为 `http://localhost:8888`
3. 从下拉列表中选择相应的代理（默认为根路径 "/"）
4. 点击 "Connect" 按钮建立连接

## 6. 测试 AG-UI 功能

### 6.1 1. 基础聊天功能

**测试步骤：**
1. 在 Dojo 聊天输入框中输入简单问题，例如："你好，你能做什么？"
2. 观察代理的响应，确保它能正常回答问题
3. 测试多轮对话，确保上下文保持正确

**预期结果：** 代理应能理解并回应各种问题，保持对话的连贯性。

### 6.2 2. 后端工具渲染

**测试步骤：**
1. 测试天气查询工具："北京的天气如何？"
2. 测试餐厅搜索工具："上海的意大利餐厅"
3. 测试数学计算工具："12345 + 67890 等于多少？"
4. 测试时间查询工具："现在几点了？"

**预期结果：** 代理应使用相应的工具获取信息并呈现给用户，显示工具执行结果。

### 6.3 3. 人类参与（HITL）

**测试步骤：**
1. 发送需要人类确认的请求，例如："我想预订明天的会议"
2. 观察 Dojo 界面是否显示需要人类确认的提示
3. 点击确认或拒绝按钮，观察代理的响应

**预期结果：** 当需要人类参与时，Dojo 应显示确认界面，代理应根据人类的选择继续执行。

### 6.4 4. 生成式 UI（流式状态更新）

**测试步骤：**
1. 发送需要生成详细内容的请求，例如："帮我写一篇关于人工智能的短文"
2. 观察响应是否以流式方式显示
3. 检查状态更新是否实时反映在界面上

**预期结果：** 代理应流式返回内容，Dojo 界面应实时更新显示。

### 6.5 5. 基于工具的生成式 UI

**测试步骤：**
1. 测试需要使用工具并生成 UI 的场景，例如："比较北京和上海的天气"
2. 观察 Dojo 是否显示工具执行过程和结果的可视化界面

**预期结果：** 代理应使用工具获取数据，并通过生成式 UI 呈现比较结果。

### 6.6 6. 共享状态

**测试步骤：**
1. 发送设置状态的请求，例如："记住我的名字是张三"
2. 后续发送需要使用该状态的请求，例如："我叫什么名字？"
3. 观察代理是否能正确使用之前设置的状态

**预期结果：** 代理应能记住并使用之前设置的状态信息。

### 6.7 7. 预测性状态更新

**测试步骤：**
1. 发送需要多步骤处理的请求，例如："帮我规划一个周末旅行"
2. 观察 Dojo 界面是否显示预测性的状态更新
3. 检查状态更新是否准确反映代理的处理过程

**预期结果：** Dojo 应显示预测性的状态更新，提供更流畅的用户体验。

## 7. 集成自定义代理

### 7.1 创建自定义代理

```python
from agent_framework import Agent
from nanoclaw.model.openai import OpenAIClient

# 创建 OpenAI 客户端
openai_client = OpenAIClient(api_key=os.getenv("OPENAI_API_KEY"))

# 创建聊天客户端
class CustomChatClient:
    def __init__(self, openai_client, model):
        self.openai_client = openai_client
        self.model = model
    
    def get_response(self, messages, stream=False, **kwargs):
        # 实现响应逻辑
        # ...

# 创建代理
agent = Agent(
    name="my_custom_agent",
    instructions="You are a custom assistant.",
    client=CustomChatClient(openai_client, "gpt-4o-mini"),
    tools=[],  # 添加自定义工具
)
```

### 7.2 注册到服务器

```python
from fastapi import FastAPI
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint

app = FastAPI()

# 注册代理端点
add_agent_framework_fastapi_endpoint(
    app=app,
    path="/my_custom_agent",
    agent=agent,
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8888)
```

### 7.3 在 Dojo 中测试

1. 启动自定义服务器
2. 在 Dojo 中设置服务器 URL 为 `http://localhost:8888`
3. 从下拉列表中选择 "my_custom_agent"
4. 开始测试自定义代理

## 8. 故障排除指南

### 8.1 服务器连接问题

**症状：** Dojo 无法连接到服务器

**解决方案：**
- 验证服务器是否在正确的端口上运行（默认：8888）
- 检查 Dojo 中的服务器 URL 是否与服务器地址匹配
- 确保没有防火墙阻止连接
- 在浏览器控制台中查找 CORS 错误
- 检查服务器日志是否有错误信息

### 8.2 代理未显示

**症状：** 代理未显示在 Dojo 下拉列表中

**解决方案：**
- 验证代理终结点是否已正确注册
- 检查服务器日志中是否存在任何启动错误
- 确保 `add_agent_framework_fastapi_endpoint` 调用已成功完成
- 尝试访问 `http://localhost:8888/health` 检查服务器是否正常运行

### 8.3 环境变量问题

**症状：** 看到身份验证错误或模型加载失败

**解决方案：**
- 验证 `.env` 文件是否位于正确的目录中
- 检查是否已设置所有必需的环境变量
- 确保 API 密钥和终结点有效
- 更改环境变量后重启服务器

### 8.4 工具执行问题

**症状：** 工具调用失败或返回错误

**解决方案：**
- 检查工具函数的实现是否正确
- 验证工具所需的依赖项是否已安装
- 检查工具调用参数是否正确
- 查看服务器日志中的详细错误信息

### 8.5 流式响应问题

**症状：** 响应未以流式方式显示或显示不完整

**解决方案：**
- 检查网络连接是否稳定
- 验证服务器是否正确实现了流式响应
- 尝试使用不同的浏览器
- 检查服务器日志中是否有相关错误

## 9. 项目结构

NanoClaw 项目中的 AG-UI 相关文件结构：

```
nanoclaw/
├── agui/
│   ├── server.py              # AG-UI 服务器实现
│   ├── server_with_state.py   # 带状态管理的 AG-UI 服务器
│   ├── tools/                 # AG-UI 工具实现
│   │   └── backend.py         # 后端工具实现
│   └── state/                 # 状态管理相关代码
├── examples/
│   ├── agui_dojo_test.py      # AG-UI Dojo 测试示例
│   └── agui_example.py        # AG-UI 基本示例
└── tests/
    ├── test_ag_ui.py          # AG-UI 测试
    └── test_agui_integration.py # AG-UI 集成测试
```

## 10. 最佳实践

1. **使用环境变量**：始终通过环境变量管理 API 密钥和敏感配置
2. **测试工具**：在集成到 AG-UI 之前，单独测试每个工具的功能
3. **监控日志**：密切关注服务器日志，以便快速识别和解决问题
4. **逐步测试**：从基础功能开始，逐步测试更复杂的功能
5. **文档化**：记录您的代理配置和测试结果，以便团队成员参考

## 11. 相关资源

- [AG-UI 官方文档](https://docs.ag-ui.com/introduction)
- [AG-UI GitHub 存储库](https://github.com/ag-ui-protocol/ag-ui)
- [Dojo 应用程序](https://dojo.ag-ui.com/)
- [Microsoft Agent Framework 文档](https://learn.microsoft.com/en-us/agent-framework/)
- [NanoClaw AG-UI 集成文档](https://github.com/NanoClaw/NanoClaw/blob/main/docs/AG_UI_INTEGRATION.md)

## 12. 常见问题

### Q: Dojo 连接超时怎么办？
A: 检查服务器是否正在运行，确保端口正确，并且没有防火墙阻止连接。

### Q: 工具调用失败如何排查？
A: 查看服务器日志中的详细错误信息，检查工具实现和参数传递是否正确。

### Q: 如何添加自定义工具到 AG-UI 代理？
A: 在创建 Agent 实例时，将自定义工具函数添加到 `tools` 参数中。

### Q: 流式响应不工作怎么办？
A: 检查网络连接，验证服务器是否正确实现了流式响应，尝试使用不同的浏览器。

### Q: 如何在生产环境中部署 AG-UI 服务器？
A: 使用 Gunicorn 或 uWSGI 作为 WSGI 服务器，配置适当的 CORS 设置，并使用环境变量管理敏感信息。

---

通过本指南，您应该能够成功设置和测试 NanoClaw 的 AG-UI 功能，使用 AG-UI Dojo 探索各种功能，并解决可能遇到的问题。如果您有任何其他问题，请参考相关文档或寻求社区支持。