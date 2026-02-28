#!/usr/bin/env python3
"""
NanoClaw 集成示例：Tools + Skills + Agent

本示例展示如何将 Tools 和 Skills 模块与 Agent 框架集成，
实现一个完整的多功能 Agent 系统。

主要功能：
1. 创建工具注册表并注册多种工具
2. 创建技能提供者并加载技能
3. 模拟 Agent 运行流程
4. 工具调用和技能加载的完整流程

运行方式: python examples/integration_example.py
"""

import asyncio
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

# 导入所有需要的模块
from nanoclaw.tools import (
    BaseTool,
    ToolRegistry,
    tool,
    get_global_registry,
    CodeInterpreter,
    FileSearchTool,
    FileIndexer,
    WebSearchTool,
    CalculatorTool,
    ExecTool,
    HTTPRequestTool,
    register_builtin_tools,
    ToolExecutor,
    ExecutionResult,
)
from nanoclaw.skills import (
    SkillLoader,
    FileAgentSkillsProvider,
    DisclosurePhase,
)
from nanoclaw.agent.manager import AgentManager


# ============================================================
# 辅助函数：创建示例技能目录
# ============================================================

def create_sample_skills_dir(base_dir: str) -> None:
    """创建示例技能目录"""
    
    os.makedirs(os.path.join(base_dir, "expense-report", "references"), exist_ok=True)
    os.makedirs(os.path.join(base_dir, "data-analysis", "scripts"), exist_ok=True)
    
    # expense-report 技能
    expense_skill = """---
name: expense-report
description: Process and validate employee expense reports. Use when asked about expense submissions, reimbursement rules, or spending limits.
metadata:
  author: finance-team
  version: "2.1"
allowed-tools: calculator web_search
---

# Expense Report Processing Skill

This skill helps process expense reports.

## Validation Rules

- Receipts required for expenses over $50
- Maximum daily meal allowance: $75
- Travel must be pre-approved
"""

    expense_faq = """# Expense Policy FAQ

## Q: What expenses are covered?

A: Business travel, client entertainment, office supplies.

## Q: How long does reimbursement take?

A: Typically 2-3 weeks.
"""

    # data-analysis 技能
    data_skill = """---
name: data-analysis
description: Analyze data and generate insights. Use when asked to analyze data, create charts, or generate reports.
metadata:
  author: data-team
  version: "1.5"
allowed-tools: code_interpreter
---

# Data Analysis Skill

This skill provides data analysis capabilities.

## Capabilities

- Statistical analysis
- Data visualization
- Report generation
"""

    # 写入文件
    with open(os.path.join(base_dir, "expense-report", "SKILL.md"), "w") as f:
        f.write(expense_skill)
    with open(os.path.join(base_dir, "expense-report", "references", "POLICY_FAQ.md"), "w") as f:
        f.write(expense_faq)
    with open(os.path.join(base_dir, "data-analysis", "SKILL.md"), "w") as f:
        f.write(data_skill)


# ============================================================
# 示例 1: 完整系统设置
# ============================================================

class AgentSystem:
    """集成 Agent 系统"""
    
    def __init__(self, skills_path: Optional[str] = None):
        self.tool_registry = ToolRegistry()
        self.tool_executor = ToolExecutor(
            enable_cache=True,
            enable_logging=True
        )
        self.skills_provider: Optional[FileAgentSkillsProvider] = None
        
        # 初始化工具和技能
        self._setup_tools()
        if skills_path:
            self._setup_skills(skills_path)
    
    def _setup_tools(self):
        """设置工具"""
        # 注册内置工具
        register_builtin_tools()
        
        # 获取内置工具并注册到我们的注册表
        from nanoclaw.tools import get_builtin_tools
        for tool in get_builtin_tools():
            self.tool_registry.register(tool)
        
        # 注册自定义工具
        self.tool_registry.register(CalculatorTool())
        self.tool_registry.register(CodeInterpreter())
        
        # 注册 @tool 装饰的工具
        self.tool_registry.register(add)
        self.tool_registry.register(multiply)
        
        print(f"已注册 {len(self.tool_registry.list_all())} 个工具")
    
    def _setup_skills(self, skills_path: str):
        """设置技能"""
        self.skills_provider = FileAgentSkillsProvider(skill_path=skills_path)
        
        # 获取技能摘要
        summaries = self.skills_provider.get_skill_summaries()
        print(f"已加载 {len(summaries)} 个技能")
    
    def get_available_tools(self) -> List[Dict[str, Any]]:
        """获取可用工具"""
        return self.tool_registry.get_all_schemas()
    
    def get_available_skills(self) -> List[Dict[str, Any]]:
        """获取可用技能"""
        if not self.skills_provider:
            return []
        
        summaries = self.skills_provider.get_skill_summaries()
        return [
            {
                "name": s.name,
                "description": s.description
            }
            for s in summaries
        ]
    
    def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> ExecutionResult:
        """执行工具"""
        return self.tool_executor.execute(tool_name, parameters)
    
    def load_skill(self, skill_name: str) -> str:
        """加载技能"""
        if not self.skills_provider:
            raise ValueError("Skills provider not initialized")
        return self.skills_provider.load_skill(skill_name)
    
    def read_skill_resource(self, skill_name: str, resource_path: str) -> str:
        """读取技能资源"""
        if not self.skills_provider:
            raise ValueError("Skills provider not initialized")
        return self.skills_provider.read_skill_resource(skill_name, resource_path)


