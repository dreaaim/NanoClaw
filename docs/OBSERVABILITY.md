# OpenTelemetry 可观测性集成文档

## 概述

OpenTelemetry 可观测性模块是 NanoClaw 项目的核心组件之一，提供分布式追踪、指标收集和日志关联功能。该模块基于 OpenTelemetry 标准，支持多种导出器配置，帮助开发者实现全链路监控。

## 安装配置

### 安装 OpenTelemetry 依赖

```bash
pip install opentelemetry-api
pip install opentelemetry-sdk
pip install opentelemetry-exporter-otlp
pip install opentelemetry-exporter-jaeger
pip install opentelemetry-exporter-console
pip install structlog
```

### 项目依赖配置

在 `setup.py` 文件中添加可观测性相关依赖：

```python
install_requires=[
    "opentelemetry-api>=1.0.0",
    "opentelemetry-sdk>=1.0.0",
    "opentelemetry-exporter-otlp>=1.0.0",
    "opentelemetry-exporter-jaeger>=1.0.0",
    "structlog>=21.0.0",
]
```

## 核心模块

### 1. Tracing 模块

Tracing 模块提供分布式追踪功能，支持创建 span、添加属性和事件。

```python
from nanoclaw.observability import Tracing

tracing = Tracing()

# 创建 span
with tracing.start_span("my_operation") as span:
    # 添加属性
    tracing.add_attribute(span, "user_id", "12345")
    # 添加事件
    tracing.add_event(span, "operation_complete", {"status": "success"})
```

### 2. Metrics 模块

Metrics 模块提供指标收集功能，支持 Counter、Histogram 和 Gauge 三种指标类型。

```python
from nanoclaw.observability import Metrics

metrics = Metrics()

# 创建 Counter
counter = metrics.create_counter(
    name="requests_total",
    description="Total number of requests"
)
counter.add(1, {"endpoint": "/api/users"})

# 创建 Histogram
histogram = metrics.create_histogram(
    name="request_duration",
    description="Request duration in seconds"
)
histogram.record(0.125, {"endpoint": "/api/users"})
```

### 3. Logging 模块

Logging 模块集成结构化日志，支持自动注入 Trace Context。

```python
from nanoclaw.observability import Logging

logging = Logging()

# 基本日志
logging.info("Request processed", user_id="12345")

# 获取当前追踪上下文
trace_id = logging.get_current_trace_id()
span_id = logging.get_current_span_id()
```

### 4. 装饰器模块

提供便捷的装饰器用于快速添加可观测性功能。

```python
from nanoclaw.observability import trace, monitor, log

# 追踪装饰器
@trace(name="my_function", attributes={"service": "api"})
def my_function():
    pass

# 监控装饰器
@monitor(name="my_function", tags={"env": "production"})
def my_function():
    pass

# 日志装饰器
@log(name="my_function", log_args=True, log_result=True)
def my_function(arg1, arg2):
    return arg1 + arg2

# 异步函数支持
@trace(name="async_function")
async def my_async_function():
    await asyncio.sleep(0.1)
    return "done"
```

### 5. 配置模块

支持从环境变量或配置文件加载配置。

```python
from nanoclaw.observability import ObservabilityConfig, load_config, init_from_config

# 从环境变量加载配置
config = load_config()

# 从配置文件加载
config = load_config("config/observability.json")

# 根据配置初始化
init_from_config({
    "console": {},
    "otlp": {"endpoint": "http://localhost:4317"}
})
```

## 导出器配置

### 1. Console 导出器

适用于开发和调试，将数据输出到控制台。

```python
from nanoclaw.observability import Tracing

tracing = Tracing()
tracing.init_console_exporter()
```

### 2. OTLP 导出器

适用于生产环境，将数据发送到 OpenTelemetry Collector。

```python
from nanoclaw.observability import Tracing, Metrics

# Tracing 配置
tracing = Tracing()
tracing.init_otlp_exporter(
    endpoint="http://localhost:4317",
    insecure=True
)

# Metrics 配置
metrics = Metrics()
metrics.init_otlp_exporter(
    endpoint="http://localhost:4317",
    interval=60000
)
```

### 3. Jaeger 导出器

适用于需要可视化追踪的场景。

```python
from nanoclaw.observability import Tracing

tracing = Tracing()
tracing.init_jaeger_exporter(
    agent_host="localhost",
    agent_port=6831
)
```

### 4. 多导出器配置

支持同时配置多个导出器。

```python
from nanoclaw.observability import Tracing

tracing = Tracing()
tracing.configure({
    "console": {},
    "otlp": {"endpoint": "http://localhost:4317"},
    "jaeger": {"agent_host": "localhost", "agent_port": 6831}
})
```

## 环境变量配置

可观测性模块支持以下环境变量：

