"""带状态管理的 AG-UI 服务器"""
import os
from agent_framework import Agent
from agent_framework_ag_ui import add_agent_framework_fastapi_endpoint
from fastapi import FastAPI
import openai
from .state.models import AgentState, Recipe, Ingredient, SkillLevel
from .state.tools import update_recipe, update_user_preferences, update_agent_state, clear_agent_state
from .state import AguiStateManager, DefaultStateManagementStrategy, RecipeConfirmationStrategy
from .events import AguiEventStream

api_key = os.environ.get("OPENAI_API_KEY")
model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable is required")

openai.api_key = api_key

class OpenAIChatClient:
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model
        openai.api_key = api_key
    
    def get_response(self, messages, stream=False, options=None, **kwargs):
        openai_kwargs = {k: v for k, v in kwargs.items() if k not in ['options', 'middleware', 'session']}
        
        def convert_messages(messages):
            converted = []
            for msg in messages:
                if hasattr(msg, 'role') and hasattr(msg, 'text'):
                    converted.append({
                        "role": msg.role,
                        "content": msg.text
                    })
                elif isinstance(msg, dict):
                    converted.append(msg)
            return converted
        
        converted_messages = convert_messages(messages)
        
        if stream:
            return openai.chat.completions.create(
                model=self.model,
                messages=converted_messages,
                stream=True,
                **openai_kwargs
            )
        else:
            return openai.chat.completions.create(
                model=self.model,
                messages=converted_messages,
                **openai_kwargs
            )

# 创建事件流和状态管理器
event_stream = AguiEventStream()
state_manager = AguiStateManager(event_stream)

# 注册状态模型
state_manager.register_state_model("recipe_agent", AgentState)

# 配置状态管理策略
state_strategy = RecipeConfirmationStrategy()

chat_client = OpenAIChatClient(api_key=api_key, model=model)

# 创建 Agent
agent = Agent(
    name="RecipeAgent",
    instructions="你是一个食谱助手，帮助用户创建和修改食谱。使用可用的工具来更新食谱状态。",
    chat_client=chat_client,
    tools=[update_recipe, update_user_preferences, update_agent_state, clear_agent_state],
)

# 创建 FastAPI 应用
app = FastAPI(title="AG-UI Server with State Management")

# 添加 CORS 中间件
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加 AG-UI 端点
add_agent_framework_fastapi_endpoint(app, agent, "/")

# 示例状态更新路由
from fastapi import HTTPException
from pydantic import BaseModel

class StateUpdateRequest(BaseModel):
    """状态更新请求"""
    agent_id: str
    state: dict
    run_id: str = "manual-run"

@app.post("/api/state/update")
async def update_state_endpoint(request: StateUpdateRequest):
    """手动更新状态"""
    try:
        event = await state_manager.update_state(
            request.agent_id,
            request.state,
            request.run_id
        )
        return {"success": True, "event_id": event.event_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/state/{agent_id}")
def get_state_endpoint(agent_id: str):
    """获取状态"""
    state = state_manager.get_state(agent_id)
    return {"state": state}

@app.post("/api/state/clear/{agent_id}")
def clear_state_endpoint(agent_id: str):
    """清除状态"""
    state_manager.clear_state(agent_id)
    return {"success": True}

# 示例食谱数据
@app.get("/api/recipe/example")
def get_example_recipe():
    """获取示例食谱"""
    example_recipe = Recipe(
        title="经典意大利面 carbonara",
        skill_level=SkillLevel.INTERMEDIATE,
        cooking_time="30分钟",
        ingredients=[
            Ingredient(icon="🍝", name="意大利面", amount="200g"),
            Ingredient(icon="🥓", name="培根", amount="100g"),
            Ingredient(icon="🥚", name="鸡蛋", amount="2个"),
            Ingredient(icon="🧀", name="帕玛森奶酪", amount="50g"),
            Ingredient(icon="🌿", name="黑胡椒", amount="适量")
        ],
        instructions=[
            "煮意大利面至 al dente",
            "煎培根至酥脆",
            "混合鸡蛋和奶酪",
            "将热意大利面与鸡蛋混合物混合",
            "撒上黑胡椒和额外的奶酪"
        ]
    )
    return example_recipe.model_dump()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8888)