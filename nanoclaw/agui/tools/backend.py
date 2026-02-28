"""后端工具定义"""

from typing import Annotated, Any
from nanoclaw.tools.decorator import tool
from pydantic import Field


@tool
def get_weather(
    location: Annotated[str, Field(description="The city")],
) -> str:
    """获取指定位置的天气"""
    return f"The weather in {location} is sunny with 22°C."


@tool
def search_restaurants(
    location: Annotated[str, Field(description="The city to search in")],
    cuisine: Annotated[str, Field(description="Type of cuisine")] = "any",
) -> dict[str, Any]:
    """搜索餐厅"""
    return {
        "location": location,
        "cuisine": cuisine,
        "results": [
            {"name": "The Golden Fork", "rating": 4.5, "price": "$$"},
            {"name": "Bella Italia", "rating": 4.2, "price": "$$$"},
        ],
    }


@tool
def calculate_math(
    expression: Annotated[str, Field(description="Math expression to calculate")],
) -> str:
    """计算数学表达式"""
    try:
        result = eval(expression)
        return f"The result of {expression} is {result}"
    except Exception as e:
        return f"Error calculating expression: {str(e)}"


@tool
def get_current_time() -> str:
    """获取当前时间"""
    import datetime
    return f"Current time is {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
