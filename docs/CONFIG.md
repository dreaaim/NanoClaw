# NanoClaw 配置说明文档

## 概述

本文档详细介绍 NanoClaw 项目中所有模块的配置选项，包括环境变量配置、配置文件格式、配置优先级以及各模块的详细配置说明。NanoClaw 采用灵活的配置系统，支持从环境变量、配置文件或代码中加载配置，满足不同部署场景的需求。

## 配置系统架构

### 配置加载顺序

NanoClaw 的配置加载遵循以下优先级顺序（从高到低）：

1. **代码直接赋值** - 最高优先级，代码中直接传入的配置值
2. **环境变量** - 次优先级，会覆盖配置文件中的默认值
3. **配置文件** - 基础配置，包括 YAML、JSON 等格式
4. **默认配置** - 最低优先级，系统内置的默认值

这种优先级设计确保了配置的灵活性，同时保持了配置的层次性和可维护性。在实际使用中，建议使用环境变量来覆盖特定环境的配置，而将通用配置放在配置文件中管理。

### 配置目录结构

```
nanoclaw/
├── config/
│   ├── default.yaml         
│   ├── # 默认配置文件 development.yaml      # 开发环境配置
│   ├── production.yaml       # 生产环境配置
│   └── test.yaml             # 测试环境配置
├── core/
│   └── config.py             # 配置加载核心逻辑
└── ...
```

## 核心配置

### 基础配置项

以下是 NanoClaw 的核心基础配置项，涵盖服务名称、日志级别、运行模式等通用设置：

```python
from nanoclaw.core.config import Config

# 方式一：代码配置
config = Config()
config.service_name = "nanoclaw"
config.log_level = "INFO"
config.debug = False
config.environment = "development"

# 方式二：从环境变量加载
config = Config.from_env()

# 方式三：从配置文件加载
config = Config.from_yaml("config/production.yaml")
```

### 环境变量配置

NanoClaw 支持通过环境变量进行配置，这种方式特别适合容器化部署和 CI/CD 流程。以下是所有支持的环境变量：

| 环境变量 | 类型 | 默认值 | 说明 |
|---------|------|--------|------|
| NANOCLAW_SERVICE_NAME | string | nanoclaw | 服务名称，用于追踪和日志 |
| NANOCLAW_ENVIRONMENT | string | development | 运行环境，可选值：development, test, production |
| NANOCLAW_DEBUG | boolean | false | 是否开启调试模式 |
| NANOCLAW_LOG_LEVEL | string | INFO | 日志级别，可选值：DEBUG, INFO, WARNING, ERROR, CRITICAL |
| NANOCLAW_CONFIG_FILE | string | - | 配置文件路径，指定时从文件加载配置 |
| NANOCLAW_HOST | string | 0.0.0.0 | 服务监听地址 |
| NANOCLAW_PORT | integer | 8000 | 服务监听端口 |
| NANOCLAW_WORKERS | integer | 1 | 工作进程数 |
| NANOCLAW_TIMEOUT | integer | 60 | 请求超时时间（秒） |

### 配置文件格式

#### YAML 格式配置

YAML 格式是 NanoClaw 推荐使用的配置文件格式，结构清晰，易于阅读和维护：

```yaml
# config/default.yaml
service:
  name: nanoclaw
  environment: development
  debug: false
  host: 0.0.0.0
  port: 8000

logging:
  level: INFO
  format: json
  output: stdout

server:
  workers: 1
  timeout: 60
  max_requests: 1000

security:
  cors_enabled: true
  cors_origins:
    - http://localhost:3000
    - http://localhost:8080
  allowed_hosts:
    - localhost
    - "*.example.com"
```

#### JSON 格式配置

JSON 格式配置适合需要与其他系统集成的场景：

```json
{
  "service": {
    "name": "nanoclaw",
    "environment": "production",
    "debug": false,
    "host": "0.0.0.0",
    "port": 8000
  },
  "logging": {
    "level": "INFO",
    "format": "json",
    "output": "stdout"
  },
  "server": {
    "workers": 4,
    "timeout": 60,
    "max_requests": 1000
  },
  "security": {
    "cors_enabled": true,
    "cors_origins": ["http://localhost:3000"],
    "allowed_hosts": ["localhost"]
  }
}
```

