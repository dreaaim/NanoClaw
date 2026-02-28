# NanoClaw - Docker 沙箱集成规范

## Why
NanoClaw 需要实现安全的代码执行环境。根据 DESIGN.md 和 TODO.md 的规划，沙箱模块是核心安全组件，用于隔离 Agent 的代码执行，防止恶意代码影响宿主系统。Docker 是最成熟的容器化隔离方案。

## What Changes
- 实现 Docker 沙箱架构，支持隔离的代码执行环境
- 实现容器生命周期管理（创建、销毁、监控）
- 实现网络隔离机制，限制容器网络访问
- 实现文件系统隔离，限制文件系统访问
- 实现资源限制策略（CPU、内存、磁盘、运行时间）
- 实现容器状态监控和日志收集

## Impact
- Affected specs: agent-tool-integration（代码解释器依赖此规范）
- Affected code: 新增 `nanoclaw/sandbox/` 模块目录

## ADDED Requirements

### Requirement: Docker 沙箱架构
系统 SHALL 提供基于 Docker 的沙箱架构，为 Agent 提供安全的代码执行环境。

#### Scenario: 沙箱初始化
- **WHEN** 系统启动时
- **THEN** 沙箱模块初始化 Docker 客户端连接，准备容器管理

#### Scenario: 创建沙箱会话
- **WHEN** Agent 请求创建新的沙箱会话时
- **THEN** 系统创建新的隔离容器，返回会话 ID 和访问接口

#### Scenario: 销毁沙箱会话
- **WHEN** 会话完成或超时时
- **THEN** 系统销毁对应容器，清理所有资源

### Requirement: 容器生命周期管理
系统 SHALL 实现完整的容器生命周期管理功能。

#### Scenario: 容器创建
- **WHEN** 请求创建沙箱容器时
- **THEN** 系统根据配置创建指定镜像的容器，设置资源限制和网络策略

#### Scenario: 容器启动
- **WHEN** 请求启动容器时
- **THEN** 系统启动容器并等待服务就绪

#### Scenario: 容器停止
- **WHEN** 请求停止容器时
- **THEN** 系统优雅停止容器，等待进程退出

#### Scenario: 容器销毁
- **WHEN** 请求销毁容器时
- **THEN** 系统强制停止并删除容器，释放资源

### Requirement: 网络隔离
系统 SHALL 实现网络隔离机制，确保沙箱容器无法访问未授权的网络资源。

#### Scenario: 完全隔离网络
- **WHEN** 配置网络隔离时
- **THEN** 容器无网络访问权限，无法连接外部服务

#### Scenario: 允许特定网络
- **WHEN** 配置允许的域名/IP 时
- **THEN** 容器仅能访问白名单中的网络资源

### Requirement: 文件系统隔离
系统 SHALL 实现文件系统隔离，限制容器对宿主文件系统的访问。

#### Scenario: 只读挂载
- **WHEN** 配置只读挂载点时
- **THEN** 容器只能读取指定的目录，无法写入

#### Scenario: 临时工作目录
- **WHEN** 创建沙箱会话时
- **THEN** 系统为每个会话创建临时工作目录，会话结束后自动清理

### Requirement: 资源限制
系统 SHALL 实现资源限制策略，防止沙箱消耗过多宿主资源。

#### Scenario: 内存限制
- **WHEN** 配置内存限制时
- **THEN** 容器内存使用超过限制将被终止

#### Scenario: CPU 限制
- **WHEN** 配置 CPU 限制时
- **THEN** 容器 CPU 使用被限制在指定比例

#### Scenario: 运行时间限制
- **WHEN** 配置超时时间时
- **THEN** 容器运行超过时间限制将被强制终止

#### Scenario: 磁盘空间限制
- **WHEN** 配置磁盘限制时
- **THEN** 容器写入超过限制将失败

### Requirement: 容器监控
系统 SHALL 实现容器监控功能，实时追踪容器状态。

#### Scenario: 状态查询
- **WHEN** 查询容器状态时
- **THEN** 系统返回容器当前状态（运行/停止/异常）

#### Scenario: 资源监控
- **WHEN** 监控容器资源时
- **THEN** 系统返回容器的 CPU、内存、网络使用情况

#### Scenario: 日志收集
- **WHEN** 获取容器日志时
- **THEN** 系统返回容器的标准输出和标准错误

### Requirement: 安全策略
系统 SHALL 实现安全策略，确保沙箱的安全性。

#### Scenario: 特权模式禁用
- **WHEN** 创建容器时
- **THEN** 容器默认禁用特权模式，禁止挂载宿主敏感目录

#### Scenario: 能力限制
- **WHEN** 创建容器时
- **THEN** 容器默认移除所有 Linux 能力，仅保留必要能力

## MODIFIED Requirements
无

## REMOVED Requirements
无

## Technical Design

### 模块结构
```
nanoclaw/
├── sandbox/
│   ├── __init__.py
│   ├── config.py              # 沙箱配置
│   ├── client.py              # Docker 客户端封装
│   ├── container.py           # 容器管理
│   ├── session.py             # 会话管理
│   ├── network.py             # 网络隔离
│   ├── filesystem.py          # 文件系统隔离
│   ├── resource.py            # 资源限制
│   ├── monitor.py             # 容器监控
│   └── security.py            # 安全策略
└── main.py                     # 主入口
```

### 配置文件结构
```yaml
sandbox:
  enabled: true
  docker:
    host: "unix:///var/run/docker.sock"
    image: "python:3.10-slim"
    network_mode: "none"  # none, bridge, host
  resources:
    memory_limit: "512m"
    cpu_limit: 0.5
    timeout: 300  # seconds
    disk_limit: "1g"
  filesystem:
    readonly_paths:
      - "/usr"
      - "/lib"
    writable_paths:
      - "/tmp/workspace"
  network:
    allowed_hosts: []  # 白名单域名
    blocked_ports: []
```

### 容器生命周期
1. **Create**: 根据配置创建容器
2. **Start**: 启动容器服务
3. **Execute**: 执行用户代码
4. **Monitor**: 监控执行状态
5. **Stop**: 停止容器
6. **Remove**: 清理容器和资源
