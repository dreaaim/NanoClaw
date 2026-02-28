"""ag-ui 与 NanoClaw 架构集成"""
from typing import Dict, Any, Optional
from .events import AguiEventStream
from .message import AguiMessageHandler, AguiMessageManager
from .tool import AguiToolHandler, AguiToolIntegration
from .state_core import AguiStateManager, AguiStateIntegration


class AguiIntegration:
    """ag-ui 与 NanoClaw 集成"""
    def __init__(self):
        # 初始化事件流
        self.event_stream = AguiEventStream()
        
        # 初始化各个组件
        self.message_handler = AguiMessageHandler(self.event_stream)
        self.message_manager = AguiMessageManager()
        self.tool_handler = AguiToolHandler(self.event_stream)
        self.state_manager = AguiStateManager(self.event_stream)
        
        # 初始化集成类
        self.tool_integration = AguiToolIntegration(self.tool_handler)
        self.state_integration = AguiStateIntegration(self.state_manager)
    
    def integrate_with_agent_manager(self, agent_manager):
        """与 AgentManager 集成"""
        # 为 AgentManager 添加 ag-ui 相关方法
        def create_agent_with_agui(agent_id: str, agent_type: str, config: Optional[Dict[str, Any]] = None):
            """创建带有 ag-ui 支持的 Agent"""
            agent = agent_manager.create_agent(agent_id, agent_type, config)
            # 为 Agent 添加 ag-ui 支持
            self._add_agui_support(agent)
            return agent
        
        # 替换原有的 create_agent 方法
        agent_manager.create_agent_with_agui = create_agent_with_agui
    
    def _add_agui_support(self, agent):
        """为 Agent 添加 ag-ui 支持"""
        # 添加 ag-ui 组件
        agent.agui_event_stream = self.event_stream
        agent.agui_message_handler = self.message_handler
        agent.agui_message_manager = self.message_manager
        agent.agui_tool_handler = self.tool_handler
        agent.agui_state_manager = self.state_manager
        
        # 添加 ag-ui 相关方法
        async def send_message(self, role: str, content: str, run_id: str, step_id: Optional[str] = None):
            """发送消息"""
            return await self.agui_message_handler.send_message(role, content, run_id, step_id)
        
        async def send_stream_message(self, role: str, content: str, run_id: str, step_id: Optional[str] = None):
            """发送流式消息"""
            async for event in self.agui_message_handler.send_stream_message(role, content, run_id, step_id):
                yield event
        
        async def call_tool(self, tool_name: str, tool_params: Dict[str, Any], run_id: str, step_id: Optional[str] = None):
            """调用工具"""
            return await self.agui_tool_handler.call_tool(tool_name, tool_params, run_id, step_id)
        
        async def update_state(self, state_data: Dict[str, Any], run_id: str):
            """更新状态"""
            return await self.agui_state_manager.update_state(self.agent_id, state_data, run_id)
        
        def get_state(self):
            """获取状态"""
            return self.agui_state_manager.get_state(self.agent_id)
        
        # 动态添加方法到 Agent 实例
        agent.send_message = send_message.__get__(agent, agent.__class__)
        agent.send_stream_message = send_stream_message.__get__(agent, agent.__class__)
        agent.call_tool = call_tool.__get__(agent, agent.__class__)
        agent.update_state = update_state.__get__(agent, agent.__class__)
        agent.get_state = get_state.__get__(agent, agent.__class__)
    
    def integrate_with_nanoclaw(self, nanoclaw):
        """与 NanoClaw 核心集成"""
        # 添加 ag-ui 集成实例到 NanoClaw
        nanoclaw.agui = self
        
        # 添加 ag-ui 相关方法
        def get_agui_event_stream(self):
            """获取 ag-ui 事件流"""
            return self.agui.event_stream
        
        def get_agui_message_handler(self):
            """获取 ag-ui 消息处理器"""
            return self.agui.message_handler
        
        def get_agui_tool_handler(self):
            """获取 ag-ui 工具处理器"""
            return self.agui.tool_handler
        
        def get_agui_state_manager(self):
            """获取 ag-ui 状态管理器"""
            return self.agui.state_manager
        
        # 动态添加方法到 NanoClaw 实例
        nanoclaw.get_agui_event_stream = get_agui_event_stream.__get__(nanoclaw, nanoclaw.__class__)
        nanoclaw.get_agui_message_handler = get_agui_message_handler.__get__(nanoclaw, nanoclaw.__class__)
        nanoclaw.get_agui_tool_handler = get_agui_tool_handler.__get__(nanoclaw, nanoclaw.__class__)
        nanoclaw.get_agui_state_manager = get_agui_state_manager.__get__(nanoclaw, nanoclaw.__class__)
    
    def integrate_tool_system(self, tool_system):
        """集成工具系统"""
        self.tool_integration.integrate_with_nanoclaw(tool_system)
    
    def integrate_state_system(self, state_system):
        """集成状态系统"""
        self.state_integration.integrate_with_nanoclaw(state_system)


__all__ = [
    "AguiIntegration"
]
