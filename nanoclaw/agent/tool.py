"""Agent tool module"""

from typing import Dict, Any, Callable

class AgentTool:
    """Agent tool class"""
    
    def __init__(self, name: str, description: str, func: Callable):
        """Initialize AgentTool"""
        self.name = name
        self.description = description
        self.func = func
    
    def execute(self, **kwargs) -> Any:
        """Execute tool"""
        return self.func(**kwargs)

class ToolRegistry:
    """Tool registry class"""
    
    def __init__(self):
        """Initialize ToolRegistry"""
        self.tools: Dict[str, AgentTool] = {}
    
    def register_tool(self, tool: AgentTool):
        """Register tool"""
        self.tools[tool.name] = tool
    
    def get_tool(self, name: str) -> AgentTool:
        """Get tool by name"""
        return self.tools.get(name)
    
    def list_tools(self) -> Dict[str, AgentTool]:
        """List all tools"""
        return self.tools
    
    def unregister_tool(self, name: str) -> bool:
        """Unregister tool"""
        if name in self.tools:
            del self.tools[name]
            return True
        return False

class ToolExecutor:
    """Tool executor class"""
    
    def __init__(self, tool_registry: ToolRegistry):
        """Initialize ToolExecutor"""
        self.tool_registry = tool_registry
    
    def execute_tool(self, tool_name: str, **kwargs) -> Any:
        """Execute tool"""
        tool = self.tool_registry.get_tool(tool_name)
        if tool:
            return tool.execute(**kwargs)
        raise ValueError(f"Tool {tool_name} not found")
    
    def get_tool_description(self, tool_name: str) -> str:
        """Get tool description"""
        tool = self.tool_registry.get_tool(tool_name)
        if tool:
            return tool.description
        return ""
    
    def list_available_tools(self) -> Dict[str, str]:
        """List available tools with their descriptions"""
        return {
            name: tool.description 
            for name, tool in self.tool_registry.list_tools().items()
        }