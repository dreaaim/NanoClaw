# NanoClaw 需求记录

## 需求时间线

### 初始需求

**时间**：2026-02-28

**需求内容**：
创建 NanoClaw 项目，作为 OpenClaw 的简化版，专注于核心功能，避免过度复杂的架构。主要包含以下核心组件：

1. **前端**：ag-ui
2. **多 Agent 支持**
3. **MCP、Skill、工作流支持**
4. **模型客户端**：仅支持 OpenAI Client
5. **可观测性**：OpenTelemetry
6. **沙箱**：Docker

### 补充需求

**时间**：2026-02-28

**需求内容**：
- **Agent 框架**：使用 Microsoft Agent Framework

### 追加设计要求

**时间**：2026-02-28

**需求内容**：
1. **多任务多线程支持**
2. **Agent 记忆模块**
3. **Agent Tool 模块**：
   - MCP 作为 Tool 模块的一种类型
   - Skill 作为 Tool 模块的一种类型
4. **可观测性**：通过 Python 装饰器语法实现注入
5. **内置工具**：Tool 模块需要有基本的内置工具，如 exec 命令执行 shell 命令

### 补充需求：Agent 记忆实现

**时间**：2026-02-28

**需求内容**：
- **Agent 记忆**：使用 mem0 实现

### 新增需求：A2UI 集成

**时间**：2026-02-28

**需求内容**：
- **A2UI 集成**：使用 Google 的 A2UI 作为 Agent-Generated UIs 的前端界面渲染引擎
- **集成目标**：将 A2UI 与项目内的 AG-UI 模块集成，实现前端界面渲染
- **参考实现**：https://github.com/google/A2UI

## 需求详细说明

### 1. 前端：ag-ui
- **技术栈**：React + TypeScript
- **功能**：Agent 管理界面、工作流编辑器、执行监控、结果展示
- **架构**：单页应用、响应式设计、RESTful API 集成

### 2. 多 Agent 支持
- **基础**：基于 Microsoft Agent Framework
- **核心功能**：
  - Agent 生命周期管理
  - Agent 间通信
  - 并发执行
  - 多任务多线程支持
  - 线程池管理
  - 与 Microsoft 生态系统集成

### 3. Agent 记忆模块
- **实现**：使用 mem0 实现
- **设计**：持久化记忆存储、记忆检索与管理、记忆优先级机制
- **功能**：短期记忆、长期记忆、记忆检索、记忆更新、记忆清理

### 4. Agent Tool 模块
- **设计**：统一的工具接口、工具注册与发现、工具执行上下文管理
- **工具类型**：
  - MCP (Model Control Protocol) 作为工具类型
  - Skill 作为工具类型
  - 内置工具（如 exec 命令执行 shell 命令）
  - 自定义工具扩展

### 5. 工作流支持
- **设计**：基于 DAG 的工作流定义、可视化工作流编辑器、工作流执行引擎
- **功能**：工作流定义与管理、工作流执行与监控、工作流版本控制

### 6. 模型客户端：OpenAI Client
- **设计**：轻量级 OpenAI API 封装、支持流式响应、错误处理与重试机制
- **功能**：模型参数配置、会话管理、响应缓存

### 7. 可观测性：OpenTelemetry
- **设计**：分布式追踪、指标收集、日志集成、Python 装饰器语法实现注入
- **功能**：全链路追踪、性能监控、异常检测、装饰器式可观测性注入

### 8. 沙箱：Docker
- **设计**：隔离的执行环境、资源限制、安全策略
- **功能**：容器管理、网络隔离、文件系统隔离

### 9. A2UI 界面渲染
- **实现**：集成 Google A2UI 作为 Agent-Generated UIs 前端
- **设计**：
  - A2UI 协议与 AG-UI 协议集成
  - A2UI Encoder 编码器服务
  - Lit Renderer 参考实现
  - 组件目录安全策略
- **功能**：
  - 动态表单生成
  - 数据卡片展示
  - 列表渲染
  - 增量 UI 更新
  - 事件驱动的用户交互

## 技术栈

- **后端**：Python 3.10+
- **前端**：React + TypeScript + Lit
- **Agent 框架**：Microsoft Agent Framework
- **UI 协议**：AG-UI + A2UI
- **容器**：Docker
- **监控**：OpenTelemetry
- **API**：RESTful + WebSocket + SSE

## 设计目标

- **轻量化**：简化 OpenClaw 的臃肿架构，保留核心功能
- **模块化**：清晰的组件分离，便于维护和扩展
- **高性能**：优化执行效率，减少不必要的开销
- **可观测**：集成 OpenTelemetry 实现全面的监控
- **安全**：内置 Docker 沙箱支持，确保执行安全