## Agent 模块配置

### Agent 管理器配置

Agent 管理器负责创建和管理 Agent 实例，以下是相关配置项：

```python
from nanoclaw.agent.manager import AgentManager

config = {
    "max_agents": 100,                    # 最大 Agent 数量
    "default_timeout": 300,               # 默认超时时间（秒）
    "enable_lifecycle_hooks": True,       # 启用生命周期钩子
    "enable_memory": True,                # 启用记忆功能
    "default_memory_limit": 1000,          # 默认记忆条数上限
    "enable_tools": True,                 # 启用工具功能
    "default_tools": [],                   # 默认工具列表
}

manager = AgentManager(**config)
```

### 环境变量配置

Agent 模块支持以下环境变量配置：

| 环境变量 | 类型 | 默认值 | 说明 |
|---------|------|--------|------|
| NANOCLAW_MAX_AGENTS | integer | 100 | 最大并发 Agent 数量 |
| NANOCLAW_AGENT_TIMEOUT | integer | 300 | Agent 操作超时时间（秒） |
| NANOCLAW_ENABLE_AGENT_MEMORY | boolean | true | 是否启用 Agent 记忆 |
| NANOCLAW_AGENT_MEMORY_LIMIT | integer | 1000 | 记忆条数上限 |
| NANOCLAW_ENABLE_AGENT_TOOLS | boolean | true | 是否启用 Agent 工具 |
| NANOCLAW_AGENT_DEFAULT_INSTRUCTIONS | string | - | Agent 默认指令 |

## Agent 记忆模块配置

### mem0 配置

Agent 记忆模块基于 mem0 实现，支持多种存储后端和嵌入模型：

```python
# 方式一：代码配置
from nanoclaw.agent.memory import AgentMemory

memory = AgentMemory(
    provider="chroma",                    # 存储后端：chroma, sqlite, postgres
    collection_name="nanoclaw_memory",   # 集合名称
    embedding_model="gpt-4o-mini",       # 嵌入模型
    short_term_limit=100,                # 短期记忆上限
    api_key=os.getenv("OPENAI_API_KEY") # API 密钥
)
```

### 环境变量配置

| 环境变量 | 类型 | 默认值 | 说明 |
|---------|------|--------|------|
| MEMORY_PROVIDER | string | chroma | 存储后端类型 |
| MEMORY_COLLECTION | string | nanoclaw_memory | 集合名称 |
| MEMORY_EMBEDDING_MODEL | string | gpt-4o-mini | 嵌入模型 |
| MEMORY_SHORT_TERM_LIMIT | integer | 100 | 短期记忆上限 |
| MEMORY_LONG_TERM_ENABLED | boolean | true | 是否启用长期记忆 |
| MEMORY_API_KEY | string | - | API 密钥 |

### 配置文件格式

```yaml
# config/memory.yaml
memory:
  provider: chroma
  collection_name: nanoclaw_memory
  embedding_model: gpt-4o-mini
  short_term_limit: 100
  long_term_enabled: true
  
  chroma:
    persist_directory: ./data/chroma
    distance_metric: cosine
  
  sqlite:
    database_path: ./data/memory.db
  
  postgres:
    host: localhost
    port: 5432
    database: nanoclaw
    username: user
    password: password
```

## Agent 工具模块配置

### 工具注册配置

工具模块支持灵活的注册和配置机制：

```python
from nanoclaw.tools import ToolRegistry, ToolExecutor

# 工具注册表配置
registry_config = {
    "enable_auto_register": True,        # 自动注册内置工具
    "enable_tool_cache": True,           # 启用工具结果缓存
    "cache_ttl": 3600,                   # 缓存有效期（秒）
    "enable_approval": False,            # 是否需要审批
}

registry = ToolRegistry(**registry_config)

# 工具执行器配置
executor_config = {
    "timeout": 60,                       # 执行超时时间
    "enable_retry": True,                # 启用重试
    "max_retries": 3,                    # 最大重试次数
    "retry_delay": 1,                    # 重试延迟（秒）
    "enable_sandbox": True,               # 在沙箱中执行
}

executor = ToolExecutor(**executor_config)
```

