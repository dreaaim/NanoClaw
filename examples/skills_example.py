#!/usr/bin/env python3
"""
NanoClaw Skills 模块使用示例

本示例展示如何使用 NanoClaw Skills 模块的各种功能：
1. 技能加载器
2. SKILL.md 解析器
3. 技能搜索
4. 技能验证
5. 自定义技能
6. FileAgentSkillsProvider 渐进式披露

运行方式: python examples/skills_example.py
"""

import os
import tempfile
import shutil
from pathlib import Path

# 导入 Skills 模块
from nanoclaw.skills import (
    Skill,
    FileSkill,
    SkillMetadata,
    SkillParser,
    SkillDefinition,
    SkillLoader,
    SkillInfo,
    ValidationError,
    FileAgentSkillsProvider,
    DisclosurePhase,
    ToolDefinition,
)


# ============================================================
# 辅助函数：创建示例技能目录
# ============================================================

def create_sample_skills_dir(base_dir: str) -> None:
    """创建示例技能目录"""
    
    # 创建目录结构
    os.makedirs(os.path.join(base_dir, "expense-report", "references"), exist_ok=True)
    os.makedirs(os.path.join(base_dir, "data-analysis", "scripts"), exist_ok=True)
    os.makedirs(os.path.join(base_dir, "weather", "assets"), exist_ok=True)
    
    # 创建 expense-report 技能
    expense_skill = """---
name: expense-report
description: Process and validate employee expense reports according to company policy. Use when asked about expense submissions, reimbursement rules, or spending limits.
license: Apache-2.0
compatibility: Requires python3
metadata:
  author: finance-team
  version: "2.1"
allowed-tools: calculator web_search
---

# Expense Report Processing Skill

This skill helps process expense reports according to company policy.

## Validation Rules

- Receipts required for expenses over $50
- Maximum daily meal allowance: $75
- Travel must be pre-approved
- Hotel limit: $150/night

## Common Questions

- "How do I submit an expense?" -> Provide submission process
- "What's covered?" -> List covered expense types
- "Why was it rejected?" -> Explain rejection reasons
- "What's my balance?" -> Check remaining budget

## Workflow

1. Collect expense details
2. Validate against policy
3. Calculate reimbursement
4. Generate report
"""
    
    # 创建 expense-report 政策 FAQ
    expense_faq = """# Expense Policy FAQ

## Q: What expenses are covered?

A: The following expenses are covered:
- Business travel (airfare, hotel, meals)
- Client entertainment
- Office supplies
- Professional development

## Q: What's not covered?

A: The following are not covered:
- Personal expenses
- Upgrades without approval
- Alcohol (except client entertainment)
- Spouse travel

## Q: How long does reimbursement take?

A: Typically 2-3 weeks after submission.
"""
    
    # 创建 data-analysis 技能
    data_skill = """---
name: data-analysis
description: Analyze data and generate insights. Use when asked to analyze data, create charts, or generate reports.
metadata:
  author: data-team
  version: "1.5"
allowed-tools: code_interpreter file_search
---

# Data Analysis Skill

This skill provides comprehensive data analysis capabilities.

## Capabilities

- Statistical analysis (mean, median, std dev)
- Data visualization (charts, graphs)
- Report generation
- Trend analysis
- Correlation

## Usage

 detection1. Load the data file
2. Perform analysis
3. Generate visualizations
4. Create summary report

## Supported Formats

- CSV
- JSON
- Excel
- Parquet
"""
    
    # 创建 weather 技能
    weather_skill = """---
name: weather
description: Get weather information for any location. Use when asked about weather, temperature, or forecasts.
metadata:
  author: tools-team
  version: "1.0"
---

# Weather Skill

This skill provides weather information for any location.

## Capabilities

- Current weather
- 7-day forecast
- Hourly forecast
- Weather alerts

## Usage

Simply ask about weather in a specific location.
Example: "What's the weather in Tokyo?"
"""
    
    # 写入文件
    with open(os.path.join(base_dir, "expense-report", "SKILL.md"), "w") as f:
        f.write(expense_skill)
    
    with open(os.path.join(base_dir, "expense-report", "references", "POLICY_FAQ.md"), "w") as f:
        f.write(expense_faq)
    
    with open(os.path.join(base_dir, "data-analysis", "SKILL.md"), "w") as f:
        f.write(data_skill)
    
    with open(os.path.join(base_dir, "weather", "SKILL.md"), "w") as f:
        f.write(weather_skill)


# ============================================================
# 示例 1: 解析 SKILL.md
# ============================================================

