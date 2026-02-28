#!/usr/bin/env python3
"""
AG-UI Dojo 测试示例

本示例展示了如何配置 AG-UI 服务器，以便与 AG-UI Dojo 进行交互，包括：
1. 初始化 AG-UI 服务器配置
2. 集成 NanoClaw 的 ag-ui 功能
3. 配置环境变量和依赖项
4. 注册 AG-UI 端点
5. 启动服务器并连接到 Dojo

使用方法：
1. 确保已安装所需依赖：pip install fastapi uvicorn openai agent-framework agent-framework-ag-ui
2. 设置环境变量：
   - OPENAI_API_KEY: 你的 OpenAI API 密钥
   - OPENAI_MODEL: 要使用的 OpenAI 模型（默认: gpt-4o-mini）
3. 运行服务器：python examples/agui_dojo_test.py
4. 打开 AG-UI Dojo: http://localhost:3000
5. 配置服务器 URL 为: http://localhost:8888
6. 开始测试和探索 AG-UI 功能
"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# 导入 AG-UI 相关模块
from agent_framework import Agent
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
from agent_framework._types import ResponseStream

# 导入 NanoClaw AG-UI 工具
from nanoclaw.agui.tools.backend import get_weather, search_restaurants, calculate_math, get_current_time


def setup_environment():
    """设置环境变量"""
    # 加载环境变量
    api_key = os.environ.get("OPENAI_API_KEY")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    
    if not api_key:
        raise ValueError("OPENAI_API_KEY environment variable is required")
    
    return api_key, model


class OpenAIChatClient:
    """OpenAI 聊天客户端实现"""
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model
        import openai
        openai.api_key = api_key
    
    def get_response(self, messages, stream=False, options=None, **kwargs):
        """获取模型响应"""
        import openai
        
        # 过滤掉 OpenAI SDK 不接受的参数
        openai_kwargs = {k: v for k, v in kwargs.items() if k not in ['options', 'middleware', 'session']}
        
        # 将 Message 对象转换为字典列表
        def convert_messages(messages):
            converted = []
            for msg in messages:
                if hasattr(msg, 'role') and hasattr(msg, 'text'):
                    # 处理 Message 对象
                    converted.append({
                        "role": msg.role,
                        "content": msg.text
                    })
                elif isinstance(msg, dict):
                    # 已经是字典，直接添加
                    converted.append(msg)
            return converted
        
        converted_messages = convert_messages(messages)
        
        if stream:
            # 流式响应
            async def _stream():
                stream = openai.chat.completions.create(
                    model=self.model,
                    messages=converted_messages,
                    stream=True,
                    **openai_kwargs
                )
                for chunk in stream:
                    if chunk.choices[0].delta.content:
                        yield {
                            "text": chunk.choices[0].delta.content
                        }
            # 返回 ResponseStream 对象
            return ResponseStream(_stream())
        else:
            # 非流式响应
            async def _get_response():
                response = openai.chat.completions.create(
                    model=self.model,
                    messages=converted_messages,
                    **openai_kwargs
                )
                return {
                    "text": response.choices[0].message.content
                }
            return _get_response()
    
    async def chat(self, messages, **kwargs):
        """保持向后兼容"""
        return await self.get_response(messages, **kwargs)
    
    async def chat_stream(self, messages, **kwargs):
        """保持向后兼容"""
        async for chunk in self.get_response(messages, stream=True, **kwargs):
            yield chunk


def create_agent(api_key, model):
    """创建 AG-UI Agent 实例"""
    # 初始化 OpenAI 聊天客户端
    chat_client = OpenAIChatClient(api_key=api_key, model=model)
    
    # 创建 Agent 实例，集成 NanoClaw 的 AG-UI 工具
    agent = Agent(
        name="NanoClawDojoTestAgent",
        instructions="""You are a helpful assistant powered by NanoClaw AG-UI.\n
Available tools:\n- get_weather: 获取指定城市的天气信息\n- search_restaurants: 搜索指定城市的餐厅\n- calculate_math: 计算数学表达式\n- get_current_time: 获取当前时间\n
Please use these tools when appropriate to assist the user.""",
        client=chat_client,
        tools=[get_weather, search_restaurants, calculate_math, get_current_time],
    )
    
    return agent


def setup_server(agent):
    """设置 FastAPI 服务器"""
    # 创建 FastAPI 应用
    app = FastAPI(title="NanoClaw AG-UI Dojo Test Server")
    
    # 配置 CORS 以允许 Dojo 访问
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 在生产环境中应该设置为特定的域名
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 注册 AG-UI 端点
    # 注意：路径设置为 "/"，这样 Dojo 可以直接连接
    add_agent_framework_fastapi_endpoint(app, agent, "/")
    
    # 添加健康检查端点
    @app.get("/health")
    async def health_check():
        return {"status": "healthy", "service": "NanoClaw AG-UI Server"}
    
    return app


def main():
    """主函数"""
    print("=== NanoClaw AG-UI Dojo 测试服务器 ===")
    
    try:
        # 1. 设置环境变量
        print("1. 正在设置环境变量...")
        api_key, model = setup_environment()
        print(f"✓ 环境变量设置成功，使用模型: {model}")
        
        # 2. 创建 Agent
        print("\n2. 正在创建 AG-UI Agent...")
        agent = create_agent(api_key, model)
        print(f"✓ Agent 创建成功: {agent.name}")
        
        # 3. 设置服务器
        print("\n3. 正在设置 FastAPI 服务器...")
        app = setup_server(agent)
        print("✓ 服务器设置成功")
        
        # 4. 启动服务器
        print("\n4. 正在启动服务器...")
        print("服务器将运行在: http://localhost:8888")
        print("请打开 AG-UI Dojo: http://localhost:3000")
        print("配置服务器 URL 为: http://localhost:8888")
        print("\n按 Ctrl+C 停止服务器")
        
        uvicorn.run(app, host="127.0.0.1", port=8888)
        
    except Exception as e:
        print(f"❌ 启动失败: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