### 环境变量配置

| 环境变量 | 类型 | 默认值 | 说明 |
|---------|------|--------|------|
| NANOCLAW_ENABLE_TOOL_CACHE | boolean | true | 启用工具缓存 |
| NANOCLAW_TOOL_CACHE_TTL | integer | 3600 | 缓存 TTL（秒） |
| NANOCLAW_TOOL_TIMEOUT | integer | 60 | 工具执行超时 |
| NANOCLAW_TOOL_ENABLE_RETRY | boolean | true | 启用重试 |
| NANOCLAW_TOOL_MAX_RETRIES | integer | 3 | 最大重试次数 |
| NANOCLAW_ENABLE_SANDBOX | boolean | true | 启用沙箱执行 |

### 内置工具配置

#### ExecTool 配置

ExecTool 用于执行 Shell 命令，需要谨慎配置以确保安全：

```yaml
# config/tools/exec.yaml
tools:
  exec:
    enabled: true
    allowed_commands:
      - python
      - node
      - npm
      - git
    denied_commands:
      - rm
      - del
      - format
    timeout: 30
    shell: /bin/bash
    env_whitelist: []
    env_blacklist:
      - API_KEY
      - SECRET
```

#### HTTPRequestTool 配置

HTTPRequestTool 用于发起 HTTP 请求：

```yaml
tools:
  http:
    enabled: true
    timeout: 30
    max_response_size: 10485760    # 10MB
    allowed_methods:
      - GET
      - POST
      - PUT
      - DELETE
    blocked_hosts:
      - internal.example.com
    verify_ssl: true
    proxies: {}
```

## AG-UI 模块配置

### 服务器配置

AG-UI 模块负责前端与 Agent 的交互：

```python
from nanoclaw.agui import AGUIConfig

config = AGUIConfig(
    host="0.0.0.0",
    port=8888,
    cors_enabled=True,
    cors_origins=["*"],
    max_message_size=1048576,           # 1MB
    stream_timeout=300,                 # 流式超时
    enable_tools=True,                  # 启用工具
    enable_state_management=True,        # 启用状态管理
)
```

### 环境变量配置

| 环境变量 | 类型 | 默认值 | 说明 |
|---------|------|--------|------|
| AGUI_HOST | string | 0.0.0.0 | 服务地址 |
| AGUI_PORT | integer | 8888 | 服务端口 |
| AGUI_CORS_ENABLED | boolean | true | 启用 CORS |
| AGUI_CORS_ORIGINS | string | * | CORS 允许的源 |
| AGUI_MAX_MESSAGE_SIZE | integer | 1048576 | 最大消息大小 |
| AGUI_STREAM_TIMEOUT | integer | 300 | 流式超时时间 |
| AGUI_ENABLE_TOOLS | boolean | true | 启用工具 |
| AGUI_ENABLE_STATE | boolean | true | 启用状态管理 |

### OpenAI 配置

AG-UI 需要配置 OpenAI 服务：

```yaml
# config/openai.yaml
openai:
  api_key: ${OPENAI_API_KEY}
  model: gpt-4o-mini
```

环境变量：

| 环境变量 | 说明 |
|---------|------|
| OPENAI_API_KEY | OpenAI API 密钥 |
| OPENAI_MODEL | 模型名称（默认: gpt-4o-mini） |

## 可观测性模块配置

### OpenTelemetry 配置

可观测性模块基于 OpenTelemetry 实现：

```python
from nanoclaw.observability import ObservabilityConfig

config = ObservabilityConfig(
    service_name="nanoclaw",
    console_exporter=True,               # 启用控制台导出器
    otlp_exporter=False,                 # 启用 OTLP 导出器
    jaeger_exporter=False,               # 启用 Jaeger 导出器
    log_level="INFO",
)
```

### 环境变量配置

