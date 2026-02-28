# NanoClaw Skills 模块使用指南

## 概述

Skills 模块为 NanoClaw 提供了可移植的专业功能包（Skills）支持。技能是包含 SKILL.md 定义文件的目录，可以封装领域专业知识、工作流和资源，供 Agent 按需使用。

Skills 模块采用**三阶段渐进式披露模式**来最大化上下文使用效率：
1. **Prompt 阶段**: 技能名称和描述在每次运行开始时注入系统提示符
2. **Load 阶段**: 当任务与技能域匹配时，加载完整的 SKILL.md 内容
3. **Read 阶段**: 仅在需要时读取补充资源文件

## 技能目录结构

```
skills/
├── expense-report/
│   ├── SKILL.md              # 必需 - 技能定义
│   ├── scripts/
│   │   └── validate.py       # 可执行脚本
│   ├── references/
│   │   └── POLICY_FAQ.md    # 参考文档
│   └── assets/
│       └── template.md       # 模板文件
├── data-analysis/
│   ├── SKILL.md
│   └── scripts/
│       └── analyze.py
└── ...
```

## SKILL.md 格式

### 基本格式

```markdown
---
name: expense-report
description: File and validate employee expense reports according to company policy. Use when asked about expense submissions, reimbursement rules, or spending limits.
license: Apache-2.0
compatibility: Requires python3
metadata:
  author: contoso-finance
  version: "2.1"
allowed-tools: web_search calculator
---

# Expense Report Skill

This skill handles expense report processing...

## Usage

When a user asks about expense reimbursement:
1. Ask for the expense details
2. Validate against company policy
3. Process the submission
```

### 字段说明

| 字段 | 必填 | 描述 |
|------|------|------|
| `name` | 是 | 技能名称（仅小写字母、数字和连字符） |
| `description` | 是 | 技能作用及使用场景（包含关键词） |
| `license` | 否 | 许可证名称 |
| `compatibility` | 否 | 环境要求 |
| `metadata` | 否 | 元数据（author, version等） |
| `allowed-tools` | 否 | 技能可使用的工具列表 |

## 快速开始

### 1. 创建技能目录

```bash
mkdir skills/my-skill
```

### 2. 编写 SKILL.md

```markdown
---
name: my-skill
description: A sample skill for demonstration purposes.
---

# My Skill

This is a sample skill that demonstrates the skill format.

## Examples

- User asks: "Do something"
- Agent responds with: "Done!"
```

### 3. 加载和使用技能

```python
from nanoclaw.skills import SkillLoader, FileAgentSkillsProvider

# 加载技能目录
loader = SkillLoader("skills/")
skills = loader.load_all()

# 创建技能提供者
provider = FileAgentSkillsProvider(skill_path="skills/")

# 获取技能摘要（Prompt 阶段）
summaries = provider.get_skill_summaries()
```

## 使用示例

### 基本技能加载

```python
from nanoclaw.skills import SkillLoader, FileSkill, SkillParser

# 方式1: 使用 SkillLoader 加载技能目录
loader = SkillLoader("skills/")
skills = loader.load_all()

for skill in skills:
    print(f"技能: {skill.name}")
    print(f"描述: {skill.description}")
    print(f"内容: {skill.get_prompt()[:100]}...")

# 方式2: 加载单个技能
skill = loader.load_skill("expense-report")
print(skill.get_prompt())

# 方式3: 直接解析 SKILL.md
parser = SkillParser()
definition = parser.parse_file("skills/expense-report/SKILL.md")
print(f"技能名称: {definition.name}")
print(f"技能描述: {definition.description}")
```

### 使用 FileAgentSkillsProvider

```python
from nanoclaw.skills import FileAgentSkillsProvider, DisclosurePhase

# 创建技能提供者
provider = FileAgentSkillsProvider(skill_path="skills/")

# Prompt 阶段：获取所有技能摘要（用于系统提示）
summaries = provider.get_skill_summaries()
for summary in summaries:
    print(f"- {summary.name}: {summary.description}")

# Load 阶段：加载完整技能内容
skill_content = provider.load_skill("expense-report")
print(skill_content)

# Read 阶段：读取技能资源
resource = provider.read_skill_resource(
    skill_name="expense-report",
    resource_path="references/POLICY_FAQ.md"
)
print(resource)
```

### 技能搜索

```python
from nanoclaw.skills import SkillLoader

loader = SkillLoader("skills/")

# 按标签搜索
expense_skills = loader.search_by_tag("expense")

# 按类别搜索
finance_skills = loader.search_by_category("finance")

# 搜索技能
results = loader.search("expense")
for skill in results:
    print(f"找到: {skill.name}")
```

### 自定义技能类

