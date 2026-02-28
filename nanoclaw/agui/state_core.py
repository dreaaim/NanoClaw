"""ag-ui 状态管理功能"""
from typing import Dict, Any, Optional, Type, TypeVar
from pydantic import BaseModel
from .events import StateEvent, AguiEventStream

T = TypeVar('T', bound=BaseModel)


class AguiStateManager:
    """ag-ui 状态管理器"""
    def __init__(self, event_stream: AguiEventStream):
        self.event_stream = event_stream
        self.states: Dict[str, Dict[str, Any]] = {}  # agent_id -> state_data
        self.state_models: Dict[str, Type[BaseModel]] = {}  # agent_id -> state_model
    
    def register_state_model(self, agent_id: str, model: Type[BaseModel]):
        """注册状态模型"""
        self.state_models[agent_id] = model
    
    async def update_state(self, agent_id: str, state_data: Dict[str, Any], run_id: str):
        """更新状态"""
        # 验证状态数据
        if agent_id in self.state_models:
            model = self.state_models[agent_id]
            try:
                # 验证状态数据
                validated_state = model(**state_data)
                # 转换为字典
                state_data = validated_state.model_dump()
            except Exception as e:
                raise ValueError(f"Invalid state data: {e}")
        
        # 更新本地状态
        self.states[agent_id] = state_data
        # 发送状态更新事件
        state_event = StateEvent(agent_id, state_data, run_id)
        await self.event_stream.emit(state_event)
        return state_event
    
    def get_state(self, agent_id: str) -> Dict[str, Any]:
        """获取状态"""
        return self.states.get(agent_id, {})
    
    def get_state_as_model(self, agent_id: str, model: Type[T]) -> Optional[T]:
        """获取状态并转换为模型"""
        state_data = self.get_state(agent_id)
        if state_data:
            try:
                return model(**state_data)
            except Exception:
                return None
        return None
    
    def clear_state(self, agent_id: str):
        """清除状态"""
        if agent_id in self.states:
            del self.states[agent_id]
    
    def get_all_states(self) -> Dict[str, Dict[str, Any]]:
        """获取所有状态"""
        return self.states


class AguiStateIntegration:
    """ag-ui 状态集成"""
    def __init__(self, state_manager: AguiStateManager):
        self.state_manager = state_manager
    
    def integrate_with_nanoclaw(self, nanoclaw_state_system):
        """与 NanoClaw 状态管理系统集成"""
        # 这里假设 nanoclaw_state_system 有以下方法：
        # - get_agent_state(agent_id)
        # - set_agent_state(agent_id, state)
        # - on_state_change(callback)
        
        # 注册状态变更回调
        if hasattr(nanoclaw_state_system, "on_state_change"):
            def state_change_callback(agent_id: str, new_state: Dict[str, Any]):
                # 当 NanoClaw 状态系统的状态变更时，更新 ag-ui 状态
                # 注意：这里需要在异步上下文中调用
                import asyncio
                asyncio.create_task(
                    self.state_manager.update_state(agent_id, new_state, "integration-run")
                )
            
            nanoclaw_state_system.on_state_change(state_change_callback)
    
    def sync_from_nanoclaw(self, nanoclaw_state_system, agent_id: str):
        """从 NanoClaw 状态系统同步状态"""
        if hasattr(nanoclaw_state_system, "get_agent_state"):
            state = nanoclaw_state_system.get_agent_state(agent_id)
            # 注意：这里需要在异步上下文中调用
            import asyncio
            asyncio.create_task(
                self.state_manager.update_state(agent_id, state, "sync-run")
            )
            return state
        return {}


class StateManagementStrategy:
    """状态管理策略基类"""
    def should_update(self, agent_id: str, current_state: Dict[str, Any], new_state: Dict[str, Any]) -> bool:
        """判断是否应该更新状态"""
        return True
    
    def process_state(self, agent_id: str, state: Dict[str, Any]) -> Dict[str, Any]:
        """处理状态数据"""
        return state


class DefaultStateManagementStrategy(StateManagementStrategy):
    """默认状态管理策略"""
    def should_update(self, agent_id: str, current_state: Dict[str, Any], new_state: Dict[str, Any]) -> bool:
        """只有当状态发生变化时才更新"""
        return current_state != new_state


class RecipeConfirmationStrategy(StateManagementStrategy):
    """食谱确认策略"""
    def should_update(self, agent_id: str, current_state: Dict[str, Any], new_state: Dict[str, Any]) -> bool:
        """只有当食谱发生变化时才更新"""
        current_recipe = current_state.get("recipe")
        new_recipe = new_state.get("recipe")
        return current_recipe != new_recipe


__all__ = [
    "AguiStateManager",
    "AguiStateIntegration",
    "StateManagementStrategy",
    "DefaultStateManagementStrategy",
    "RecipeConfirmationStrategy"
]
