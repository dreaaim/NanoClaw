# NanoClaw 项目结构说明

## 项目目录结构

```
NanoClaw/
├── README.md              # 项目说明文档
├── setup.py               # 项目安装配置文件
├── LICENSE                # 许可证文件
├── CONTRIBUTING.md        # 贡献指南
├── nanoclaw/              # 主要包目录
│   ├── __init__.py        # 包初始化文件
│   ├── api/               # API 模块
│   │   ├── __init__.py
│   │   ├── routes.py      # API 路由
│   │   └── middleware.py  # API 中间件
│   ├── agent/             # Agent 模块
│   │   ├── __init__.py
│   │   ├── manager.py     # Agent 管理器
│   │   ├── communication.py # Agent 通信
│   │   ├── lifecycle.py   # Agent 生命周期管理
│   │   ├── memory.py      # Agent 记忆模块
│   │   └── tool.py        # Agent Tool 模块
│   ├── mcp/               # MCP 模块
│   │   ├── __init__.py
│   │   ├── protocol.py    # MCP 协议
│   │   └── handler.py     # MCP 处理器
│   ├── skill/             # Skill 模块
│   │   ├── __init__.py
│   │   ├── registry.py    # 技能注册
│   │   └── executor.py    # 技能执行器
│   ├── workflow/          # 工作流模块
│   │   ├── __init__.py
│   │   ├── engine.py      # 工作流引擎
│   │   ├── parser.py      # 工作流解析器
│   │   └── manager.py     # 工作流管理
│   ├── model/             # 模型客户端模块
│   │   ├── __init__.py
│   │   ├── openai.py      # OpenAI 客户端
│   │   └── cache.py       # 响应缓存
│   ├── observability/     # 可观测性模块
│   │   ├── __init__.py
│   │   ├── tracing.py     # 分布式追踪
│   │   ├── metrics.py     # 指标收集
│   │   ├── logging.py     # 日志集成
│   │   └── decorators.py  # 可观测性装饰器
│   ├── sandbox/           # 沙箱模块
│   │   ├── __init__.py
│   │   ├── docker.py      # Docker 管理
│   │   └── security.py    # 安全策略
│   ├── core/              # 核心模块
│   │   ├── __init__.py
│   │   └── config.py      # 配置管理
│   └── utils/             # 工具模块
│       ├── __init__.py
│       └── helpers.py     # 辅助函数
├── examples/              # 示例代码目录
│   └── example.py         # 使用示例
├── tests/                 # 测试代码目录
│   ├── test_agent.py      # Agent 测试
│   ├── test_mcp.py        # MCP 测试
│   ├── test_skill.py      # Skill 测试
│   ├── test_workflow.py   # 工作流测试
│   ├── test_model.py      # 模型客户端测试
│   ├── test_observability.py # 可观测性测试
│   └── test_sandbox.py    # 沙箱测试
└── docs/                  # 文档目录
    ├── DESIGN.md          # 设计文档
    ├── FEATURES.md        # 功能特性文档
    ├── TODO.md            # 待办事项
    └── PROJECT_STRUCTURE.md # 项目结构说明
```

## 模块说明

### 1. api/ 模块
- **routes.py**: 定义 API 路由，处理 HTTP 请求
- **middleware.py**: 实现 API 中间件，如认证、日志等

### 2. agent/ 模块
- **manager.py**: 管理 Agent 的创建、启动、停止等生命周期
- **communication.py**: 实现 Agent 间的通信机制
- **lifecycle.py**: 管理 Agent 的生命周期状态
- **memory.py**: 实现 Agent 记忆功能，包括短期记忆和长期记忆
- **tool.py**: 实现 Agent 工具系统，包括工具注册、发现和执行

### 3. mcp/ 模块
- **protocol.py**: 定义 MCP 协议规范
- **handler.py**: 处理 MCP 请求和响应

### 4. skill/ 模块
- **registry.py**: 管理技能的注册与发现
- **executor.py**: 执行技能逻辑

### 5. workflow/ 模块
- **engine.py**: 工作流执行引擎
- **parser.py**: 解析工作流定义
- **manager.py**: 管理工作流的创建、执行和监控

### 6. model/ 模块
- **openai.py**: OpenAI API 客户端封装
- **cache.py**: 实现响应缓存机制

### 7. observability/ 模块
- **tracing.py**: 实现分布式追踪
- **metrics.py**: 收集系统和业务指标
- **logging.py**: 集成日志系统
- **decorators.py**: 提供可观测性装饰器，简化追踪和监控的集成

### 8. sandbox/ 模块
- **docker.py**: 管理 Docker 容器
- **security.py**: 实现安全策略

### 9. core/ 模块
- **config.py**: 管理项目配置

### 10. utils/ 模块
- **helpers.py**: 提供通用辅助函数

## 开发规范

1. **模块职责单一**: 每个模块只负责一个特定功能
2. **接口设计清晰**: 模块间通过明确的接口进行通信
3. **代码风格一致**: 遵循 PEP 8 代码风格
4. **测试覆盖全面**: 为每个模块编写单元测试
5. **文档完整**: 为每个模块提供详细文档

## 部署说明

1. **开发环境**: 本地 Docker 容器
2. **测试环境**: CI/CD 管道
3. **生产环境**: Kubernetes 容器编排

## 扩展建议

1. **模型支持**: 可扩展支持其他模型提供商
2. **技能生态**: 可建立技能市场
3. **多语言支持**: 可实现国际化
4. **边缘部署**: 可支持边缘计算环境