| 环境变量 | 描述 | 默认值 |
|---------|------|-------|
| OTEL_EXPORTER_OTLP_ENDPOINT | OTLP 端点 | - |
| OTEL_EXPORTER_OTLP_PROTOCOL | OTLP 协议 (grpc/http) | grpc |
| OTEL_SERVICE_NAME | 服务名称 | nanoclaw |
| JAEGER_AGENT_HOST | Jaeger Agent 主机 | localhost |
| JAEGER_AGENT_PORT | Jaeger Agent 端口 | 6831 |
| NANOCLAW_ENABLE_CONSOLE_EXPORTER | 启用控制台导出器 | false |
| NANOCLAW_ENABLE_OTLP | 启用 OTLP 导出器 | false |
| NANOCLAW_ENABLE_JAEGER | 启用 Jaeger 导出器 | false |
| NANOCLAW_LOG_LEVEL | 日志级别 | INFO |

## 配置文件格式

### JSON 格式

```json
{
  "service_name": "my-nanoclaw-service",
  "console_exporter": true,
  "otlp": {
    "endpoint": "http://localhost:4317",
    "protocol": "grpc"
  },
  "jaeger": {
    "agent_host": "localhost",
    "agent_port": 6831
  },
  "log_level": "DEBUG"
}
```

### YAML 格式

```yaml
service_name: my-nanoclaw-service
console_exporter: true

otlp:
  endpoint: http://localhost:4317
  protocol: grpc

jaeger:
  agent_host: localhost
  agent_port: 6831

log_level: DEBUG
```

## 完整示例

### 基本追踪示例

```python
import time
from nanoclaw.observability import Tracing

tracing = Tracing()
tracing.init_console_exporter()

with tracing.start_span("process_request") as span:
    tracing.add_attribute(span, "request_id", "req_12345")
    tracing.add_attribute(span, "user_id", "user_67890")
    
    # 模拟业务处理
    time.sleep(0.1)
    
    tracing.add_event(span, "processing_complete", {"records": 100})
```

### 装饰器使用示例

```python
import asyncio
from nanoclaw.observability import trace, monitor, log

@trace(name="user_processing", attributes={"service": "user-service"})
@monitor(name="user_processing", tags={"version": "v1"})
@log(name="user_processing", log_args=True, log_result=True)
def process_user(user_id):
    # 业务逻辑
    return {"user_id": user_id, "status": "active"}

# 异步函数
@trace(name="async_data_fetch")
async def fetch_data(url):
    await asyncio.sleep(0.1)
    return {"data": "example"}

# 使用
result = process_user("user_123")
data = asyncio.run(fetch_data("https://api.example.com"))
```

### 完整集成示例

```python
from nanoclaw.observability import (
    Tracing, Metrics, Logging,
    trace, monitor, log,
    ObservabilityConfig, init_from_config
)

# 初始化所有组件
init_from_config({
    "console": {},
    "otlp": {"endpoint": "http://localhost:4317"}
})

# 使用追踪
@trace(name="api_handler", attributes={"handler": "users"})
def handle_request(request_id):
    logging = Logging()
    logging.info("Handling request", request_id=request_id)
    
    # 业务处理
    result = process_data(request_id)
    
    logging.info("Request completed", result=result)
    return result

# 使用监控
@monitor(name="data_processing", tags={"module": "processor"})
def process_data(data):
    metrics = Metrics()
    counter = metrics.create_counter("process_total", "Total processed items")
    counter.add(1, {"type": "data"})
    
    # 处理逻辑
    return {"processed": True}

# 启动服务
if __name__ == "__main__":
    handle_request("req_001")
```

## 最佳实践

### 1. 命名规范

- **Span 名称**: 使用动词+名词格式，如 `process_request`、`fetch_data`
- **指标名称**: 使用下划线分隔，如 `request_duration_seconds`
- **属性键**: 使用点分隔，如 `user.id`、`request.method`

### 2. 上下文传播

确保在异步调用中正确传播追踪上下文：

```python
@trace(name="parent_operation")
async def parent_operation():
    # 使用相同的 trace context
    await child_operation()

@trace(name="child_operation")  
async def child_operation():
    # 自动继承父级 span
    pass
```

### 3. 属性添加

在 span 中添加有意义的属性：

```python
@trace(name="api_call")
def make_api_call(url, method):
    with tracing.start_span("api_call") as span:
        tracing.add_attribute(span, "http.url", url)
        tracing.add_attribute(span, "http.method", method)
        tracing.add_attribute(span, "api.version", "v1")
        # 业务逻辑
```

### 4. 错误处理

正确记录错误信息：

```python
@trace(name="risky_operation")
def risky_operation():
    try:
        # 可能失败的操作
        result = might_fail()
        return result
    except Exception as e:
        # 错误会被自动记录
        raise
```

## 故障排除

### 常见问题

1. **导出器连接失败**
   - 检查网络连接
   - 验证端点地址
   - 确认防火墙设置

2. **追踪数据丢失**
   - 增加缓冲区大小
   - 检查 Collector 运行状态
   - 验证协议配置

3. **性能影响**
   - 调整采样率
   - 减少属性数量
   - 使用异步导出

### 调试建议

1. 启用控制台导出器进行调试
2. 检查日志输出中的追踪上下文
3. 使用 Jaeger UI 可视化追踪链路
4. 监控指标确保数据正常收集

## 相关文档

- [OpenTelemetry 官方文档](https://opentelemetry.io/docs/)
- [NanoClaw 设计文档](DESIGN.md)
- [NanoClaw 项目结构](PROJECT_STRUCTURE.md)