# ============================================================
# 示例 2: Agent 模拟器
# ============================================================

class SimpleAgentSimulator:
    """简单的 Agent 模拟器"""
    
    def __init__(self, system: AgentSystem):
        self.system = system
        self.conversation_history: List[Dict[str, str]] = []
        self.loaded_skills: Dict[str, str] = {}
    
    def run(self, user_input: str) -> str:
        """运行 Agent"""
        self.conversation_history.append({
            "role": "user",
            "content": user_input
        })
        
        # 分析用户输入
        response = self._process_input(user_input)
        
        self.conversation_history.append({
            "role": "assistant",
            "content": response
        })
        
        return response
    
    def _process_input(self, user_input: str) -> str:
        """处理用户输入"""
        user_input_lower = user_input.lower()
        
        # 检查是否需要使用工具
        if "calculate" in user_input_lower or "计算" in user_input_lower:
            return self._handle_calculator(user_input)
        
        elif "search" in user_input_lower or "搜索" in user_input_lower:
            return self._handle_search(user_input)
        
        elif "code" in user_input_lower or "run" in user_input_lower or "执行" in user_input_lower:
            return self._handle_code(user_input)
        
        elif "expense" in user_input_lower or "报销" in user_input_lower:
            return self._handle_expense(user_input)
        
        elif "analyze" in user_input_lower or "分析" in user_input_lower:
            return self._handle_analysis(user_input)
        
        elif "skill" in user_input_lower:
            return self._handle_skills()
        
        else:
            return "我可以帮助您完成计算、搜索、执行代码、处理报销和分析数据。请告诉我您需要什么帮助？"
    
    def _handle_calculator(self, user_input: str) -> str:
        """处理计算请求"""
        # 简单解析：提取数学表达式
        import re
        expr_match = re.search(r'[\d+\-*/().]+', user_input)
        
        if expr_match:
            expression = expr_match.group()
            result = self.system.execute_tool("calculator", {"expression": expression})
            
            if result.success:
                return f"计算结果：{expression} = {result.result}"
            else:
                return f"计算错误：{result.error}"
        
        return "请提供有效的数学表达式"
    
    def _handle_search(self, user_input: str) -> str:
        """处理搜索请求"""
        # 简单解析：提取搜索关键词
        keywords = user_input.replace("search", "").replace("搜索", "").strip()
        
        if keywords:
            try:
                result = self.system.execute_tool("web_search", {
                    "query": keywords,
                    "limit": 3
                })
                
                if result.success and result.result:
                    response = f"搜索 '{keywords}' 的结果：\n\n"
                    for item in result.result:
                        response += f"- {item.title}\n"
                        response += f"  {item.snippet[:100]}...\n\n"
                    return response
            except Exception as e:
                return f"搜索出错：{str(e)}"
        
        return "请提供搜索关键词"
    
    def _handle_code(self, user_input: str) -> str:
        """处理代码执行请求"""
        # 简单解析：提取代码
        code_start = user_input.find("```")
        if code_start != -1:
            code_end = user_input.find("```", code_start + 3)
            if code_end != -1:
                code = user_input[code_start+3:code_end].strip()
                
                result = self.system.execute_tool("code_interpreter", {"code": code})
                
                if result.success:
                    return f"执行结果：\n{result.result.get('output', str(result.result))}"
                else:
                    return f"执行错误：{result.error}"
        
        return "请提供要执行的代码（使用 ``` 包裹）"
    
    def _handle_expense(self, user_input: str) -> str:
        """处理报销请求"""
        # 加载 expense-report 技能
        if "expense-report" not in self.loaded_skills:
            try:
                content = self.system.load_skill("expense-report")
                self.loaded_skills["expense-report"] = content
            except Exception as e:
                return f"加载技能失败：{str(e)}"
        
        # 检查是否需要 FAQ
        if "faq" in user_input.lower() or "政策" in user_input.lower():
            try:
                faq = self.system.read_skill_resource(
                    "expense-report", 
                    "references/POLICY_FAQ.md"
                )
                return f"报销政策 FAQ：\n\n{faq}"
            except Exception as e:
                return f"读取 FAQ 失败：{str(e)}"
        
        content = self.loaded_skills.get("expense-report", "")
        return f"报销处理技能已加载：\n\n{content[:300]}..."
    
    def _handle_analysis(self, user_input: str) -> str:
        """处理分析请求"""
        # 加载 data-analysis 技能
        if "data-analysis" not in self.loaded_skills:
            try:
                content = self.system.load_skill("data-analysis")
                self.loaded_skills["data-analysis"] = content
            except Exception as e:
                return f"加载技能失败：{str(e)}"
        
        content = self.loaded_skills.get("data-analysis", "")
        return f"数据分析技能已加载：\n\n{content[:300]}..."
    
    def _handle_skills(self) -> str:
        """列出所有技能"""
        skills = self.system.get_available_skills()
        
        if not skills:
            return "没有可用的技能"
        
        response = "可用的技能：\n\n"
        for skill in skills:
            response += f"- {skill['name']}: {skill['description']}\n"
        
        return response


