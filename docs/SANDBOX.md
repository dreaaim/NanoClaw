# Sandbox 模块使用文档

## 概述

Sandbox 模块是 NanoClaw 项目中的安全执行环境模块，基于 Docker 容器化技术为 Agent 提供隔离的代码执行环境。该模块实现了完整的容器生命周期管理、资源限制、网络隔离、文件系统隔离和安全策略，确保恶意代码无法影响宿主系统。

## 安装

确保已安装 Docker Python SDK：

```bash
pip install docker
```

## 基本使用

### 1. 初始化沙箱

```python
from nanoclaw.sandbox import Sandbox, SandboxConfig

# 使用默认配置创建沙箱
sandbox = Sandbox()

# 或使用自定义配置
config = SandboxConfig()
config.docker_image = "python:3.10-slim"
config.memory_limit = "512m"
config.timeout = 300
sandbox = Sandbox(config)
```

### 2. 从配置文件加载

```python
# 从 YAML 文件加载配置
config = SandboxConfig("sandbox_config.yaml")
sandbox = Sandbox(config)
```

### 3. 创建会话并执行代码

```python
# 创建沙箱会话
session = sandbox.create_session()

# 执行 Python 代码
result = session.execute("print('Hello from sandbox!')", language="python")
print(result["stdout"])  # Hello from sandbox!

# 执行 Bash 命令
result = session.execute("echo 'Hello World'", language="bash")
print(result["stdout"])  # Hello World
```

### 4. 获取会话状态

```python
# 获取会话状态信息
status = session.get_status()
print(status["state"])           # running
print(status["container_id"])   # 容器ID

# 获取资源使用统计
stats = session.get_stats()
print(stats["memory"]["percent"])  # 内存使用百分比

# 获取容器日志
logs = session.get_logs()
print(logs)
```

### 5. 销毁会话

```python
# 销毁会话，清理容器资源
session.destroy()

# 或通过沙箱销毁指定会话
sandbox.destroy_session(session.session_id)
```

## 配置文件

### YAML 配置示例

创建 `sandbox_config.yaml` 文件：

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
    timeout: 300
    disk_limit: "1g"
  filesystem:
    readonly_paths:
      - "/usr"
      - "/lib"
    writable_paths:
      - "/tmp/workspace"
  network:
    allowed_hosts: []
    blocked_ports: []
  security:
    enable_privileged_mode: false
    cap_drop: ["ALL"]
```

### 环境变量配置

也可以通过环境变量覆盖配置：

```bash
export SANDBOX_DOCKER_IMAGE="python:3.11-slim"
export SANDBOX_MEMORY_LIMIT="1g"
export SANDBOX_TIMEOUT=600
export SANDBOX_DOCKER_NETWORK="bridge"
```

可用环境变量：

| 环境变量 | 说明 | 默认值 |
|---------|------|--------|
| SANDBOX_ENABLED | 是否启用沙箱 | true |
| SANDBOX_DOCKER_HOST | Docker 主机地址 | unix:///var/run/docker.sock |
| SANDBOX_DOCKER_IMAGE | Docker 镜像 | python:3.10-slim |
| SANDBOX_DOCKER_NETWORK | 网络模式 | none |
| SANDBOX_MEMORY_LIMIT | 内存限制 | 512m |
| SANDBOX_CPU_LIMIT | CPU 限制 | 0.5 |
| SANDBOX_TIMEOUT | 超时时间(秒) | 300 |
| SANDBOX_DISK_LIMIT | 磁盘限制 | 1g |

## 高级功能

### 1. 会话超时管理

```python
# 创建带自定义超时的会话
session = sandbox.create_session(timeout=60)  # 60秒超时

# 启动自动清理任务
sandbox.start_cleanup_task(interval=30)  # 每30秒检查一次

# 停止自动清理
sandbox.stop_cleanup_task()

# 手动清理超时会话
cleaned = sandbox.cleanup_timeout_sessions()
print(f"清理了 {cleaned} 个超时会话")
```

### 2. 批量会话管理

```python
# 列出所有会话
sessions = sandbox.list_sessions()
for s in sessions:
    print(f"Session: {s['session_id']}, State: {s['state']}")

# 获取活跃会话
active = sandbox.get_active_sessions()
print(f"活跃会话数: {len(active)}")

# 清理所有会话
sandbox.cleanup_all()
```

### 3. 自定义容器配置

```python
from nanoclaw.sandbox import SandboxConfig, ContainerManager
from nanoclaw.sandbox.docker import DockerManager

# 创建自定义配置
config = SandboxConfig()
config.docker_image = "python:3.11-slim"
config.memory_limit = "1g"
config.cpu_limit = 1.0
config.docker_network_mode = "bridge"

# 使用自定义配置
docker_manager = DockerManager(config)
container_id = docker_manager.create_container(
    image="python:3.11-slim",
    memory_limit="1g",
    cpu_limit=1.0,
    volumes={"/host/path": {"bind": "/container/path", "mode": "ro"}}
)
```

### 4. 网络隔离配置

```python
from nanoclaw.sandbox import NetworkIsolation

# 创建网络隔离配置
network = NetworkIsolation(
    mode="none",  # 完全隔离
    allowed_hosts=["api.example.com", "10.0.0.1"],
    blocked_ports=[22, 3389]
)

# 应用到容器
container_id = container_manager.create(
    network_mode=network.mode
)
```

### 5. 文件系统隔离

```python
from nanoclaw.sandbox import FilesystemIsolation

