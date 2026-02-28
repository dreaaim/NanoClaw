"""ag-ui 工具调用功能"""
from typing import Dict, Any, Optional, Callable
from .events import ToolCallEvent, AguiEventStream


class AguiToolHandler:
    """ag-ui 工具处理器"""
    def __init__(self, event_stream: AguiEventStream):
        self.event_stream = event_stream
        self.tools: Dict[str, Callable] = {}  # 工具名称 -> 工具函数
    
    def register_tool(self, name: str, tool_func: Callable, description: str = ""):
        """注册工具"""
        self.tools[name] = tool_func
    
    async def call_tool(self, tool_name: str, tool_params: Dict[str, Any], run_id: str, step_id: Optional[str] = None):
        """调用工具"""
        # 发送工具调用事件
        call_event = ToolCallEvent("call", tool_name, tool_params, run_id, step_id)
        await self.event_stream.emit(call_event)
        
        # 执行工具
        try:
            if tool_name in self.tools:
                tool_func = self.tools[tool_name]
                # 检查是否为异步函数
                import inspect
                if inspect.iscoroutinefunction(tool_func):
                    result = await tool_func(**tool_params)
                else:
                    # 同步函数直接调用
                    result = tool_func(**tool_params)
                # 发送工具响应事件
                response_event = ToolCallEvent("response", tool_name, {"result": result}, run_id, step_id)
                await self.event_stream.emit(response_event)
                return result
            else:
                # 工具不存在
                error_event = ToolCallEvent("error", tool_name, {"error": "Tool not found"}, run_id, step_id)
                await self.event_stream.emit(error_event)
                raise ValueError(f"Tool {tool_name} not found")
        except Exception as e:
            # 工具执行出错
            error_event = ToolCallEvent("error", tool_name, {"error": str(e)}, run_id, step_id)
            await self.event_stream.emit(error_event)
            raise
    
    def create_tool_description(self, name: str, description: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """创建工具描述"""
        return {
            "name": name,
            "description": description,
            "parameters": parameters
        }
    
    def get_registered_tools(self) -> list:
        """获取已注册的工具列表"""
        return list(self.tools.keys())


class AguiToolIntegration:
    """ag-ui 工具集成"""
    def __init__(self, tool_handler: AguiToolHandler):
        self.tool_handler = tool_handler
    
    def integrate_with_nanoclaw(self, nanoclaw_tool_system):
        """与 NanoClaw 工具系统集成"""
        # 这里假设 nanoclaw_tool_system 有一个 get_tools() 方法返回所有工具
        # 以及一个 execute_tool() 方法执行工具
        if hasattr(nanoclaw_tool_system, "get_tools"):
            tools = nanoclaw_tool_system.get_tools()
            for tool_name, tool_info in tools.items():
                # 注册工具到 ag-ui 工具处理器
                self.tool_handler.register_tool(
                    name=tool_name,
                    tool_func=lambda tn=tool_name, **params: nanoclaw_tool_system.execute_tool(tn, **params),
                    description=tool_info.get("description", "")
                )


__all__ = [
    "AguiToolHandler",
    "AguiToolIntegration"
]
