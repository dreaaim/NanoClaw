# NanoClaw - Agent Tool 模块集成规范

## Why
NanoClaw 需要实现 Agent Tool 模块，为 Agent 系统提供扩展能力。根据 DESIGN.md 和 TODO.md 的规划，需要集成 Microsoft Agent Framework 的 Tools 和 Skills 功能，使 Agent 能够与外部系统交互、执行代码、搜索数据，并支持可重用的技能包。

## What Changes
- 实现统一的工具（Tool）接口和注册发现机制
- 集成函数工具（Function Tool）支持自定义代码调用
- 集成代码解释器（Code Interpreter）支持沙盒环境执行代码
- 集成文件搜索（File Search）支持搜索上传的文件
- 集成 Web 搜索（Web Search）支持 Web 信息查询
- 集成 MCP 工具（托管和本地 MCP）支持外部工具协议
- 实现技能（Skill）系统支持可移植的专业功能包
- 实现内置工具（如 exec 命令执行 shell 命令）
- 支持自定义工具扩展

## Impact
- Affected specs: microsoft-agent-framework（依赖此规范实现 Tool/Skill 集成）
- Affected code: 新增 `nanoclaw/tools/` 和 `nanoclaw/skills/` 模块目录

## ADDED Requirements

### Requirement: 统一工具接口
系统 SHALL 提供统一的工具接口 `BaseTool`，所有工具类型必须实现此接口。

#### Scenario: 工具注册
- **WHEN** 用户调用工具注册 API
- **THEN** 工具被添加到系统注册表中，可被 Agent 发现和使用

#### Scenario: 工具执行
- **WHEN** Agent 调用工具
- **THEN** 工具执行器根据工具类型调用对应的执行逻辑并返回结果

### Requirement: 函数工具（Function Tool）
系统 SHALL 支持函数工具，允许 Agent 调用自定义代码函数。

#### Scenario: 函数定义
- **WHEN** 用户定义一个带有 `@tool` 装饰器的 Python 函数
- **THEN** 系统自动生成工具定义（名称、描述、参数模式）

#### Scenario: 函数调用
- **WHEN** Agent 决定调用函数工具时
- **THEN** 系统执行对应的 Python 函数并返回结果

### Requirement: 代码解释器（Code Interpreter）
系统 SHALL 支持代码解释器，允许 Agent 在沙盒环境中执行代码。

#### Scenario: 代码执行
- **WHEN** Agent 请求执行代码（如 Python 代码）
- **THEN** 代码在隔离的沙盒环境中执行，结果返回给 Agent

### Requirement: 文件搜索（File Search）
系统 SHALL 支持文件搜索，允许 Agent 搜索已上传的文件内容。

#### Scenario: 搜索文件
- **WHEN** Agent 请求搜索文件内容
- **THEN** 系统在已索引的文件中搜索并返回匹配结果

### Requirement: Web 搜索
系统 SHALL 支持 Web 搜索，允许 Agent 在互联网上搜索信息。

#### Scenario: Web 查询
- **WHEN** Agent 请求 Web 搜索
- **THEN** 系统调用搜索 API 返回相关结果

### Requirement: MCP 工具
系统 SHALL 支持 MCP（Model Context Protocol）工具，包括托管 MCP 和本地 MCP。

#### Scenario: 托管 MCP 配置
- **WHEN** 用户配置托管 MCP 工具
- **THEN** 系统通过 Microsoft Foundry 连接托管 MCP 工具

#### Scenario: 本地 MCP 连接
- **WHEN** 用户配置本地 MCP 服务器
- **THEN** 系统连接到本地 MCP 服务器并发现可用工具

### Requirement: 技能系统（Skills）
系统 SHALL 支持技能（Skills）功能，提供可移植的专业功能包。

#### Scenario: 技能发现
- **WHEN** 系统启动时扫描技能目录
- **THEN** 所有有效的技能被自动发现并注册

#### Scenario: 技能加载
- **WHEN** Agent 任务与技能域匹配时
- **THEN** 系统自动加载技能的 SKILL.md 内容

#### Scenario: 技能资源读取
- **WHEN** Agent 需要技能中的补充资源时
- **THEN** 系统按需读取技能目录中的资源文件

#### Scenario: 技能执行
- **WHEN** Agent 调用技能中的脚本时
- **THEN** 系统执行对应的脚本并返回结果

### Requirement: 内置工具
系统 SHALL 提供内置工具，如 exec 命令执行 shell 命令。

#### Scenario: Shell 命令执行
- **WHEN** Agent 请求执行 shell 命令
- **THEN** 命令在受控的沙盒环境中执行，结果返回给 Agent

### Requirement: 自定义工具扩展
系统 SHALL 支持自定义工具扩展，允许用户开发新的工具类型。

#### Scenario: 自定义工具注册
- **WHEN** 用户实现自定义工具类并注册
- **THEN** 自定义工具可被 Agent 发现和使用

## MODIFIED Requirements

### Requirement: Microsoft Agent Framework 集成
扩展现有 microsoft-agent-framework 规范，增加 Tool 和 Skill 集成支持。

#### Scenario: 工具供给
- **WHEN** 创建 Agent 时
- **THEN** 可以将工具列表传递给 Agent

#### Scenario: 技能供给
- **WHEN** 创建 Agent 时
- **THEN** 可以将技能提供者（Skills Provider）添加到 Agent 上下文

## REMOVED Requirements
无

## Technical Design

### 模块结构
```
nanoclaw/
├── tools/
│   ├── __init__.py
│   ├── base.py              # 基础工具接口
│   ├── registry.py          # 工具注册与发现
│   ├── function_tool.py     # 函数工具实现
│   ├── code_interpreter.py  # 代码解释器
│   ├── file_search.py       # 文件搜索
│   ├── web_search.py        # Web 搜索
│   ├── mcp_tool.py          # MCP 工具
│   ├── builtin_tools.py     # 内置工具
│   └── executor.py          # 工具执行器
├── skills/
│   ├── __init__.py
│   ├── base.py              # 技能基础类
│   ├── loader.py            # 技能加载器
│   ├── provider.py          # 技能提供者
│   └── parser.py            # SKILL.md 解析器
└── main.py                  # 主入口
```

### 技能目录结构
```
skills/
├── skill_name/
│   ├── SKILL.md             # 必需 - 技能定义
│   ├── scripts/             # 可选 - 可执行脚本
│   ├── references/         # 可选 - 参考文档
│   └── assets/              # 可选 - 静态资源
```

### 渐进式披露模式
技能系统采用三阶段加载模式：
1. **宣传（Prompt）**: 技能名称和描述在每次运行开始时注入系统提示符
2. **加载（Load）**: 当任务与技能域匹配时，加载完整的 SKILL.md
3. **读取（Read）**: 仅在需要时读取补充资源文件