def demo_skill_parser():
    """演示技能解析器"""
    print("\n" + "="*60)
    print("示例 1: 技能解析器")
    print("="*60)
    
    # 创建临时技能目录
    with tempfile.TemporaryDirectory() as tmpdir:
        create_sample_skills_dir(tmpdir)
        
        # 解析单个技能文件
        skill_file = os.path.join(tmpdir, "expense-report", "SKILL.md")
        parser = SkillParser()
        definition = parser.parse_file(skill_file)
        
        print(f"\n技能名称: {definition.name}")
        print(f"技能描述: {definition.description}")
        print(f"许可证: {definition.license}")
        print(f"兼容性: {definition.compatibility}")
        print(f"元数据: {definition.metadata}")
        print(f"允许工具: {definition.allowed_tools}")
        print(f"\n内容预览:\n{definition.content[:200]}...")


# ============================================================
# 示例 2: 技能加载器
# ============================================================

def demo_skill_loader():
    """演示技能加载器"""
    print("\n" + "="*60)
    print("示例 2: 技能加载器")
    print("="*60)
    
    # 创建临时技能目录
    with tempfile.TemporaryDirectory() as tmpdir:
        create_sample_skills_dir(tmpdir)
        
        # 创建技能加载器
        loader = SkillLoader(tmpdir)
        
        # 加载所有技能
        print("\n加载所有技能:")
        skills = loader.load_all()
        
        for skill in skills:
            print(f"\n  技能: {skill.name}")
            print(f"  描述: {skill.description[:50]}...")
            print(f"  元数据: {skill.metadata}")
        
        # 加载单个技能
        print("\n\n加载单个技能:")
        skill = loader.load_skill("expense-report")
        print(f"  名称: {skill.name}")
        print(f"  内容长度: {len(skill.get_prompt())} 字符")
        
        # 获取技能信息列表
        print("\n\n获取技能信息列表:")
        skill_infos = loader.get_skill_infos()
        
        for info in skill_infos:
            print(f"\n  技能: {info.name}")
            print(f"  路径: {info.path}")
            print(f"  有效: {info.is_valid}")


# ============================================================
# 示例 3: 技能搜索
# ============================================================

def demo_skill_search():
    """演示技能搜索"""
    print("\n" + "="*60)
    print("示例 3: 技能搜索")
    print("="*60)
    
    # 创建临时技能目录
    with tempfile.TemporaryDirectory() as tmpdir:
        create_sample_skills_dir(tmpdir)
        
        loader = SkillLoader(tmpdir)
        
        # 搜索技能
        print("\n搜索 'expense':")
        results = loader.search("expense")
        for skill in results:
            print(f"  找到: {skill.name}")
        
        # 搜索 'data'
        print("\n搜索 'data':")
        results = loader.search("data")
        for skill in results:
            print(f"  找到: {skill.name}")
        
        # 搜索 'weather'
        print("\n搜索 'weather':")
        results = loader.search("weather")
        for skill in results:
            print(f"  找到: {skill.name}")


# ============================================================
# 示例 4: 技能验证
# ============================================================

def demo_skill_validation():
    """演示技能验证"""
    print("\n" + "="*60)
    print("示例 4: 技能验证")
    print("="*60)
    
    # 创建临时技能目录
    with tempfile.TemporaryDirectory() as tmpdir:
        create_sample_skills_dir(tmpdir)
        
        loader = SkillLoader(tmpdir)
        
        # 验证所有技能
        print("\n验证所有技能:")
        results = loader.validate_all()
        
        for result in results:
            status = "✓" if result.is_valid else "✗"
            print(f"\n{status} {result.skill_name}")
            
            if not result.is_valid:
                for error in result.errors:
                    print(f"  错误: {error}")
            else:
                print(f"  验证通过!")


# ============================================================
# 示例 5: 自定义技能
# ============================================================

def demo_custom_skill():
    """演示自定义技能"""
    print("\n" + "="*60)
    print("示例 5: 自定义技能")
    print("="*60)
    
    # 创建自定义技能
    class MyCustomSkill(Skill):
        def __init__(self):
            metadata = SkillMetadata(
                name="my-custom-skill",
                description="A custom skill that demonstrates extending the Skill class",
                category="custom",
                tags=["custom", "example", "demo"],
                author="Developer",
                version="1.0.0",
            )
            super().__init__(metadata)
        
        def load(self) -> str:
            return """# My Custom Skill

This is a custom skill implementation that demonstrates
how to extend the base Skill class.

## Features

- Custom functionality
- Parameter handling
- Error handling

## Usage

Call the execute method with parameters.
"""
        
        def execute(self, **kwargs):
            action = kwargs.get("action", "default")
            if action == "greet":
                return {"message": "Hello from custom skill!"}
            elif action == "info":
                return {"name": self.name, "version": self.metadata.version}
            return {"result": "Action completed"}
    
    # 使用自定义技能
    skill = MyCustomSkill()
    
    print(f"\n技能名称: {skill.name}")
    print(f"技能描述: {skill.description}")
    print(f"元数据: {skill.metadata}")
    
    print("\n获取提示:")
    prompt = skill.get_prompt()
    print(f"  长度: {len(prompt)} 字符")
    
    print("\n执行动作:")
    result = skill.execute(action="greet")
    print(f"  greet: {result}")
    
    result = skill.execute(action="info")
    print(f"  info: {result}")