| 环境变量 | 类型 | 默认值 | 说明 |
|---------|------|--------|------|
| OTEL_SERVICE_NAME | string | nanoclaw | 服务名称 |
| OTEL_EXPORTER_OTLP_ENDPOINT | string | - | OTLP 端点 |
| OTEL_EXPORTER_OTLP_PROTOCOL | string | grpc | OTLP 协议 |
| OTEL_EXPORTER_JAEGER_ENDPOINT | string | - | Jaeger 端点 |
| JAEGER_AGENT_HOST | string | localhost | Jaeger Agent 主机 |
| JAEGER_AGENT_PORT | integer | 6831 | Jaeger Agent 端口 |
| NANOCLAW_ENABLE_CONSOLE_EXPORTER | boolean | false | 启用控制台导出器 |
| NANOCLAW_LOG_LEVEL | string | INFO | 日志级别 |

### 配置文件格式

```yaml
# config/observability.yaml
observability:
  service_name: nanoclaw
  
  tracing:
    enabled: true
    sample_rate: 1.0
    console_exporter: true
    
  metrics:
    enabled: true
    export_interval: 60
    
  logging:
    enabled: true
    level: INFO
    format: json
    
  exporters:
    console:
      enabled: true
      
    otlp:
      enabled: false
      endpoint: http://localhost:4317
      protocol: grpc
      
    jaeger:
      enabled: false
      agent_host: localhost
      agent_port: 6831
```

## Sandbox 模块配置

### Docker 沙箱配置

沙箱模块为 Agent 提供安全的代码执行环境：

```python
from nanoclaw.sandbox import SandboxConfig

config = SandboxConfig(
    enabled=True,
    docker_image="python:3.10-slim",
    memory_limit="512m",
    cpu_limit=0.5,
    timeout=300,
    network_mode="none",
    disk_limit="1g",
)
```

### 环境变量配置

| 环境变量 | 类型 | 默认值 | 说明 |
|---------|------|--------|------|
| SANDBOX_ENABLED | boolean | true | 是否启用沙箱 |
| SANDBOX_DOCKER_HOST | string | unix:///var/run/docker.sock | Docker 主机 |
| SANDBOX_DOCKER_IMAGE | string | python:3.10-slim | Docker 镜像 |
| SANDBOX_MEMORY_LIMIT | string | 512m | 内存限制 |
| SANDBOX_CPU_LIMIT | float | 0.5 | CPU 限制 |
| SANDBOX_TIMEOUT | integer | 300 | 超时时间（秒） |
| SANDBOX_DISK_LIMIT | string | 1g | 磁盘限制 |
| SANDBOX_NETWORK_MODE | string | none | 网络模式 |

### 配置文件格式

```yaml
# config/sandbox.yaml
sandbox:
  enabled: true
  docker:
    host: unix:///var/run/docker.sock
    image: python:3.10-slim
    network_mode: none
  resources:
    memory_limit: 512m
    cpu_limit: 0.5
    timeout: 300
    disk_limit: 1g
  filesystem:
    readonly_paths:
      - /usr
      - /lib
    writable_paths:
      - /tmp/workspace
  security:
    enable_privileged_mode: false
    cap_drop:
      - ALL
```

## 模型客户端配置

### OpenAI 客户端配置

```python
from nanoclaw.model.openai import OpenAIClient

config = OpenAIClient(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=None,                      # 自定义端点
    model="gpt-4o-mini",
    temperature=0.7,
    max_tokens=2000,
    timeout=60,
    max_retries=3,
    enable_cache=False,
)
```

### 环境变量配置

| 环境变量 | 类型 | 默认值 | 说明 |
|---------|------|--------|------|
| OPENAI_API_KEY | string | - | OpenAI API 密钥 |
| OPENAI_BASE_URL | string | https://api.openai.com/v1 | 基础 URL |
| OPENAI_MODEL | string | gpt-4o-mini | 默认模型 |
| OPENAI_TEMPERATURE | float | 0.7 | 温度参数 |
| OPENAI_MAX_TOKENS | integer | 2000 | 最大 token 数 |
| OPENAI_TIMEOUT | integer | 60 | 超时时间 |
| OPENAI_MAX_RETRIES | integer | 3 | 最大重试次数 |
| OPENAI_ENABLE_CACHE | boolean | false | 启用响应缓存 |

