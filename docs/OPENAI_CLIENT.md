# OpenAI Client 模块使用文档

## 概述

OpenAI Client 是 NanoClaw 项目中的核心模块，负责与 OpenAI API 进行交互，为 Agent 提供智能决策能力。本模块支持流式响应、错误处理、模型参数配置、会话管理和响应缓存等功能。

## 安装

确保已安装 OpenAI Python SDK：

```bash
pip install openai
```

## 基本使用

### 1. 初始化客户端

```python
from nanoclaw.model.openai import OpenAIClient

# 初始化客户端
client = OpenAIClient(api_key="your-openai-api-key")
```

### 2. 生成文本

```python
# 基本生成
response = client.generate(
    model="gpt-3.5-turbo",
    prompt="Write a hello world program in Python"
)
print(response["text"])

# 带参数的生成
response = client.generate(
    model="gpt-3.5-turbo",
    prompt="Write a hello world program in Python",
    temperature=0.7,
    max_tokens=100
)
print(response["text"])
```

### 3. 流式响应

```python
# 流式生成
for chunk in client.generate_stream(
    model="gpt-3.5-turbo",
    prompt="Write a hello world program in Python"
):
    print(chunk["text"], end="", flush=True)
print()
```

### 4. 会话管理

```python
from nanoclaw.model.openai import OpenAISession

# 创建会话
session = OpenAISession(client, "gpt-3.5-turbo")

# 发送第一条消息
response1 = session.generate("What's the capital of France?")
print("Response 1:", response1["text"])

# 发送第二条消息（包含上下文）
response2 = session.generate("What's the population?")
print("Response 2:", response2["text"])

# 获取会话消息
messages = session.get_messages()
print("Session messages:", messages)

# 清空会话
session.clear()
```

### 5. 缓存功能

缓存功能默认启用，可以提高重复请求的处理效率：

```python
# 第一次请求（会调用 API）
response1 = client.generate(
    model="gpt-3.5-turbo",
    prompt="What's 2+2?"
)
print("Response 1:", response1["text"])

# 第二次相同请求（会使用缓存）
response2 = client.generate(
    model="gpt-3.5-turbo",
    prompt="What's 2+2?"
)
print("Response 2:", response2["text"])

# 禁用缓存
client_no_cache = OpenAIClient(api_key="your-openai-api-key", use_cache=False)
```

## 高级功能

### 1. 错误处理

OpenAIClient 内置了错误处理和重试机制，会自动处理网络故障和 API 限流：

```python
try:
    response = client.generate(
        model="gpt-3.5-turbo",
        prompt="Write a long story"
    )
    print(response["text"])
except Exception as e:
    print(f"Error: {e}")
```

### 2. 模型信息

```python
# 获取模型信息
model_info = client.get_model_info("gpt-3.5-turbo")
print("Model info:", model_info)
```

### 3. 自定义缓存配置

```python
from nanoclaw.model.openai import OpenAICache

# 创建自定义缓存
custom_cache = OpenAICache(
    max_size=500,  # 最大缓存大小
    expiration_seconds=1800  # 缓存过期时间（秒）
)

# 使用自定义缓存
client = OpenAIClient(api_key="your-openai-api-key")
client.cache = custom_cache
```

## 示例代码

### 完整示例

```python
from nanoclaw.model.openai import OpenAIClient, OpenAISession

# 初始化客户端
client = OpenAIClient(api_key="your-openai-api-key")

# 示例 1: 基本生成
print("=== 示例 1: 基本生成 ===")
response = client.generate(
    model="gpt-3.5-turbo",
    prompt="Write a short poem about AI"
)
print(response["text"])

# 示例 2: 流式生成
print("\n=== 示例 2: 流式生成 ===")
for chunk in client.generate_stream(
    model="gpt-3.5-turbo",
    prompt="Write a short story about a robot"
):
    print(chunk["text"], end="", flush=True)
print()

# 示例 3: 会话管理
print("\n=== 示例 3: 会话管理 ===")
session = OpenAISession(client, "gpt-3.5-turbo")

# 第一条消息
response1 = session.generate("What's the capital of Japan?")
print("Q: What's the capital of Japan?")
print(f"A: {response1['text']}")

# 第二条消息（包含上下文）
response2 = session.generate("What's the population?")
print("Q: What's the population?")
print(f"A: {response2['text']}")

# 示例 4: 带参数的生成
print("\n=== 示例 4: 带参数的生成 ===")
response = client.generate(
    model="gpt-3.5-turbo",
    prompt="Write a technical explanation of machine learning",
    temperature=0.3,  # 低温度，更确定性
    max_tokens=200  # 限制响应长度
)
print(response["text"])
```

## 注意事项

1. **API 密钥安全**: 不要在代码中硬编码 API 密钥，建议使用环境变量或配置文件管理。
2. **速率限制**: OpenAI API 有速率限制，请合理使用重试机制。
3. **缓存使用**: 缓存适用于重复的相同请求，对于需要实时性的请求，建议禁用缓存。
4. **会话管理**: 长会话可能会累积大量上下文，导致 token 使用量增加，请注意控制会话长度。

## 故障排除

### 常见错误

1. **API 密钥无效**: 确保提供了有效的 OpenAI API 密钥。
2. **网络连接问题**: 检查网络连接，确保能够访问 OpenAI API。
3. **速率限制**: 如果遇到速率限制错误，客户端会自动重试，或可以降低请求频率。
4. **模型不存在**: 确保使用的模型名称正确且可用。

### 调试建议

1. 启用详细日志记录
2. 检查 API 响应状态码
3. 验证请求参数是否正确
4. 确认网络连接正常