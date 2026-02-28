# Agent 记忆模块集成 - mem0 实现规范

## Why
NanoClaw 需要实现 Agent 记忆功能以支持多轮对话和上下文保持。TODO.md 明确要求集成 mem0 库来实现短期记忆、长期记忆和记忆检索功能。现有的简单内存实现无法满足生产级别的记忆管理需求。

## What Changes
- 新增 mem0 集成层，实现完整的记忆管理系统
- 支持短期记忆（会话级上下文）
- 支持长期记忆（持久化存储）
- 实现基于语义向量的记忆检索
- 提供记忆管理 API（添加、查询、清理）
- 与 Microsoft Agent Framework 集成

## Impact
- Affected specs: 依赖 microsoft-agent-framework（Agent 生命周期管理）
- Affected code: 新增 `nanoclaw/agent/memory.py` 重构，mem0 集成层

## ADDED Requirements

### Requirement: mem0 集成
系统 SHALL 提供基于 mem0 的记忆管理能力，支持多种存储后端。

#### Scenario: 初始化记忆系统
- **GIVEN** 配置文件包含 mem0 配置
- **WHEN** 启动 Agent 记忆模块
- **THEN** 成功初始化 mem0 客户端，支持配置的存储后端

#### Scenario: 添加短期记忆
- **WHEN** Agent 执行过程中添加上下文信息
- **THEN** 记忆被添加到会话级存储，可在当前会话中检索

#### Scenario: 添加长期记忆
- **WHEN** Agent 执行完成后将重要信息标记为长期记忆
- **THEN** 记忆被持久化到向量数据库，支持跨会话检索

#### Scenario: 记忆检索
- **WHEN** Agent 查询相关记忆时
- **THEN** 基于语义相似度返回相关记忆，支持过滤（短期/长期/全部）

### Requirement: 短期记忆管理
系统 SHALL 提供会话级的短期记忆功能，自动管理记忆容量。

#### Scenario: 短期记忆自动清理
- **GIVEN** 短期记忆达到配置的上限
- **WHEN** 添加新记忆
- **THEN** 自动清理最旧的记忆，保持在容量限制内

### Requirement: 长期记忆持久化
系统 SHALL 提供持久化存储能力，记忆可在多个会话间共享。

#### Scenario: 长期记忆跨会话可用
- **GIVEN** 记忆已存储为长期记忆
- **WHEN** 新会话中检索该记忆
- **THEN** 能够返回之前存储的记忆内容

### Requirement: 记忆检索机制
系统 SHALL 提供基于语义向量的记忆检索功能。

#### Scenario: 语义搜索
- **WHEN** 使用自然语言查询记忆
- **THEN** 返回语义相关的记忆结果，按相关性排序

### Requirement: 记忆管理 API
系统 SHALL 提供完整的记忆管理接口。

#### Scenario: 记忆清理
- **WHEN** 调用清理接口时
- **THEN** 按照指定类型清理对应记忆（短期/长期/全部）

## MODIFIED Requirements

### Requirement: 现有 AgentMemory 类
重构现有的 AgentMemory 类，集成 mem0 作为后端实现，保持原有接口兼容。

#### Scenario: 向后兼容
- **GIVEN** 现有代码使用 AgentMemory 类的旧接口
- **WHEN** 重构后
- **THEN** 现有调用方式保持不变，自动使用 mem0 后端

## REMOVED Requirements

### Requirement: 简单内存实现
**Reason**: 现有实现在 `nanoclaw/agent/memory.py` 是占位实现，无法满足生产需求。
**Migration**: 重构为 mem0 集成实现，保持 API 兼容。

---

## 技术实现要点

### 依赖
- mem0ai 库
- 向量数据库支持（可配置：SQLite/Chroma/Pgvector）

### 架构设计
```
AgentMemory (对外接口)
    |
    +-- Mem0Client (mem0 集成层)
    |       |
    |       +-- StorageAdapter (存储适配器)
    |
    +-- ShortTermMemory (会话管理)
    +-- LongTermMemory (持久化存储)
```

### 配置项
```python
MEM0_CONFIG = {
    "provider": "chroma",  # 存储后端
    "collection_name": "nanoclaw_memory",
    "embedding_model": "gpt-4o-mini",  # 或本地模型
    "short_term_limit": 100,  # 短期记忆上限
}
```
