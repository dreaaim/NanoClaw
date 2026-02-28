"""AG-UI 客户端实现"""

import asyncio
import os
from agent_framework import Agent
from agent_framework_ag_ui import AGUIChatClient

async def main():
    server_url = os.environ.get("AGUI_SERVER_URL", "http://127.0.0.1:8888/")
    print(f"Connecting to AG-UI server at: {server_url}\n")

    chat_client = AGUIChatClient(endpoint=server_url)
    agent = Agent(
        name="ClientAgent",
        client=chat_client,
        instructions="You are a helpful assistant.",
    )

    thread = agent.create_session()

    while True:
        message = input("\nUser (:q to quit): ")
        if message.lower() in (":q", "quit"):
            break

        print("\nAssistant: ", end="", flush=True)
        async for update in agent.run(message, session=thread, stream=True):
            if update.text:
                print(update.text, end="", flush=True)
        print()

if __name__ == "__main__":
    asyncio.run(main())