### OpenAI 配置

```yaml
# config/model/openai.yaml
model:
  provider: openai
  
  openai:
    api_key: ${OPENAI_API_KEY}
    model: gpt-4o-mini
    
  parameters:
    temperature: 0.7
    max_tokens: 2000
```

## 完整配置示例

### 开发环境配置

以下是开发环境的完整配置示例，包含了所有模块的推荐配置：

```yaml
# config/development.yaml
service:
  name: nanoclaw-dev
  environment: development
  debug: true
  host: 0.0.0.0
  port: 8000

logging:
  level: DEBUG
  format: pretty
  output: stdout

agent:
  max_agents: 10
  agent_timeout: 60
  enable_memory: true
  enable_tools: true

memory:
  provider: chroma
  collection_name: nanoclaw_dev
  embedding_model: gpt-4o-mini
  short_term_limit: 50

tools:
  enable_cache: true
  tool_timeout: 30
  enable_sandbox: true

agui:
  host: 0.0.0.0
  port: 8888
  cors_enabled: true
  cors_origins:
    - http://localhost:3000

observability:
  service_name: nanoclaw-dev
  console_exporter: true
  log_level: DEBUG

sandbox:
  enabled: true
  docker_image: python:3.10-slim
  memory_limit: 256m
  timeout: 60

model:
  provider: openai
  model: gpt-4o-mini
```

### 生产环境配置

以下是生产环境的完整配置示例，强调安全性和稳定性：

```yaml
# config/production.yaml
service:
  name: nanoclaw
  environment: production
  debug: false
  host: 0.0.0.0
  port: 8000
  workers: 4

logging:
  level: INFO
  format: json
  output: stdout

security:
  cors_enabled: true
  cors_origins:
    - https://app.example.com
  allowed_hosts:
    - api.example.com
  rate_limit:
    enabled: true
    requests_per_minute: 60

agent:
  max_agents: 100
  agent_timeout: 300
  enable_memory: true
  enable_tools: true

memory:
  provider: postgres
  collection_name: nanoclaw_prod
  embedding_model: gpt-4o-mini
  short_term_limit: 1000

tools:
  enable_cache: true
  tool_timeout: 60
  enable_sandbox: true
  enable_approval: true

agui:
  host: 0.0.0.0
  port: 8888
  cors_enabled: true
  cors_origins:
    - https://app.example.com

observability:
  service_name: nanoclaw-prod
  console_exporter: false
  otlp_exporter: true
  otlp_endpoint: ${OTLP_ENDPOINT}
  log_level: INFO

sandbox:
  enabled: true
  docker_image: python:3.10-slim
  memory_limit: 512m
  cpu_limit: 1.0
  timeout: 300
  network_mode: none

model:
  provider: openai
  model: gpt-4o-mini
```

## 配置验证

### 配置验证器

NanoClaw 提供了配置验证功能，可以在启动前检查配置的正确性：

```python
from nanoclaw.core.config import Config, ConfigValidator

# 加载配置
config = Config.from_yaml("config/production.yaml")

# 验证配置
validator = ConfigValidator()
errors = validator.validate(config)

if errors:
    print("配置验证失败：")
    for error in errors:
        print(f"  - {error}")
else:
    print("配置验证通过")
```

### 常见配置错误

1. **环境变量未设置**：确保所有必需的环境变量都已设置
2. **配置文件格式错误**：检查 YAML 或 JSON 语法是否正确
3. **端口冲突**：确保端口未被其他服务占用
4. **权限不足**：确保有权限访问 Docker socket 等资源
5. **API 密钥无效**：验证 API 密钥是否正确

## 相关文档

- [入门指引](./GETTING_STARTED.md)
- [部署文档](./DEPLOYMENT.md)
- [设计文档](./DESIGN.md)
- [项目结构](./PROJECT_STRUCTURE.md)
