"""AG-UI 工具使用示例"""

import asyncio
import os
from agent_framework import Agent
from agent_framework_ag_ui import AGUIChatClient


async def main():
    """主函数"""
    server_url = os.environ.get("AGUI_SERVER_URL", "http://127.0.0.1:8888/")
    print(f"Connecting to AG-UI server at: {server_url}\n")

    chat_client = AGUIChatClient(server_url=server_url)
    agent = Agent(
        name="ClientAgent",
        chat_client=chat_client,
        instructions="You are a helpful assistant that uses available tools.",
    )

    thread = agent.create_session()

    print("=== AG-UI 工具使用示例 ===")
    print("可用工具:")
    print("1. get_weather - 获取指定位置的天气")
    print("2. search_restaurants - 搜索餐厅")
    print("3. calculate_math - 计算数学表达式")
    print("4. get_current_time - 获取当前时间")
    print("\n输入 ':q' 退出\n")

    while True:
        message = input("User (:q to quit): ")
        if message.lower() in (":q", "quit"):
            break

        print("\nAssistant: ", end="", flush=True)
        async for update in agent.run(message, session=thread, stream=True):
            if update.text:
                print(update.text, end="", flush=True)
        print()


if __name__ == "__main__":
    asyncio.run(main())