# ============================================================
# 示例 3: 运行集成示例
# ============================================================

def demo_integration():
    """演示集成系统"""
    print("\n" + "="*60)
    print("示例: Tools + Skills + Agent 集成")
    print("="*60)
    
    # 创建临时技能目录
    with tempfile.TemporaryDirectory() as tmpdir:
        create_sample_skills_dir(tmpdir)
        
        # 创建集成系统
        print("\n1. 初始化系统...")
        system = AgentSystem(skills_path=tmpdir)
        
        # 显示可用工具
        print("\n2. 可用工具:")
        tools = system.get_available_tools()
        for t in tools[:5]:
            func = t.get("function", {})
            print(f"  - {func.get('name')}: {func.get('description', '')[:50]}...")
        print(f"  ... 共 {len(tools)} 个工具")
        
        # 显示可用技能
        print("\n3. 可用技能:")
        skills = system.get_available_skills()
        for skill in skills:
            print(f"  - {skill['name']}: {skill['description'][:50]}...")
        
        # 创建 Agent 模拟器
        print("\n4. 创建 Agent 模拟器...")
        agent = SimpleAgentSimulator(system)
        
        # 运行示例对话
        print("\n5. 运行对话:")
        print("-" * 40)
        
        # 示例 1: 计算
        print("\n用户: 计算 123 + 456")
        response = agent.run("计算 123 + 456")
        print(f"Agent: {response}")
        
        # 示例 2: 搜索
        print("\n用户: search Python tutorial")
        response = agent.run("search Python tutorial")
        print(f"Agent: {response[:200]}...")
        
        # 示例 3: 代码执行
        print("\n用户: 执行代码 print('Hello World')")
        response = agent.run("执行代码 ```print('Hello World')```")
        print(f"Agent: {response}")
        
        # 示例 4: 技能加载 - 报销
        print("\n用户: 我想提交报销")
        response = agent.run("我想提交报销")
        print(f"Agent: {response[:200]}...")
        
        # 示例 5: 技能资源读取
        print("\n用户: 报销政策的 FAQ 是什么？")
        response = agent.run("报销政策的 FAQ 是什么？")
        print(f"Agent: {response[:300]}...")
        
        # 示例 6: 技能加载 - 数据分析
        print("\n用户: 我需要分析数据")
        response = agent.run("我需要分析数据")
        print(f"Agent: {response[:200]}...")
        
        # 示例 7: 列出所有技能
        print("\n用户: 列出所有技能")
        response = agent.run("列出所有技能")
        print(f"Agent: {response}")


# ============================================================
# 示例 4: 完整的工作流
# ============================================================

