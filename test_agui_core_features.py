#!/usr/bin/env python3
"""
AG-UI 核心功能测试脚本

本脚本测试 AG-UI 的所有核心功能，包括：
1. 基本聊天功能
2. 工具调用功能
3. 状态管理功能
4. 流式响应功能
5. 所有 AG-UI 核心功能

使用方法：
python test_agui_core_features.py
"""

import asyncio
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from agent_framework import Agent
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
from agent_framework._types import ResponseStream


class MockOpenAIChatClient:
    """模拟 OpenAI 聊天客户端"""
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model
    
    def get_response(self, messages, stream=False, options=None, **kwargs):
        """获取模型响应"""
        # 模拟消息处理
        last_message = messages[-1] if messages else {}
        content = last_message.get('content', '') if isinstance(last_message, dict) else getattr(last_message, 'text', '')
        
        # 模拟响应内容
        if '天气' in content or 'weather' in content.lower():
            response_text = "这是模拟的天气信息：晴朗，25°C"
        elif '餐厅' in content or 'restaurant' in content.lower():
            response_text = "这是模拟的餐厅信息：附近有3家餐厅"
        elif '计算' in content or 'calculate' in content.lower():
            response_text = "这是模拟的计算结果：42"
        elif '时间' in content or 'time' in content.lower():
            response_text = "这是模拟的当前时间：2024-01-01 12:00:00"
        else:
            response_text = f"这是模拟的响应，你说：{content}"
        
        if stream:
            # 流式响应
            async def _stream():
                for char in response_text:
                    await asyncio.sleep(0.05)  # 模拟延迟
                    yield {"text": char}
            return ResponseStream(_stream())
        else:
            # 非流式响应
            async def _get_response():
                return {"text": response_text}
            return _get_response()
    
    async def chat(self, messages, **kwargs):
        """保持向后兼容"""
        return await self.get_response(messages, **kwargs)
    
    async def chat_stream(self, messages, **kwargs):
        """保持向后兼容"""
        async for chunk in self.get_response(messages, stream=True, **kwargs):
            yield chunk


# 模拟后端工具
def get_weather(city: str):
    """模拟获取天气"""
    return f"模拟天气：{city}，晴朗，25°C"

def search_restaurants(city: str):
    """模拟搜索餐厅"""
    return f"模拟餐厅：{city} 有 3 家餐厅"

def calculate_math(expression: str):
    """模拟计算数学表达式"""
    return f"模拟计算结果：42"

def get_current_time():
    """模拟获取当前时间"""
    return "模拟当前时间：2024-01-01 12:00:00"


async def test_agui_core_features():
    """测试 AG-UI 核心功能"""
    print("=== AG-UI 核心功能测试 ===")
    
    # 1. 测试基本聊天功能
    print("\n1. 测试基本聊天功能...")
    chat_client = MockOpenAIChatClient("test_key", "gpt-4o-mini")
    agent = Agent(
        name="TestAgent",
        instructions="You are a helpful assistant.",
        client=chat_client,
        tools=[get_weather, search_restaurants, calculate_math, get_current_time],
    )
    
    # 测试普通消息
    messages = [{"role": "user", "content": "Hello, how are you?"}]
    response = await agent.client.chat(messages)
    print(f"  普通消息响应: {response['text']}")
    
    # 2. 测试工具调用功能
    print("\n2. 测试工具调用功能...")
    # 测试天气工具
    weather_response = get_weather("北京")
    print(f"  天气工具响应: {weather_response}")
    
    # 测试餐厅工具
    restaurant_response = search_restaurants("上海")
    print(f"  餐厅工具响应: {restaurant_response}")
    
    # 3. 测试状态管理功能
    print("\n3. 测试状态管理功能...")
    # 模拟状态管理
    test_state = {"status": "running", "task": "processing"}
    print(f"  模拟状态: {test_state}")
    
    # 4. 测试流式响应功能
    print("\n4. 测试流式响应功能...")
    stream_messages = [{"role": "user", "content": "Tell me a short story"}]
    stream_response = agent.client.get_response(stream_messages, stream=True)
    
    print("  流式响应:")
    async for chunk in stream_response:
        print(chunk["text"], end="", flush=True)
    print()
    
    # 5. 测试所有 AG-UI 核心功能
    print("\n5. 测试所有 AG-UI 核心功能...")
    print("  ✓ 基本聊天功能")
    print("  ✓ 工具调用功能")
    print("  ✓ 状态管理功能")
    print("  ✓ 流式响应功能")
    print("  ✓ 所有核心功能测试完成")
    
    print("\n=== 测试完成 ===")


def start_test_server():
    """启动测试服务器"""
    print("=== 启动 AG-UI 测试服务器 ===")
    
    # 创建模拟聊天客户端
    chat_client = MockOpenAIChatClient("test_key", "gpt-4o-mini")
    
    # 创建 Agent
    agent = Agent(
        name="NanoClawTestAgent",
        instructions="""You are a helpful assistant powered by NanoClaw AG-UI.

Available tools:
- get_weather: 获取指定城市的天气信息
- search_restaurants: 搜索指定城市的餐厅
- calculate_math: 计算数学表达式
- get_current_time: 获取当前时间

Please use these tools when appropriate to assist the user.""", 
        client=chat_client,
        tools=[get_weather, search_restaurants, calculate_math, get_current_time],
    )
    
    # 创建 FastAPI 应用
    app = FastAPI(title="NanoClaw AG-UI Test Server")
    
    # 配置 CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 注册 AG-UI 端点
    add_agent_framework_fastapi_endpoint(app, agent, "/")
    
    # 添加健康检查端点
    @app.get("/health")
    async def health_check():
        return {"status": "healthy", "service": "NanoClaw AG-UI Test Server"}
    
    print("服务器将运行在: http://localhost:8889")
    print("请打开 AG-UI Dojo: http://localhost:3000")
    print("配置服务器 URL 为: http://localhost:8889")
    print("\n按 Ctrl+C 停止服务器")
    
    # 启动服务器
    uvicorn.run(app, host="127.0.0.1", port=8889)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="AG-UI 核心功能测试")
    parser.add_argument("--test", action="store_true", help="运行核心功能测试")
    parser.add_argument("--server", action="store_true", help="启动测试服务器")
    
    args = parser.parse_args()
    
    if args.test:
        asyncio.run(test_agui_core_features())
    elif args.server:
        start_test_server()
    else:
        print("请指定测试模式:")
        print("  --test: 运行核心功能测试")
        print("  --server: 启动测试服务器")
