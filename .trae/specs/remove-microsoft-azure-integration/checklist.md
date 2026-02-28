# 移除 Microsoft/Azure 服务集成 - 验证清单

## 代码清理验证

- [x] 1. nanoclaw/agui/server_with_state.py 中的 Azure 代码已移除
  - [x] 1.1 确认无 `from agent_framework.azure import` 导入
  - [x] 1.2 确认无 `from azure.identity import` 导入
  - [x] 1.3 确认无 `AZURE_OPENAI_ENDPOINT` 环境变量使用
  - [x] 1.4 确认无 `AZURE_OPENAI_DEPLOYMENT_NAME` 环境变量使用

## 依赖清理验证

- [x] 2. setup.py 依赖已清理
  - [x] 2.1 确认无 `azure-identity` 依赖

- [x] 3. nanoclaw.egg-info/requires.txt 已清理
  - [x] 3.1 确认无 `azure-identity` 依赖

## 配置清理验证

- [x] 4. config_example.yaml Azure 配置已清理
  - [x] 4.1 确认无 `azure_openai` 配置节
  - [x] 4.2 确认无 `azure_identity` 配置节

## 全局搜索验证

- [x] 5. nanoclaw/ 目录下无 Azure 关键词
  - [x] 5.1 nanoclaw/ 目录下无 azure 相关代码
  - [x] 5.2 仅文档中保留 azure 引用（可选范围）
