# 移除 Microsoft/Azure 服务集成 Spec

## Why
项目中被发现包含 Microsoft/Azure 相关的代码和配置，包括：
- `nanoclaw/agui/server_with_state.py` 中使用 Azure OpenAI 客户端
- `setup.py` 和依赖文件中包含 `azure-identity` 包
- `config_example.yaml` 中包含 Azure 配置
- 多个文档中包含 Azure 配置说明

这些集成应该被移除以简化项目依赖并避免混淆。

## What Changes
- 移除 `nanoclaw/agui/server_with_state.py` 中的 Azure 相关代码
- 从 `setup.py` 中移除 `azure-identity` 依赖
- 从 `config_example.yaml` 中移除 Azure 相关配置（可选）
- 清理相关文档中的 Azure 配置说明

## Impact
- Affected specs: `microsoft-agent-framework` (进一步清理)
- Affected code: 
  - `nanoclaw/agui/server_with_state.py`
  - `setup.py`
  - `config_example.yaml`
  - 多个文档文件

## ADDED Requirements
无

## MODIFIED Requirements
### Requirement: 项目依赖清理
移除所有 Microsoft/Azure 相关的依赖和配置。

#### Scenario: 移除 Azure 代码
- **WHEN** 移除 Azure 相关代码和配置
- **THEN** 项目不再包含任何 Azure/Microsoft 引用
- **Verification**: Grep 搜索确认无 azure/microsoft 关键词

## REMOVED Requirements
无

## 移除清单

### 代码移除
1. `nanoclaw/agui/server_with_state.py`:
   - 移除 `from agent_framework.azure import AzureOpenAIChatClient`
   - 移除 `from azure.identity import AzureCliCredential`
   - 移除 Azure 客户端创建逻辑
   - 保留通用 OpenAI 客户端逻辑

### 依赖移除
2. `setup.py`:
   - 移除 `"azure-identity"` 依赖

3. `nanoclaw.egg-info/requires.txt`:
   - 移除 `azure-identity` 条目

### 配置移除（可选）
4. `config_example.yaml`:
   - 移除 `azure_openai` 配置节
   - 移除 `azure_identity` 配置节
   - 更新 provider 相关注释
