# OpenTelemetry 可观测性集成规范

## 为什么
当前可观测性模块已具备基础框架，但缺少关键的 exporter 配置和完整的全链路追踪集成，无法将遥测数据导出到监控后端。需要完善 OpenTelemetry 集成以支持分布式追踪、指标收集和日志关联。

## 变更内容
- 完善 tracing 模块：添加 OTLP Exporter、Console Exporter、Jaeger Exporter 支持
- 完善 metrics 模块：添加指标导出器配置
- 完善 logging 模块：与 OpenTelemetry Trace Context 集成
- 增强 decorators.py：完善装饰器实现，支持上下文传播
- 新增可观测性配置管理：支持环境变量和配置文件
- 新增示例：展示如何在实际代码中使用可观测性功能

## 影响
- 受影响的模块：nanoclaw/observability/
- 受影响的功能：分布式追踪、指标收集、日志关联、全链路监控

## 新增需求

### 需求：OTLP 导出器支持
系统 SHALL 支持通过 OTLP 协议导出追踪和指标数据到 OpenTelemetry Collector。

#### 场景：使用 OTLP 导出追踪数据
- **GIVEN** 用户配置了 OTLP 端点
- **WHEN** 追踪数据生成时
- **THEN** 数据通过 OTLP 协议发送到配置的端点

### 需求：Jaeger 集成
系统 SHALL 支持将追踪数据导出到 Jaeger 进行可视化分析。

#### 场景：导出到 Jaeger
- **GIVEN** 用户启用了 Jaeger 导出
- **WHEN** 追踪 span 结束时
- **THEN** 追踪数据发送到 Jaeger Agent/Collector

### 需求：控制台导出器
系统 SHALL 提供控制台导出器用于开发和调试。

#### 场景：开发环境调试
- **GIVEN** 用户启用控制台导出器
- **WHEN** 追踪或指标生成时
- **THEN** 数据打印到标准输出

### 需求：日志与 Trace Context 集成
系统 SHALL 将 Trace ID 和 Span ID 自动注入到日志输出中。

#### 场景：关联日志与追踪
- **GIVEN** 追踪上下文已激活
- **WHEN** 记录日志时
- **THEN** 日志包含 trace_id 和 span_id 字段

### 需求：可观测性配置管理
系统 SHALL 通过环境变量和配置文件支持可观测性组件的灵活配置。

#### 场景：配置导出器
- **GIVEN** 用户设置环境变量或配置文件
- **WHEN** 可观测性模块初始化时
- **THEN** 根据配置选择性地启用导出器

### 需求：增强的装饰器支持
系统 SHALL 提供更完善的装饰器，支持自定义属性和错误处理。

#### 场景：带属性的追踪装饰器
- **GIVEN** 用户使用 @trace 装饰器并指定属性
- **WHEN** 函数执行时
- **THEN** span 包含指定的属性信息

## 修改需求

### 需求：tracing 模块增强
修改现有 tracing 模块，添加导出器初始化和配置能力。

- 添加 `init_otlp_exporter()` 方法配置 OTLP 导出
- 添加 `init_console_exporter()` 方法配置控制台导出
- 添加 `init_jaeger_exporter()` 方法配置 Jaeger 导出
- 添加 `configure()` 方法支持通过字典配置多个导出器

### 需求：metrics 模块增强
修改现有 metrics 模块，添加导出器支持。

- 添加导出器初始化方法
- 支持配置导出间隔和端点

### 需求：logging 模块增强
修改现有 logging 模块，实现与 OpenTelemetry 的集成。

- 添加 trace context 处理器
- 在日志中自动注入 trace_id 和 span_id

### 需求：decorators 模块增强
修改现有 decorators 模块，完善装饰器实现。

- 增强 trace 装饰器：支持添加自定义 span 属性
- 增强 monitor 装饰器：支持自定义指标标签
- 增强 log 装饰器：支持自动记录函数参数和返回值

## 移除需求
无

## 技术实现约束
- 使用 OpenTelemetry Python SDK 1.x 版本
- 支持 Python 3.10+
- 保持与现有代码的兼容性
- 导出器为可选项，不强制要求
