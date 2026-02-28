"""AG-UI 服务器实现"""

import os
from agent_framework import Agent
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
from agent_framework._types import ResponseStream
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# 加载环境变量
api_key = os.environ.get("OPENAI_API_KEY")
model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable is required")

# 导入 NanoClaw 的 OpenAI Client
from nanoclaw.model.openai import OpenAIClient

# 创建 Agent 实例
class OpenAIChatClient:
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model
        self.openai_client = OpenAIClient(api_key=api_key)
    
    def get_response(self, messages, stream=False, options=None, **kwargs):
        # 实现 agent-framework 期望的 get_response 方法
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
                for chunk in self.openai_client.generate_stream(
                    model=self.model,
                    messages=converted_messages,
                    **openai_kwargs
                ):
                    yield {
                        "text": chunk["text"]
                    }
            # 返回 ResponseStream 对象
            return ResponseStream(_stream())
        else:
            # 非流式响应
            async def _get_response():
                response = self.openai_client.generate(
                    model=self.model,
                    messages=converted_messages,
                    **openai_kwargs
                )
                return {
                    "text": response["text"]
                }
            return _get_response()
    
    async def chat(self, messages, **kwargs):
        # 保持向后兼容
        return await self.get_response(messages, **kwargs)
    
    async def get_streaming_response(self, messages, **kwargs):
        # 保持向后兼容
        async for chunk in self.get_response(messages, stream=True, **kwargs):
            yield chunk

# 初始化 OpenAI 聊天客户端
chat_client = OpenAIChatClient(api_key=api_key, model=model)

# 导入后端工具
from nanoclaw.agui.tools.backend import get_weather, search_restaurants, calculate_math, get_current_time

# 创建 Agent 实例
agent = Agent(
    name="NanoClawAssistant",
    instructions="You are a helpful assistant powered by NanoClaw.",
    client=chat_client,
    tools=[get_weather, search_restaurants, calculate_math, get_current_time],
)

# 创建 FastAPI 应用
app = FastAPI(title="NanoClaw AG-UI Server")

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
    return {"status": "healthy", "service": "NanoClaw AG-UI Server"}

if __name__ == "__main__":
    import uvicorn
    import argparse
    
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="NanoClaw AG-UI Server")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Server host")
    parser.add_argument("--port", type=int, default=8888, help="Server port")
    args = parser.parse_args()
    
    uvicorn.run(app, host=args.host, port=args.port)
