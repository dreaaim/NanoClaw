"""带状态管理的 AG-UI 客户端"""
import asyncio
import os
import json
import httpx
from typing import AsyncIterator
from .state.models import AgentState, Recipe


class AGUIClientWithState:
    """带状态管理的 AG-UI 客户端"""
    def __init__(self, server_url: str):
        self.server_url = server_url
        self.thread_id = None
        self.current_state = {}
    
    async def send_message(self, message: str) -> AsyncIterator[dict]:
        """发送消息并处理状态更新事件"""
        request_data = {
            "messages": [
                {"role": "system", "content": "你是一个食谱助手，帮助用户创建和修改食谱。"},
                {"role": "user", "content": message},
            ],
        }
        
        if self.thread_id:
            request_data["thread_id"] = self.thread_id
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST",
                self.server_url,
                json=request_data,
                headers={"Accept": "text/event-stream"},
            ) as response:
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        try:
                            event = json.loads(data)
                            # 处理状态更新事件
                            await self._handle_event(event)
                            yield event
                            if event.get("type") == "RUN_STARTED" and not self.thread_id:
                                self.thread_id = event.get("threadId")
                        except json.JSONDecodeError:
                            continue
    
    async def _handle_event(self, event: dict):
        """处理事件"""
        event_type = event.get("type")
        
        # 处理状态快照事件
        if event_type == "STATE_SNAPSHOT":
            snapshot = event.get("snapshot", {})
            self.current_state = snapshot
            print(f"\n[状态快照] 接收到完整状态: {json.dumps(snapshot, ensure_ascii=False, indent=2)}")
        
        # 处理状态增量更新事件
        elif event_type == "STATE_DELTA":
            delta = event.get("delta", [])
            print(f"\n[状态增量] 接收到状态更新: {json.dumps(delta, ensure_ascii=False, indent=2)}")
            # 应用增量更新
            self._apply_state_delta(delta)
        
        # 处理工具调用事件
        elif event_type == "TOOL_CALL_START":
            tool_name = event.get("toolCallName")
            print(f"\n[工具调用] 开始调用工具: {tool_name}")
        
        elif event_type == "TOOL_CALL_RESULT":
            result = event.get("content")
            print(f"[工具结果] 工具执行结果: {result}")
    
    def _apply_state_delta(self, delta: list):
        """应用状态增量更新"""
        for op in delta:
            op_type = op.get("op")
            path = op.get("path", "").lstrip("/")
            value = op.get("value")
            
            if op_type == "replace" and path:
                # 简单处理路径，只支持一级路径
                self.current_state[path] = value
    
    async def get_current_state(self) -> dict:
        """获取当前状态"""
        return self.current_state
    
    async def update_state_manually(self, agent_id: str, state: dict) -> dict:
        """手动更新状态"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.server_url}/api/state/update",
                json={
                    "agent_id": agent_id,
                    "state": state,
                    "run_id": "manual-update"
                }
            )
            return response.json()
    
    async def get_state_from_server(self, agent_id: str) -> dict:
        """从服务器获取状态"""
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{self.server_url}/api/state/{agent_id}")
            return response.json()
    
    async def clear_state(self, agent_id: str) -> dict:
        """清除状态"""
        async with httpx.AsyncClient() as client:
            response = await client.post(f"{self.server_url}/api/state/clear/{agent_id}")
            return response.json()
    
    async def get_example_recipe(self) -> dict:
        """获取示例食谱"""
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{self.server_url}/api/recipe/example")
            return response.json()


async def main():
    """主函数"""
    server_url = os.environ.get("AGUI_SERVER_URL", "http://127.0.0.1:8888/")
    print(f"连接到 AG-UI 服务器: {server_url}\n")
    
    client = AGUIClientWithState(server_url)
    
    # 获取示例食谱
    example_recipe = await client.get_example_recipe()
    print(f"示例食谱: {json.dumps(example_recipe, ensure_ascii=False, indent=2)}")
    
    # 发送消息测试状态管理
    while True:
        message = input("\n用户输入 (:q 退出): ")
        if message.lower() in (":q", "quit"):
            break
        
        print("\n助手: ", end="", flush=True)
        async for event in client.send_message(message):
            if event.get("type") == "TEXT_MESSAGE_CONTENT":
                text = event.get("text", "")
                print(text, end="", flush=True)
        print()
        
        # 显示当前状态
        current_state = await client.get_current_state()
        if current_state:
            print(f"\n当前状态: {json.dumps(current_state, ensure_ascii=False, indent=2)}")


if __name__ == "__main__":
    asyncio.run(main())