def demo_workflow():
    """演示完整工作流"""
    print("\n" + "="*60)
    print("示例: 完整工作流")
    print("="*60)
    
    # 创建临时技能目录
    with tempfile.TemporaryDirectory() as tmpdir:
        create_sample_skills_dir(tmpdir)
        
        # 创建系统
        system = AgentSystem(skills_path=tmpdir)
        
        print("\n工作流：处理业务请求")
        print("-" * 40)
        
        # Step 1: 用户请求
        user_request = "我需要分析上个月的销售数据，并计算增长率"
        print(f"\n[Step 1] 用户请求: {user_request}")
        
        # Step 2: Agent 分析请求
        print("\n[Step 2] Agent 分析请求...")
        
        # 决定使用哪些工具/技能
        tools_to_use = []
        skills_to_load = []
        
        if "分析" in user_request or "analyze" in user_request.lower():
            skills_to_load.append("data-analysis")
        if "计算" in user_request or "calculate" in user_request.lower():
            tools_to_use.append("calculator")
        
        print(f"  需要加载技能: {skills_to_load}")
        print(f"  需要使用工具: {tools_to_use}")
        
        # Step 3: 加载技能
        print("\n[Step 3] 加载技能...")
        skill_contents = {}
        for skill_name in skills_to_load:
            content = system.load_skill(skill_name)
            skill_contents[skill_name] = content
            print(f"  已加载: {skill_name}")
        
        # Step 4: 使用工具
        print("\n[Step 4] 使用工具...")
        tool_results = {}
        
        if "calculator" in tools_to_use:
            # 模拟计算增长
            result = system.execute_tool("calculator", {
                "expression": "((150000 - 120000) / 120000) * 100"
            })
            tool_results["calculator"] = result
            print(f"  增长率计算: {result.result:.2f}%")
        
        # Step 5: 生成响应
        print("\n[Step 5] 生成响应...")
        
        response = "分析完成！\n\n"
        response += f"技能加载: {', '.join(skill_contents.keys())}\n"
        
        if "calculator" in tool_results:
            growth = tool_results["calculator"].result
            response += f"销售增长率: {growth:.2f}%\n"
        
        print(f"\n最终响应:\n{response}")


# ============================================================
# 示例 5: MCP 集成示例（模拟）
# ============================================================

def demo_mcp_integration():
    """演示 MCP 集成"""
    print("\n" + "="*60)
    print("示例: MCP 工具集成")
    print("="*60)
    
    from nanoclaw.tools import (
        MCPConnectionConfig,
        ConnectionType,
        MCPToolDefinition,
    )
    
    print("\nMCP 工具配置示例:")
    
    # 本地 MCP 配置
    local_config = MCPConnectionConfig(
        connection_type=ConnectionType.LOCAL,
        endpoint="http://localhost:3000",
    )
    
    print(f"\n1. 本地 MCP:")
    print(f"   类型: {local_config.connection_type}")
    print(f"   端点: {local_config.endpoint}")
    
    # 托管 MCP 配置
    hosted_config = MCPConnectionConfig(
        connection_type=ConnectionType.HOSTED,
        endpoint="https://foundry.microsoft.com",
        auth_token="YOUR_TOKEN",
    )
    
    print(f"\n2. 托管 MCP:")
    print(f"   类型: {hosted_config.connection_type}")
    print(f"   端点: {hosted_config.endpoint}")
    print(f"   认证: {'已配置' if hosted_config.auth_token else '未配置'}")
    
    print("\n注意: 实际使用需要 MCP 服务器运行")
    print("  启动本地 MCP: npx -y @example/mcp-server")
    print("  或配置托管 MCP 连接")


# ============================================================
# 主函数
# ============================================================

def main():
    """主函数"""
    print("="*60)
    print("NanoClaw 集成示例")
    print("Tools + Skills + Agent")
    print("="*60)
    
    # 运行所有演示
    demo_integration()
    demo_workflow()
    demo_mcp_integration()
    
    print("\n" + "="*60)
    print("所有示例执行完成!")
    print("="*60)


# ============================================================
# 装饰器定义的工具（用于注册）
# ============================================================

@tool(name="add", description="加法计算")
def add(a: int, b: int) -> int:
    return a + b


@tool(name="multiply", description="乘法计算")
def multiply(a: int, b: int) -> int:
    return a * b


if __name__ == "__main__":
    main()
