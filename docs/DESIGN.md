# NanoClaw 设计文档

## 项目概述

NanoClaw 是一个简化版的 OpenClaw 项目，旨在提供轻量级的 Agent 框架，专注于核心功能，避免过度复杂的架构。

### 设计目标

- **轻量化**：简化 OpenClaw 的臃肿架构，保留核心功能
- **模块化**：清晰的组件分离，便于维护和扩展
- **高性能**：优化执行效率，减少不必要的开销
- **可观测**：集成 OpenTelemetry 实现全面的监控
- **安全**：内置 Docker 沙箱支持，确保执行安全

## 架构设计

### 核心组件

1. **前端**：ag-ui
2. **多 Agent 支持**
3. **MCP、Skill、工作流支持**
4. **模型客户端**：仅支持 OpenAI Client
5. **可观测性**：OpenTelemetry
6. **沙箱**：Docker

### 架构图

```
+------------------+
|    ag-ui (Web)   |
+------------------+
         |
+------------------+
|  API Gateway     |
+------------------+
         |
+------------------+
|  Agent Orchestrator |
+------------------+
         |
+------------------+
|  MCP & Skill     |
+------------------+
         |
+------------------+
| OpenAI Client    |
+------------------+
         |
+------------------+
| OpenTelemetry    |
+------------------+
         |
+------------------+
| Docker Sandbox   |
+------------------+
```

## 详细设计

### 1. 前端：ag-ui

- **技术栈**：React + TypeScript
- **功能**：
  - Agent 管理界面
  - 工作流编辑器
  - 执行监控
  - 结果展示
- **架构**：
  - 单页应用
  - 响应式设计
  - RESTful API 集成

#### 1.1 AG-UI 协议

AG-UI（Agent User Interaction Protocol）是一个标准化 Agent 与前端交互的协议，基于 HTTP POST 和 SSE（Server-Sent Events）实现流式响应。

**核心特性**：
- **流式响应**：通过 SSE 实时推送 Agent 响应
- **事件驱动**：支持多种事件类型（RUN_STARTED、TEXT_MESSAGE_CONTENT、RUN_FINISHED 等）
- **线程管理**：通过 threadId 维护会话连续性
- **协议格式**：
  - 请求格式：HTTP POST + JSON
  - 响应格式：SSE（Server-Sent Events）
  - 事件格式：`data: {json}\n\n`

**事件类型**：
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
| RUN_FINISHED | 运行完成 |
| RUN_ERROR | 运行错误 |

#### 1.2 AG-UI 服务器

使用 `agent-framework-ag-ui` 包实现：

```python
from agent_framework import Agent
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
import openai
from fastapi import FastAPI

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
    name="AGUIAssistant",
    instructions="You are a helpful assistant.",
    chat_client=chat_client,
)

app = FastAPI(title="AG-UI Server")
add_agent_framework_fastapi_endpoint(app, agent, "/")
```

#### 1.3 AG-UI 客户端

```python
from agent_framework import Agent
from agent_framework_ag_ui import AGUIChatClient

chat_client = AGUIChatClient(server_url="http://localhost:8888/")
agent = Agent(
    name="ClientAgent",
    chat_client=chat_client,
    instructions="You are a helpful assistant.",
)

thread = agent.create_session()
async for update in agent.run(message, session=thread, stream=True):
    if update.text:
        print(update.text)
```

#### 1.4 前端工具（Frontend Tools）

前端工具是在客户端本地执行的函数，允许 Agent 与用户本地环境交互。

**执行流程**：
1. 客户端向服务器发送工具声明
2. Agent 决定何时调用前端工具
3. 服务器通过 SSE 发送 `TOOL_CALL_REQUEST` 事件
4. 客户端在本地执行工具
5. 客户端通过 POST 请求将结果发送回服务器

```python
# 定义前端工具
def read_climate_sensors(include_temperature: bool = True, include_humidity: bool = True):
    """读取客户端传感器数据"""
    return {"temperature": 22.5, "humidity": 45.0}

FRONTEND_TOOLS = {
    "read_climate_sensors": read_climate_sensors,
}
```

**常见用例**：
- 读取本地传感器数据（GPS、温度）
- 访问客户端存储或首选项
- 执行 UI 操作
- 与设备特定功能交互

#### 1.5 后端工具（Backend Tools）

后端工具在服务器端执行，结果实时流式传输到客户端。

```python
from agent_framework import tool

@tool
def get_weather(location: str) -> str:
    """获取指定位置的天气"""
    return f"The weather in {location} is sunny with 22°C."

agent = Agent(
    name="TravelAssistant",
    chat_client=chat_client,
    tools=[get_weather],
)
```

**工具事件**：
- TOOL_CALL_START：工具执行开始
- TOOL_CALL_ARGS：工具参数（可能分块流式）
- TOOL_CALL_END：参数完成
- TOOL_CALL_RESULT：工具执行结果

#### 1.6 状态管理（State Management）

状态管理实现客户端与服务器之间的双向同步。

**核心特性**：
- 共享状态：客户端和服务器维护同步的状态视图
- 双向同步：可以从客户端或服务器更新状态
- 实时更新：通过 STATE_SNAPSHOT 和 STATE_DELTA 事件流式传输更改
- 预测性更新：当 LLM 生成工具参数时即可实时更新 UI

```python
from agent_framework_ag_ui import AgentFrameworkAgent

recipe_agent = AgentFrameworkAgent(
    agent=agent,
    state_schema={
        "recipe": {"type": "object", "description": "The current recipe"}
    },
    predict_state_config={
        "recipe": {"tool": "update_recipe", "tool_argument": "recipe"}
    },
    confirmation_strategy=RecipeConfirmationStrategy(),
)
```