```python
from nanoclaw.skills import Skill, SkillMetadata

class CustomSkill(Skill):
    def __init__(self):
        metadata = SkillMetadata(
            name="custom-skill",
            description="A custom skill implementation",
            category="custom",
            tags=["custom", "example"],
            author="Developer",
            version="1.0.0"
        )
        super().__init__(metadata)
    
    def load(self) -> str:
        return """# Custom Skill

This skill provides custom functionality.
"""
    
    def execute(self, **kwargs):
        return {"result": "Custom skill executed", "params": kwargs}

# 使用自定义技能
skill = CustomSkill()
prompt = skill.get_prompt()
result = skill.execute(param1="value1")
```

## 渐进式披露示例

```python
from nanoclaw.skills import FileAgentSkillsProvider, DisclosurePhase

provider = FileAgentSkillsProvider(skill_path="skills/")

# ===== 第1阶段: Prompt =====
# 在 Agent 初始化时调用，返回技能摘要列表
# 这些信息会注入到系统提示符中
summaries = provider.get_skill_summaries()
# 输出: [SkillSummary(name='expense-report', description='...'), ...]

# ===== 第2阶段: Load =====
# 当 Agent 任务与技能域匹配时调用
# 返回完整的 SKILL.md 内容
skill_content = provider.load_skill("expense-report")
# 输出: "# Expense Report Skill\n\nThis skill handles..."

# ===== 第3阶段: Read =====
# 当 Agent 需要特定资源时调用
# 返回资源文件内容
policy = provider.read_skill_resource(
    skill_name="expense-report",
    resource_path="references/POLICY_FAQ.md"
)
# 输出: "# FAQ\n\nQ: What expenses are covered?\nA: ..."
```

## 与 Agent 框架集成

```python
from nanoclaw.skills import FileAgentSkillsProvider

# 创建技能提供者
skills_provider = FileAgentSkillsProvider(
    skill_path="skills/"
)

# 假设有一个 Agent 类
# 创建 Agent 时传入技能提供者
agent = Agent(
    name="assistant",
    instructions="You are a helpful assistant.",
    skills_provider=skills_provider
)

# Agent 运行时，会自动：
# 1. 在 Prompt 阶段看到可用技能列表
# 2. 在需要时加载匹配的技能内容
# 3. 在需要时读取技能资源
response = agent.run("Can you help me with expense reimbursement?")
```

## 技能验证

```python
from nanoclaw.skills import SkillLoader, ValidationError

loader = SkillLoader("skills/")

try:
    # 验证所有技能
    results = loader.validate_all()
    
    for result in results:
        if result.is_valid:
            print(f"✓ {result.skill_name} 验证通过")
        else:
            print(f"✗ {result.skill_name} 验证失败:")
            for error in result.errors:
                print(f"  - {error}")
                
except ValidationError as e:
    print(f"验证错误: {e}")
```

## 常见用法

### 创建报销技能

```python
# skills/expense-report/SKILL.md
---
name: expense-report
description: Process and validate employee expense reports. Use when asked about expense submissions, reimbursement rules, or spending limits.
metadata:
  author: finance-team
  version: "1.0"
---

# Expense Report Processing Skill

This skill helps process expense reports according to company policy.

## Validation Rules

- Receipts required for expenses over $50
- Maximum daily meal allowance: $75
- Travel must be pre-approved

## Common Questions

- "How do I submit an expense?" -> Provide submission process
- "What's covered?" -> List covered expense types
- "Why was it rejected?" -> Explain rejection reasons
```

### 创建数据分析技能

```python
# skills/data-analysis/SKILL.md
---
name: data-analysis
description: Analyze data and generate insights. Use when asked to analyze data, create charts, or generate reports.
metadata:
  author: data-team
  version: "2.0"
allowed-tools: code_interpreter file_search
---

# Data Analysis Skill

This skill provides data analysis capabilities.

## Capabilities

- Statistical analysis
- Data visualization
- Report generation

## Usage

1. Load the data file
2. Perform analysis
3. Generate visualizations
4. Create summary report
```

## 最佳实践

1. **保持 SKILL.md 简洁**: 详细内容移到 references/ 目录
2. **使用描述性名称**: name 字段使用小写字母和连字符
3. **编写清晰描述**: description 应包含关键词帮助 Agent 匹配
4. **组织资源文件**: scripts/、references/、assets/ 分类存放
5. **版本控制**: 在 metadata 中记录版本信息

## 相关文档

- [Tools 模块使用指南](./TOOLS.md)
- [Agent 集成](./AGUI_INTEGRATION.md)
- [Microsoft Agent Framework Skills](https://learn.microsoft.com/zh-cn/agent-framework/agents/skills)