# ============================================================
# 示例 6: FileAgentSkillsProvider 渐进式披露
# ============================================================

def demo_skills_provider():
    """演示技能提供者渐进式披露"""
    print("\n" + "="*60)
    print("示例 6: FileAgentSkillsProvider 渐进式披露")
    print("="*60)
    
    # 创建临时技能目录
    with tempfile.TemporaryDirectory() as tmpdir:
        create_sample_skills_dir(tmpdir)
        
        # 创建技能提供者
        provider = FileAgentSkillsProvider(skill_path=tmpdir)
        
        # ===== 第1阶段: Prompt =====
        # 获取技能摘要（用于系统提示）
        print("\n[Prompt 阶段] 获取技能摘要:")
        summaries = provider.get_skill_summaries()
        
        for summary in summaries:
            print(f"\n  技能: {summary.name}")
            print(f"  描述: {summary.description}")
        
        # 获取可用的 load_skill 和 read_skill_resource 工具
        print("\n\n可用工具:")
        tools = provider.get_tools()
        for tool in tools:
            print(f"  - {tool.name}: {tool.description}")
        
        # ===== 第2阶段: Load =====
        # 加载完整技能内容
        print("\n\n[Load 阶段] 加载技能内容:")
        skill_content = provider.load_skill("expense-report")
        print(f"  expense-report 内容长度: {len(skill_content)} 字符")
        print(f"  预览: {skill_content[:150]}...")
        
        # ===== 第3阶段: Read =====
        # 读取技能资源
        print("\n\n[Read 阶段] 读取技能资源:")
        
        try:
            resource = provider.read_skill_resource(
                skill_name="expense-report",
                resource_path="references/POLICY_FAQ.md"
            )
            print(f"  资源长度: {len(resource)} 字符")
            print(f"  预览: {resource[:150]}...")
        except FileNotFoundError as e:
            print(f"  资源未找到: {e}")


# ============================================================
# 示例 7: FileSkill 使用
# ============================================================

def demo_file_skill():
    """演示基于文件的技能"""
    print("\n" + "="*60)
    print("示例 7: FileSkill 使用")
    print("="*60)
    
    # 创建临时技能目录
    with tempfile.TemporaryDirectory() as tmpdir:
        create_sample_skills_dir(tmpdir)
        
        # 创建 FileSkill
        skill_path = os.path.join(tmpdir, "expense-report")
        skill = FileSkill(skill_path=skill_path)
        
        print(f"\n技能名称: {skill.name}")
        print(f"技能描述: {skill.description}")
        print(f"元数据: {skill.metadata}")
        
        # 获取提示
        prompt = skill.get_prompt()
        print(f"\n提示长度: {len(prompt)} 字符")


# ============================================================
# 示例 8: 技能与工具集成
# ============================================================

def demo_skills_with_tools():
    """演示技能与工具集成"""
    print("\n" + "="*60)
    print("示例 8: 技能与工具集成")
    print("="*60)
    
    # 创建临时技能目录
    with tempfile.TemporaryDirectory() as tmpdir:
        create_sample_skills_dir(tmpdir)
        
        # 创建技能提供者
        provider = FileAgentSkillsProvider(skill_path=tmpdir)
        
        # 模拟 Agent 运行时使用技能
        print("\n模拟 Agent 使用技能:")
        
        # 1. 在系统提示中包含技能信息
        summaries = provider.get_skill_summaries()
        system_prompt = "You have access to the following skills:\n"
        for summary in summaries:
            system_prompt += f"- {summary.name}: {summary.description}\n"
        
        print("系统提示:")
        print(f"  {system_prompt[:200]}...")
        
        # 2. 当任务匹配时加载技能
        user_request = "I need to submit an expense report for a business trip"
        
        # 简单关键词匹配
        matched_skills = [s.name for s in summaries 
                         if any(k in user_request.lower() 
                               for k in s.description.lower().split())]
        
        print(f"\n匹配技能: {matched_skills}")
        
        # 3. 加载匹配的技能
        for skill_name in matched_skills:
            skill_content = provider.load_skill(skill_name)
            print(f"\n加载 {skill_name}:")
            print(f"  {skill_content[:100]}...")


# ============================================================
# 主函数
# ============================================================

def main():
    """主函数"""
    print("="*60)
    print("NanoClaw Skills 模块示例")
    print("="*60)
    
    # 运行所有演示
    demo_skill_parser()
    demo_skill_loader()
    demo_skill_search()
    demo_skill_validation()
    demo_custom_skill()
    demo_skills_provider()
    demo_file_skill()
    demo_skills_with_tools()
    
    print("\n" + "="*60)
    print("所有示例执行完成!")
    print("="*60)


if __name__ == "__main__":
    main()
