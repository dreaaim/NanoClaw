"""测试状态管理功能"""
import asyncio
from nanoclaw.agui.state.models import AgentState, Recipe, Ingredient, SkillLevel
from nanoclaw.agui import AguiStateManager, DefaultStateManagementStrategy
from nanoclaw.agui.events import AguiEventStream


async def test_state_management():
    """测试状态管理"""
    print("开始测试状态管理功能...")
    
    # 创建事件流和状态管理器
    event_stream = AguiEventStream()
    state_manager = AguiStateManager(event_stream)
    
    # 注册状态模型
    state_manager.register_state_model("test_agent", AgentState)
    
    # 创建测试状态
    test_recipe = Recipe(
        title="测试食谱",
        skill_level=SkillLevel.BEGINNER,
        cooking_time="15分钟",
        ingredients=[
            Ingredient(icon="🍅", name="番茄", amount="2个"),
            Ingredient(icon="🧅", name="洋葱", amount="1个")
        ],
        instructions=["切碎番茄", "切碎洋葱", "翻炒"]
    )
    
    test_state = AgentState(
        recipe=test_recipe,
        conversation_history=[{"role": "user", "content": "你好"}]
    )
    
    # 测试更新状态
    print("\n1. 测试更新状态")
    event = await state_manager.update_state("test_agent", test_state.model_dump(), "test-run-1")
    print(f"状态更新事件类型: {event.event_type}")
    
    # 测试获取状态
    print("\n2. 测试获取状态")
    current_state = state_manager.get_state("test_agent")
    print(f"当前状态: {current_state}")
    
    # 测试获取状态为模型
    print("\n3. 测试获取状态为模型")
    state_model = state_manager.get_state_as_model("test_agent", AgentState)
    if state_model:
        print(f"状态模型: {state_model}")
    
    # 测试状态管理策略
    print("\n4. 测试状态管理策略")
    strategy = DefaultStateManagementStrategy()
    should_update = strategy.should_update("test_agent", current_state, current_state)
    print(f"状态未变化时是否应该更新: {should_update}")
    
    # 测试清除状态
    print("\n5. 测试清除状态")
    state_manager.clear_state("test_agent")
    cleared_state = state_manager.get_state("test_agent")
    print(f"清除后的状态: {cleared_state}")
    
    print("\n状态管理功能测试完成！")


if __name__ == "__main__":
    asyncio.run(test_state_management())