**状态事件**：
- STATE_SNAPSHOT：状态完整快照
- STATE_DELTA：增量状态更新（JSON Patch 格式）

**确认策略**：
- DefaultConfirmationStrategy：通用消息
- RecipeConfirmationStrategy：食谱专用
- DocumentWriterConfirmationStrategy：文档编辑
- TaskPlannerConfirmationStrategy：任务规划

#### 1.7 安全考虑

**信任边界**：
- 最终用户（不受信任）：仅提供有限的定义输入
- 受信任的前端服务器：在最终用户与 AG-UI 服务器之间进行调解
- AG-UI 服务器（受信任）：处理经过验证的协议消息

**潜在威胁**：
1. 消息列表注入：恶意客户端注入系统消息
2. 工具注入：定义具有隐藏指令的工具
3. 状态注入：在状态值中嵌入隐藏指令
4. 上下文注入：源自不受信任源的上下文

**防御策略**：
- 输入验证和清理
- 敏感数据筛选
- 会话安全（加密安全的会话 ID）
- 权限检查

#### 1.8 A2UI 集成（Agent-Generated UIs）

A2UI（Agent-to-User Interface）是 Google 开发的开放标准，允许 Agent 生成丰富的、可更新的用户界面。NanoClaw 通过集成 A2UI 扩展了 AG-UI 的界面渲染能力，支持动态表单、数据可视化、工作流仪表板等复杂 UI 场景。

**核心特性**：

- **安全优先**：声明式数据格式，客户端维护预批准的组件目录
- **LLM 友好**：扁平组件列表结构，便于增量生成
- **框架无关**：支持 Lit、Web Components、React、Flutter 等多种渲染器
- **渐进式渲染**：支持增量更新，无需全量刷新

**架构**：

```
Agent → A2UI Encoder → AG-UI Transport → A2UI Renderer → User
```

**消息协议**：A2UI 通过扩展 AG-UI 协议传输，支持 `A2UI_RENDER`、`A2UI_EVENT`、`A2UI_ACTION` 等消息类型。

详细实现请参考 [A2UI_INTEGRATION.md](./A2UI_INTEGRATION.md)。

### 2. 多 Agent 支持

- **设计**：
  - 基于 Microsoft Agent Framework 的 Agent 管理
  - 支持并发执行
  - 消息传递机制
  - 多任务多线程支持
- **功能**：
  - Agent 生命周期管理
  - Agent 间通信
  - 资源隔离
  - 利用 Microsoft Agent Framework 的内置能力
  - 多任务并行处理
  - 线程池管理

### 3. Agent 记忆模块

- **设计**：
  - 使用 mem0 实现记忆功能
  - 持久化记忆存储
  - 记忆检索与管理
  - 记忆优先级机制
- **功能**：
  - 短期记忆
  - 长期记忆
  - 记忆检索
  - 记忆更新
  - 记忆清理

### 4. Agent Tool 模块

- **设计**：
  - 统一的工具接口
  - 工具注册与发现
  - 工具执行上下文管理
- **功能**：
  - MCP (Model Control Protocol) 作为工具类型
  - Skill 作为工具类型
  - 内置工具（如 exec 命令执行 shell 命令）
  - 自定义工具扩展

### 5. 工作流支持

- **设计**：
  - 基于 DAG 的工作流定义
  - 可视化工作流编辑器
  - 工作流执行引擎
- **功能**：
  - 工作流定义与管理
  - 工作流执行与监控
  - 工作流版本控制

### 6. 模型客户端：仅支持 OpenAI Client

- **设计**：
  - 轻量级 OpenAI API 封装
  - 支持流式响应
  - 错误处理与重试机制
- **功能**：
  - 模型参数配置
  - 会话管理
  - 响应缓存

### 7. 可观测性：OpenTelemetry

- **设计**：
  - 分布式追踪
  - 指标收集
  - 日志集成
  - Python 装饰器语法实现注入
- **功能**：
  - 全链路追踪
  - 性能监控
  - 异常检测
  - 装饰器式可观测性注入

### 8. 沙箱：Docker

- **设计**：
  - 隔离的执行环境
  - 资源限制
  - 安全策略
- **功能**：
  - 容器管理
  - 网络隔离
  - 文件系统隔离

## 技术栈

- **后端**：Python 3.10+
- **前端**：React + TypeScript
- **Agent 框架**：Microsoft Agent Framework + agent-framework-ag-ui
- **容器**：Docker
- **监控**：OpenTelemetry
- **API**：RESTful + WebSocket + SSE

## 部署架构

- **开发环境**：本地 Docker 容器
- **测试环境**：CI/CD 管道
- **生产环境**：容器编排（Kubernetes）

## 安全考虑

- **认证与授权**：JWT 认证
- **数据加密**：HTTPS + 敏感数据加密
- **沙箱隔离**：Docker 容器隔离
- **输入验证**：严格的输入验证
- **AG-UI 安全**：受信任的前端服务器模式、敏感数据筛选

## 性能优化

- **缓存策略**：响应缓存
- **并发处理**：异步执行
- **资源管理**：智能资源分配
- **负载均衡**：请求分发
- **SSE 流式传输**：减少响应延迟

## 未来扩展

- **模型支持**：扩展支持其他模型提供商
- **技能生态**：建立技能市场
- **多语言支持**：国际化
- **边缘部署**：支持边缘计算环境
