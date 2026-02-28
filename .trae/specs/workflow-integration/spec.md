# NanoClaw 工作流模块集成规格文档

## Why

当前 NanoClaw 项目需要实现工作流支持模块，以支持基于 Microsoft Agent Framework 的工作流定义、执行和管理。根据 Microsoft Agent Framework 工作流的官方构建类型文档，需要安全、灵活控制流、支持多代理编排的工作流系统。

## What Changes

- 实现基于 Microsoft Agent Framework 的工作流引擎
- 设计工作流定义格式（DAG 结构）
- 实现工作流执行器（Executor）管理系统
- 实现工作流边缘（Edge）路由机制
- 实现工作流状态检查点（Checkpoint）功能
- 实现工作流事件系统
- 开发工作流模板管理功能

## Impact

- Affected specs: Microsoft Agent Framework 集成规格
- Affected code: 需要创建新的工作流相关模块

## ADDED Requirements

### Requirement: 工作流定义格式

系统 SHALL 支持基于 DAG（有向无环图）的工作流定义格式，支持以下节点类型：
- Agent 节点：执行 AI Agent 任务
- 自定义逻辑节点：执行自定义 Python 函数
- 条件节点：基于消息内容进行路由判断
- 并行节点：支持多个任务并行执行

#### Scenario: 创建工作流定义
- **WHEN** 用户定义工作流 YAML/JSON 格式
- **THEN** 系统能够解析并验证工作流定义的合法性
- **AND** 系统能够构建对应的执行图

### Requirement: 工作流执行引擎

系统 SHALL 提供基于 Microsoft Agent Framework 的工作流执行引擎，支持：
- 顺序执行：按拓扑顺序执行节点
- 并行执行：支持多个节点并发执行
- 条件路由：根据节点输出动态选择执行路径
- 错误处理：支持节点级别的错误捕获和重试

#### Scenario: 执行工作流
- **WHEN** 用户提交工作流执行请求
- **THEN** 系统按照工作流定义执行各个节点
- **AND** 节点之间能够正确传递消息和状态

### Requirement: 工作流检查点

系统 SHALL 支持工作流执行过程中的状态保存和恢复：
- 自动保存检查点
- 支持从检查点恢复执行
- 支持长时间运行任务的暂停和继续

#### Scenario: 恢复工作流执行
- **WHEN** 工作流执行中断后请求恢复
- **THEN** 系统能够从最近的检查点恢复执行
- **AND** 不丢失已执行节点的结果

### Requirement: 工作流模板管理

系统 SHALL 提供工作流模板功能：
- 预定义常用工作流模板
- 支持自定义模板创建
- 支持模板参数化

#### Scenario: 使用工作流模板
- **WHEN** 用户选择模板创建工作流
- **THEN** 系统生成带有默认值的工作流定义
- **AND** 用户可以自定义模板参数

### Requirement: 多代理编排

系统 SHALL 支持基于 Microsoft Agent Framework 的多代理编排模式：
- 顺序编排：按顺序调用多个 Agent
- 并发编排：同时调用多个 Agent
- 交接模式：一个 Agent 完成后交接给另一个
- 磁性模式：多个 Agent 协作解决任务

#### Scenario: 多代理协作
- **WHEN** 工作流包含多个 Agent 节点
- **THEN** 系统能够协调多个 Agent 的执行
- **AND** Agent 之间能够正确传递消息

## MODIFIED Requirements

### Requirement: Microsoft Agent Framework 集成

扩展现有的 Microsoft Agent Framework 集成规格，增加工作流相关功能：
- 新增 FR-8：工作流引擎支持
- 新增 FR-9：工作流模板管理
- 新增 FR-10：多代理编排支持

## Technical Implementation

### 核心组件设计

1. **WorkflowDefinition**: 工作流定义模型
   - nodes: 节点列表
   - edges: 边列表
   - entry_point: 入口节点

2. **WorkflowExecutor**: 工作流执行器
   - execute(): 执行工作流
   - pause(): 暂停执行
   - resume(): 恢复执行
   - stop(): 停止执行

3. **CheckpointManager**: 检查点管理器
   - save(): 保存检查点
   - restore(): 恢复检查点
   - list(): 列出检查点

4. **WorkflowTemplate**: 工作流模板
   - 预定义模板存储
   - 参数化支持
   - 版本管理

### 依赖

- Microsoft Agent Framework SDK
- PyYAML（用于工作流定义解析）
- 异步执行支持（asyncio）

## Acceptance Criteria

### AC-8: 工作流定义解析
- **Given**: 有效的 YAML/JSON 工作流定义
- **When**: 提交工作流定义给系统
- **Then**: 系统能够正确解析并验证工作流定义

### AC-9: 工作流执行
- **Given**: 已验证的工作流定义
- **WHEN**: 执行工作流
- **Then**: 所有节点按正确的顺序执行
- **AND** 节点之间正确传递消息

### AC-10: 检查点功能
- **Given**: 正在执行的工作流
- **When**: 保存检查点并尝试恢复
- **Then**: 能够从检查点恢复执行

### AC-11: 模板功能
- **Given**: 预定义的工作流模板
- **When**: 使用模板创建工作流
- **Then**: 生成正确的工作流定义

### AC-12: 多代理编排
- **Given**: 包含多个 Agent 的工作流
- **When**: 执行工作流
- **Then**: 多个 Agent 能够正确协作执行
