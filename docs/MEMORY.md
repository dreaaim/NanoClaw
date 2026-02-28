# Agent 记忆模块

## 概述

Agent 记忆模块为 NanoClaw 提供了完整的记忆管理能力，支持短期记忆和长期记忆，基于 mem0 实现语义向量检索功能。

## 架构设计

```
+------------------+
|   AgentMemory    |  <-- 主入口类
+--------+---------+
         |
+--------v---------+
|  ShortTermMemory |  <-- 会话级上下文
+--------+---------+
         |
+--------v---------+
|   LongTermMemory |  <-- 持久化存储
+--------+---------+
         |
+--------v---------+
|    Mem0Client    |  <-- mem0 集成层
+--------+---------+
         |
+--------v---------+
| FallbackMemorySt |  <-- 降级实现
+------------------+
```

## 核心组件

### 1. AgentMemory (主类)

`nanoclaw/agent/memory.py` - 提供统一的记忆管理接口

**主要方法：**
- `add_short_term_memory(memory)` - 添加短期记忆
- `get_short_term_memory(limit)` - 获取短期记忆
- `add_long_term_memory(key, value)` - 添加长期记忆
- `get_long_term_memory(key)` - 获取长期记忆
- `search_memory(query, limit, memory_type)` - 搜索记忆
- `clear_short_term_memory()` - 清理短期记忆
- `clear_long_term_memory(user_id)` - 清理长期记忆
- `get_memory_stats()` - 获取记忆统计

### 2. ShortTermMemory (短期记忆)

`nanoclaw/agent/memory/short_term.py` - 会话级上下文管理

**特点：**
- 自动容量限制
- FIFO 自动清理
- 快速检索

### 3. LongTermMemory (长期记忆)

`nanoclaw/agent/memory/long_term.py` - 持久化存储管理

**特点：**
- 基于 mem0 的语义向量存储
- 支持 Chroma/SQLite 后端
- 跨会话记忆共享

### 4. Mem0Client (mem0 集成)

`nanoclaw/agent/memory/mem0_client.py` - mem0 SDK 封装

**特点：**
- 支持多种嵌入模型
- 语义相似度搜索
- 自动 Fallback 机制

## 配置项

在 `Config` 中添加以下配置：

```python
MEM0_CONFIG = {
    "provider": "chroma",           # 存储后端
    "collection_name": "nanoclaw_memory",  # 集合名称
    "embedding_model": "gpt-4o-mini",     # 嵌入模型
    "short_term_limit": 100,       # 短期记忆上限
    "api_key": ""                  # API 密钥
}
```

环境变量：
- `MEMORY_PROVIDER` - 存储后端 (chroma/sqlite)
- `MEMORY_COLLECTION` - 集合名称
- `MEMORY_EMBEDDING_MODEL` - 嵌入模型
- `MEMORY_SHORT_TERM_LIMIT` - 短期记忆上限
- `OPENAI_API_KEY` - API 密钥

## 与 Agent Framework 集成

Agent 会在创建时自动初始化记忆模块：

```python
from nanoclaw.agent.manager import AgentManager

manager = AgentManager()
agent = manager.create_agent("agent1", "assistant")

# Agent 自动拥有 memory 属性
agent.memory.add_short_term_memory({
    "content": "User asked about Python",
    "session_id": "session123"
})
```

生命周期钩子：
- Agent 启动时自动初始化记忆
- Agent 停止时自动保存长期记忆

## 使用示例

### 基本使用

```python
from nanoclaw.agent.memory import AgentMemory

# 创建记忆实例
memory = AgentMemory(use_fallback=True)

# 添加短期记忆
memory.add_short_term_memory({
    "content": "User prefers dark mode",
    "agent_id": "assistant_01",
    "session_id": "session_001"
})

# 获取短期记忆
recent = memory.get_short_term_memory(limit=10)

# 添加长期记忆
memory.add_long_term_memory("user_preference", "dark mode")

# 搜索记忆
results = memory.search_memory("preference")
```

### 短期记忆容量限制

```python
# 创建带容量限制的记忆
memory = AgentMemory(use_fallback=True, short_term_limit=100)

# 添加超过限制的记忆
for i in range(150):
    memory.add_short_term_memory({"content": f"Memory {i}"})

# 超过限制后自动清理旧记忆
stats = memory.get_memory_stats()
print(stats)  # {"short_term_count": 100, "short_term_limit": 100, "short_term_full": True}
```

### 语义搜索

```python
memory = AgentMemory(use_fallback=True)

# 添加记忆
memory.add_short_term_memory({"content": "Python is a programming language"})
memory.add_short_term_memory({"content": "JavaScript is for web development"})
memory.add_long_term_memory("fact1", "The sky is blue")

# 语义搜索
results = memory.search_memory("programming")
# 返回与 "programming" 语义相关的记忆
```

### 记忆分类检索

```python
# 只搜索短期记忆
short_results = memory.search_memory("query", memory_type="short_term")

# 只搜索长期记忆
long_results = memory.search_memory("query", memory_type="long_term")
```

## Fallback 机制

当 mem0 不可用时，系统会自动降级到内存存储：

```python
# 强制使用 Fallback
memory = AgentMemory(use_fallback=True)
```

## 性能优化建议

1. **短期记忆容量**：根据会话长度设置合适的限制
2. **批量操作**：多次添加时考虑批量处理
3. **定期清理**：长期不使用时清理记忆
4. **索引优化**：mem0 后端可根据数据量调整

## 故障排查

1. **mem0 连接失败**：系统自动降级到 Fallback 模式
2. **API 限流**：配置合理的重试策略
3. **存储空间**：监控向量数据库存储使用情况
