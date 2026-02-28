#!/usr/bin/env python3
"""
ag-ui 集成使用样例

本样例展示了如何使用 ag-ui 集成与 NanoClaw 进行交互，包括：
1. 初始化 ag-ui 集成
2. 与 NanoClaw 核心集成
3. 与 AgentManager 集成
4. 创建带有 ag-ui 支持的 Agent
5. 发送消息
6. 调用工具
7. 更新和获取状态
8. 处理事件流
"""

import asyncio
from nanoclaw.agui import AguiIntegration
from nanoclaw.core import NanoClaw
from nanoclaw.agent.manager import AgentManager


async def main():
    """主函数"""
    print("=== ag-ui 集成使用样例 ===")
    
    # 1. 初始化 ag-ui 集成
    print("1. 初始化 ag-ui 集成...")
    agui_integration = AguiIntegration()
    print("✓ ag-ui 集成初始化成功")
    
    # 2. 与 NanoClaw 核心集成
    print("\n2. 与 NanoClaw 核心集成...")
    nanoclaw = NanoClaw()
    agui_integration.integrate_with_nanoclaw(nanoclaw)
    print("✓ 与 NanoClaw 核心集成成功")
    
    # 3. 与 AgentManager 集成
    print("\n3. 与 AgentManager 集成...")
    agent_manager = AgentManager()
    agui_integration.integrate_with_agent_manager(agent_manager)
    print("✓ 与 AgentManager 集成成功")
    
    # 4. 创建带有 ag-ui 支持的 Agent
    print("\n4. 创建带有 ag-ui 支持的 Agent...")
    agent = agent_manager.create_agent_with_agui("test-agent-1", "test-agent-type")
    print(f"✓ Agent 创建成功: {agent.agent_id}")
    
    # 5. 发送消息
    print("\n5. 发送消息...")
    await agent.send_message("user", "Hello, how are you?", "run-001")
    print("✓ 发送普通消息成功")
    
    # 发送流式消息
    print("\n发送流式消息...")
    async for event in agent.send_stream_message("assistant", "I'm fine, thank you! How can I help you today?", "run-001"):
        print(f"  流式消息事件: {event['type']} - {event['data']['content']}")
    print("✓ 发送流式消息成功")
    
    # 6. 调用工具
    print("\n6. 调用工具...")
    # 注册工具
    def greet_tool(name):
        return f"Hello, {name}!"
    
    agent.agui_tool_handler.register_tool("greet", greet_tool)
    print("✓ 工具注册成功")
    
    # 调用工具
    result = await agent.call_tool("greet", {"name": "Alice"}, "run-001")
    print(f"✓ 工具调用成功，结果: {result}")
    
    # 7. 更新和获取状态
    print("\n7. 更新和获取状态...")
    # 更新状态
    await agent.update_state({"status": "running", "task": "processing"}, "run-001")
    print("✓ 状态更新成功")
    
    # 获取状态
    state = agent.get_state()
    print(f"✓ 获取状态成功: {state}")
    
    # 8. 处理事件流
    print("\n8. 处理事件流...")
    event_stream = nanoclaw.get_agui_event_stream()
    
    # 收集事件
    events = await event_stream.collect(10)
    print(f"✓ 收集到 {len(events)} 个事件")
    for i, event in enumerate(events):
        print(f"  事件 {i+1}: {event['type']}")
    
    print("\n=== 样例执行完成 ===")


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())