# 创建文件系统隔离配置
fs = FilesystemIsolation(
    readonly_paths=["/usr", "/lib", "/opt"],
    writable_paths=["/tmp/workspace", "/tmp/sandbox"]
)

# 创建临时工作目录
workspace = fs.create_workspace("/tmp/nanoclaw")
print(f"工作目录: {workspace}")
```

### 6. 容器监控

```python
from nanoclaw.sandbox import ContainerMonitor, ResourceMonitor

# 创建监控器
monitor = ContainerMonitor()

# 监听容器事件
container_id = session.container_id
events = monitor.listen_events(container_id, duration=10)
for event in events:
    print(event)

# 使用资源监控
resource_monitor = ResourceMonitor()
stats_history = resource_monitor.get_stats_history(container_id)
print(stats_history)
```

## 示例代码

### 完整示例

```python
from nanoclaw.sandbox import Sandbox, SandboxConfig

# 示例 1: 使用默认配置
print("=== 示例 1: 使用默认配置 ===")
sandbox = Sandbox()
session = sandbox.create_session()
result = session.execute("print('Hello NanoClaw Sandbox!')")
print(result["stdout"])
session.destroy()

# 示例 2: 使用自定义配置
print("\n=== 示例 2: 使用自定义配置 ===")
config = SandboxConfig()
config.docker_image = "python:3.11-slim"
config.memory_limit = "256m"
config.timeout = 60

sandbox2 = Sandbox(config)
session2 = sandbox2.create_session()
result2 = session2.execute("import sys; print(sys.version)", language="python")
print(result2["stdout"])
session2.destroy()

# 示例 3: 批量执行
print("\n=== 示例 3: 批量执行 ===")
sandbox3 = Sandbox()
session3 = sandbox3.create_session()

# 执行多条命令
commands = [
    ("print('Command 1')", "python"),
    ("echo 'Command 2'", "bash"),
    ("ls -la", "bash"),
]

for code, lang in commands:
    result = session3.execute(code, language=lang)
    print(f"[{lang}] {result['stdout']}")

session3.destroy()

# 示例 4: 会话管理
print("\n=== 示例 4: 会话管理 ===")
sandbox4 = Sandbox()

# 创建多个会话
sessions = []
for i in range(3):
    s = sandbox4.create_session()
    sessions.append(s)
    print(f"创建会话: {s.session_id}")

# 列出所有会话
all_sessions = sandbox4.list_sessions()
print(f"总会话数: {len(all_sessions)}")

# 清理所有会话
sandbox4.cleanup_all()
print("已清理所有会话")

# 示例 5: 错误处理
print("\n=== 示例 5: 错误处理 ===")
sandbox5 = Sandbox()
session5 = sandbox5.create_session()

# 执行会出错的代码
result = session5.execute("raise Exception('Test error')", language="python")
print(f"成功: {result['success']}")
print(f"错误: {result['stderr']}")

session5.destroy()

# 示例 6: 资源监控
print("\n=== 示例 6: 资源监控 ===")
sandbox6 = Sandbox()
session6 = sandbox6.create_session()

# 执行一些代码
session6.execute("sum(range(1000000))", language="python")

# 获取状态
status = session6.get_status()
print(f"会话状态: {status['state']}")
print(f"执行次数: {status['execution_count']}")

# 获取资源统计
stats = session6.get_stats()
if "memory" in stats:
    print(f"内存使用: {stats['memory']['percent']:.2f}%")

# 获取日志
logs = session6.get_logs(tail=10)
print(f"日志: {logs[:100]}...")

session6.destroy()
```

### 与 Agent Tool 集成示例

```python
from nanoclaw.sandbox import Sandbox
from nanoclaw.tools import tool

class CodeInterpreter:
    def __init__(self):
        self.sandbox = Sandbox()
        self.sessions = {}
    
    def execute_code(self, code: str, session_id: str = None) -> dict:
        if session_id is None:
            session = self.sandbox.create_session()
            self.sessions[session.session_id] = session
        else:
            session = self.sessions.get(session_id)
            if session is None:
                session = self.sandbox.create_session()
                self.sessions[session.session_id] = session
        
        result = session.execute(code, language="python")
        
        if session_id is None:
            session.destroy()
            del self.sessions[session.session_id]
        
        return result

# 使用
interpreter = CodeInterpreter()
result = interpreter.execute_code("print(1 + 1)")
print(result["stdout"])  # 2
```

## 安全注意事项

1. **网络隔离**: 默认使用 `network_mode: none`，确保容器无法访问外部网络
2. **资源限制**: 务必设置合理的内存和 CPU 限制，防止资源耗尽
3. **超时设置**: 为长时间运行的代码设置超时，防止无限等待
4. **会话清理**: 及时销毁不再使用的会话，释放容器资源
5. **特权模式**: 生产环境切勿启用 `enable_privileged_mode`

## 故障排除

### 常见错误

1. **Docker 未运行**: 确保 Docker 服务已启动
2. **权限不足**: 确保当前用户有权限访问 Docker socket
3. **镜像拉取失败**: 检查网络连接，或预先手动拉取镜像
4. **容器启动失败**: 检查资源限制是否合理

### 调试建议

1. 检查 Docker 日志: `docker logs <container_id>`
2. 使用 `session.get_logs()` 查看容器输出
3. 使用 `session.get_stats()` 监控资源使用
4. 使用 `session.get_status()` 查看详细状态
