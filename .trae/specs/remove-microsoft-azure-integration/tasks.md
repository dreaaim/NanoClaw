# 移除 Microsoft/Azure 服务集成 - 任务清单

## 任务列表

- [x] Task 1: 移除 nanoclaw/agui/server_with_state.py 中的 Azure 代码
  - [x] 移除 AzureOpenAIChatClient 导入
  - [x] 移除 AzureCliCredential 导入
  - [x] 移除 Azure 客户端创建逻辑
  - [x] 保留或调整通用客户端逻辑

- [x] Task 2: 从 setup.py 移除 azure-identity 依赖
  - [x] 编辑 setup.py 移除 "azure-identity" 条目

- [x] Task 3: 从 nanoclaw.egg-info/requires.txt 移除 azure-identity
  - [x] 编辑 requires.txt 移除 azure-identity 条目

- [x] Task 4: 清理 config_example.yaml 中的 Azure 配置（可选）
  - [x] 移除 azure_openai 配置节
  - [x] 移除 azure_identity 配置节

- [x] Task 5: 验证清理结果
  - [x] 使用 Grep 搜索确认无 azure/microsoft 关键词

## 任务依赖
- Task 2, Task 3 可以在 Task 1 之后并行执行
- Task 4 可选，可以在其他任务完成后执行
- Task 5 必须在所有其他任务完成后执行

## 额外说明
文档中的 Azure 引用（如 docs/ 目录下的文档）属于可选清理范围，已保留。
