---
标题: "在循环中引入人类参与的 AG-UI 系统"
链接: "https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/human-in-the-loop?pivots=programming-language-python"
作者: "[[moonbox3]]"
创建时间: "2026-02-28T16:13:28+08:00"
摘要: "本文指导开发者如何在 Microsoft 代理框架中通过 AG-UI 实现人机协同审批机制，确保代理在执行高风险任务前获得用户授权。"
tags:
---
#摘要
本文详细介绍了如何在 Microsoft 代理框架中利用 AG-UI 协议实现“人机协同”（Human-in-the-loop）审批工作流。内容涵盖了 .NET (C#) 和 Python 的具体实现，说明了如何将敏感工具标记为“需审批”、如何通过中间件在服务器与客户端之间传递审批信号，以及客户端如何处理并反馈用户的决策，以确保关键操作的安全性和可控性。
# 关键要素
- **核心功能**：允许代理在执行特定操作前请求用户批准，适用于转账、删除等敏感任务。
- **C# 实现**：使用 `ApprovalRequiredAIFunction` 包装工具，并通过双向中间件拦截与转换 `FunctionApprovalRequestContent`。
- **Python 实现**：通过 `@tool(approval_mode="always_require")` 装饰器标记，并使用 `AgentFrameworkAgent` 包装代理以启用 HITL。
- **通信机制**：将审批请求转换为 AG-UI 的“客户端工具调用”，由前端渲染 UI 并返回结果。
- **状态管理**：利用 `AdditionalProperties` 跟踪审批 ID，确保请求与响应的关联，无需外部数据库。
- **消息清理**：服务器端需清理审批过程中的临时工具调用消息，以避免 Azure OpenAI 的协议错误。

-------


本教程介绍如何使用 AG-UI 实现人为介入的工作流，其中用户必须在工具执行前批准这些执行。 这对于敏感操作（如财务交易、数据修改或具有重大后果的操作）至关重要。

## 先决条件

在开始之前，请确保已完成 [后端工具呈现](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/backend-tool-rendering) 教程并了解：

- 如何创建函数工具
- AG-UI 如何处理工具事件流
- 基本服务器和客户端设置

## 什么是人机循环？

人机交互（HITL）是一种模式，其中代理在执行某些操作之前请求用户批准。 使用 AG-UI：

- 代理会像往常一样生成工具调用
- 服务器不会立即执行，而是将审批请求发送到客户端
- 客户端显示请求并提示用户
- 用户批准或拒绝操作
- 服务器接收响应并相应地继续

### 优点

- **安全** ：防止意外的操作被执行
- **透明度** ：用户确切地看到代理想要执行的作
- **控制** ：用户对敏感操作有最终决定权
- **合规性** ：满足人工监督的法规要求

## 用于审批的标记工具

若要要求批准工具，请使用 `approval_mode` 修饰器中的 `@tool` 参数：

```python
from agent_framework import tool
from typing import Annotated
from pydantic import Field

@tool(approval_mode="always_require")
def send_email(
    to: Annotated[str, Field(description="Email recipient address")],
    subject: Annotated[str, Field(description="Email subject line")],
    body: Annotated[str, Field(description="Email body content")],
) -> str:
    """Send an email to the specified recipient."""
    # Send email logic here
    return f"Email sent to {to} with subject '{subject}'"

@tool(approval_mode="always_require")
def delete_file(
    filepath: Annotated[str, Field(description="Path to the file to delete")],
) -> str:
    """Delete a file from the filesystem."""
    # Delete file logic here
    return f"File {filepath} has been deleted"
```

### 审批模式

- **`always_require`** ：在执行前始终请求审批
- **`never_require`** ：从不请求审批（默认行为）
- **`conditional`** ：根据某些条件（自定义逻辑）请求审批

下面是一个完整的服务器实现，其中包含审批所需的工具：

```python
"""AG-UI server with human-in-the-loop."""

import os
from typing import Annotated

from agent_framework import Agent, tool
from agent_framework_ag_ui import AgentFrameworkAgent, add_agent_framework_fastapi_endpoint
import openai
from fastapi import FastAPI
from pydantic import Field

# Tools that require approval
@tool(approval_mode="always_require")
def transfer_money(
    from_account: Annotated[str, Field(description="Source account number")],
    to_account: Annotated[str, Field(description="Destination account number")],
    amount: Annotated[float, Field(description="Amount to transfer")],
    currency: Annotated[str, Field(description="Currency code")] = "USD",
) -> str:
    """Transfer money between accounts."""
    return f"Transferred {amount} {currency} from {from_account} to {to_account}"

@tool(approval_mode="always_require")
def cancel_subscription(
    subscription_id: Annotated[str, Field(description="Subscription identifier")],
) -> str:
    """Cancel a subscription."""
    return f"Subscription {subscription_id} has been cancelled"

# Regular tools (no approval required)
@tool
def check_balance(
    account: Annotated[str, Field(description="Account number")],
) -> str:
    """Check account balance."""
    # Simulated balance check
    return f"Account {account} balance: $5,432.10 USD"

# Read required configuration
api_key = os.environ.get("OPENAI_API_KEY")
model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable is required")

openai.api_key = api_key

class OpenAIChatClient:
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model
    
    def get_response(self, messages, stream=False, **kwargs):
        if stream:
            return openai.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=True,
                **kwargs
            )
        else:
            return openai.chat.completions.create(
                model=self.model,
                messages=messages,
                **kwargs
            )

chat_client = OpenAIChatClient(api_key=api_key, model=model)

# Create agent with tools
agent = Agent(
    name="BankingAssistant",
    instructions="You are a banking assistant. Help users with their banking needs. Always confirm details before performing transfers.",
    chat_client=chat_client,
    tools=[transfer_money, cancel_subscription, check_balance],
)

# Wrap agent to enable human-in-the-loop
wrapped_agent = AgentFrameworkAgent(
    agent=agent,
    require_confirmation=True,  # Enable human-in-the-loop
)

# Create FastAPI app
app = FastAPI(title="AG-UI Banking Assistant")
add_agent_framework_fastapi_endpoint(app, wrapped_agent, "/")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8888)
```

### 关键概念

- **`AgentFrameworkAgent` 包装器** ：启用 AG-UI 协议功能，例如人机交互循环
- **`require_confirmation=True`** ：激活标记工具的审批工作流
- **工具级控制** ：只有带有 `approval_mode="always_require"` 标记的工具将请求批准

## 了解审批事件

当工具需要审批时，客户端会收到以下事件：

### 审批请求事件

```python
{
    "type": "APPROVAL_REQUEST",
    "approvalId": "approval_abc123",
    "steps": [
        {
            "toolCallId": "call_xyz789",
            "toolCallName": "transfer_money",
            "arguments": {
                "from_account": "1234567890",
                "to_account": "0987654321",
                "amount": 500.00,
                "currency": "USD"
            }
        }
    ],
    "message": "Do you approve the following actions?"
}
```

### 审批响应格式

客户端必须发送审批响应：

```python
# Approve
{
    "type": "APPROVAL_RESPONSE",
    "approvalId": "approval_abc123",
    "approved": True
}

# Reject
{
    "type": "APPROVAL_RESPONSE",
    "approvalId": "approval_abc123",
    "approved": False
}
```

## 支持审批流程的客户端

使用 `AGUIChatClient` 来处理审批请求的客户端如下：

```python
"""AG-UI client with human-in-the-loop support."""

import asyncio
import os

from agent_framework import Agent, ToolCallContent, ToolResultContent
from agent_framework_ag_ui import AGUIChatClient

def display_approval_request(update) -> None:
    """Display approval request details to the user."""
    print("\n\033[93m" + "=" * 60 + "\033[0m")
    print("\033[93mAPPROVAL REQUIRED\033[0m")
    print("\033[93m" + "=" * 60 + "\033[0m")

    # Display tool call details from update contents
    for i, content in enumerate(update.contents, 1):
        if isinstance(content, ToolCallContent):
            print(f"\nAction {i}:")
            print(f"  Tool: \033[95m{content.name}\033[0m")
            print(f"  Arguments:")
            for key, value in (content.arguments or {}).items():
                print(f"    {key}: {value}")

    print("\n\033[93m" + "=" * 60 + "\033[0m")

async def main():
    """Main client loop with approval handling."""
    server_url = os.environ.get("AGUI_SERVER_URL", "http://127.0.0.1:8888/")
    print(f"Connecting to AG-UI server at: {server_url}\n")

    # Create AG-UI chat client
    chat_client = AGUIChatClient(server_url=server_url)

    # Create agent with the chat client
    agent = Agent(
        name="ClientAgent",
        chat_client=chat_client,
        instructions="You are a helpful assistant.",
    )

    # Get a thread for conversation continuity
    thread = agent.create_session()

    try:
        while True:
            message = input("\nUser (:q or quit to exit): ")
            if not message.strip():
                continue

            if message.lower() in (":q", "quit"):
                break

            print("\nAssistant: ", end="", flush=True)
            pending_approval_update = None

            async for update in agent.run(message, session=thread, stream=True):
                # Check if this is an approval request
                # (Approval requests are detected by specific metadata or content markers)
                if update.additional_properties and update.additional_properties.get("requires_approval"):
                    pending_approval_update = update
                    display_approval_request(update)
                    break  # Exit the loop to handle approval

                elif event_type == "RUN_FINISHED":
                    print(f"\n\033[92m[Run Finished]\033[0m")

                elif event_type == "RUN_ERROR":
                    error_msg = event.get("message", "Unknown error")
                    print(f"\n\033[91m[Error: {error_msg}]\033[0m")

            # Handle approval request
            if pending_approval:
                approval_id = pending_approval.get("approvalId")
                user_choice = input("\nApprove this action? (yes/no): ").strip().lower()
                approved = user_choice in ("yes", "y")

                print(f"\n\033[93m[Sending approval response: {approved}]\033[0m\n")

                async for event in client.send_approval_response(approval_id, approved):
                    event_type = event.get("type", "")

                    if event_type == "TEXT_MESSAGE_CONTENT":
                        print(f"\033[96m{event.get('delta', '')}\033[0m", end="", flush=True)

                    elif event_type == "TOOL_CALL_RESULT":
                        content = event.get("content", "")
                        print(f"\033[94m[Tool Result: {content}]\033[0m")

                    elif event_type == "RUN_FINISHED":
                        print(f"\n\033[92m[Run Finished]\033[0m")

                    elif event_type == "RUN_ERROR":
                        error_msg = event.get("message", "Unknown error")
                        print(f"\n\033[91m[Error: {error_msg}]\033[0m")

            print()

    except KeyboardInterrupt:
        print("\n\nExiting...")
    except Exception as e:
        print(f"\n\033[91mError: {e}\033[0m")

if __name__ == "__main__":
    asyncio.run(main())
```

在服务器和客户端运行的情况下：

```
User (:q or quit to exit): Transfer $500 from account 1234567890 to account 0987654321

[Run Started]
============================================================
APPROVAL REQUIRED
============================================================

Action 1:
  Tool: transfer_money
  Arguments:
    from_account: 1234567890
    to_account: 0987654321
    amount: 500.0
    currency: USD

============================================================

Approve this action? (yes/no): yes

[Sending approval response: True]

[Tool Result: Transferred 500.0 USD from 1234567890 to 0987654321]
The transfer of $500 from account 1234567890 to account 0987654321 has been completed successfully.
[Run Finished]
```

如果用户拒绝：

```
Approve this action? (yes/no): no

[Sending approval response: False]

I understand. The transfer has been cancelled and no money was moved.
[Run Finished]
```

## 自定义确认消息

通过采用定制的确认策略来定制审批消息：

```python
from typing import Any
from agent_framework_ag_ui import AgentFrameworkAgent, ConfirmationStrategy

class BankingConfirmationStrategy(ConfirmationStrategy):
    """Custom confirmation messages for banking operations."""

    def on_approval_accepted(self, steps: list[dict[str, Any]]) -> str:
        """Message when user approves the action."""
        tool_name = steps[0].get("toolCallName", "action")
        return f"Thank you for confirming. Proceeding with {tool_name}..."

    def on_approval_rejected(self, steps: list[dict[str, Any]]) -> str:
        """Message when user rejects the action."""
        return "Action cancelled. No changes have been made to your account."

    def on_state_confirmed(self) -> str:
        """Message when state changes are confirmed."""
        return "Changes confirmed and applied."

    def on_state_rejected(self) -> str:
        """Message when state changes are rejected."""
        return "Changes discarded."

# Use custom strategy
wrapped_agent = AgentFrameworkAgent(
    agent=agent,
    require_confirmation=True,
    confirmation_strategy=BankingConfirmationStrategy(),
)
```

## 最佳做法

### 清晰的工具说明

提供详细说明，以便用户了解他们正在批准的内容：

```python
@tool(approval_mode="always_require")
def delete_database(
    database_name: Annotated[str, Field(description="Name of the database to permanently delete")],
) -> str:
    """
    Permanently delete a database and all its contents.

    WARNING: This action cannot be undone. All data in the database will be lost.
    Use with extreme caution.
    """
    # Implementation
    pass
```

### 细粒度审批

请求对单个敏感操作进行审批，而不是批处理。

```python
# Good: Individual approval per transfer
@tool(approval_mode="always_require")
def transfer_money(...): pass

# Avoid: Batching multiple sensitive operations
# Users should approve each operation separately
```

### 信息性论据

使用描述性参数名称并提供上下文：

```python
@tool(approval_mode="always_require")
def purchase_item(
    item_name: Annotated[str, Field(description="Name of the item to purchase")],
    quantity: Annotated[int, Field(description="Number of items to purchase")],
    price_per_item: Annotated[float, Field(description="Price per item in USD")],
    total_cost: Annotated[float, Field(description="Total cost including tax and shipping")],
) -> str:
    """Purchase items from the store."""
    pass
```

### 超时处理

为审批请求设置合适的超时：

```python
# Client side
async with httpx.AsyncClient(timeout=120.0) as client:  # 2 minutes for user to respond
    # Handle approval
    pass
```

## 选择性审批

可以将需要审批的工具与不需要审批的工具结合使用：

```python
# No approval needed for read-only operations
@tool
def get_account_balance(...): pass

@tool
def list_transactions(...): pass

# Approval required for write operations
@tool(approval_mode="always_require")
def transfer_funds(...): pass

@tool(approval_mode="always_require")
def close_account(...): pass
```

现在您已经了解了“人机循环”，您可以：

- **[了解状态管理](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/state-management)** ：使用审批工作流管理共享状态
- **[探索高级模式](https://learn.microsoft.com/zh-cn/agent-framework/agents/tools/tool-approval)** ：详细了解代理框架中的审批模式

## 其他资源

- [AG-UI 概述](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/)
- [后端工具渲染](https://learn.microsoft.com/zh-cn/agent-framework/integrations/ag-ui/backend-tool-rendering)
- [具有审批的函数工具](https://learn.microsoft.com/zh-cn/agent-framework/agents/tools/tool-approval)