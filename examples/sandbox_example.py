"""
NanoClaw Sandbox 模块完整示例

此文件展示如何使用 Sandbox 模块在隔离的 Docker 容器中执行代码。
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nanoclaw.sandbox import (
    Sandbox,
    SandboxConfig,
    SandboxSession,
    SessionState,
    NetworkIsolation,
    FilesystemIsolation,
    ContainerMonitor,
    ResourceMonitor,
    MonitorEventType,
)
from nanoclaw.sandbox.docker import DockerManager, ContainerManager


def example_basic_usage():
    """示例 1: 基本使用"""
    print("=" * 50)
    print("示例 1: 基本使用")
    print("=" * 50)
    
    sandbox = Sandbox()
    session = sandbox.create_session()
    
    print(f"会话 ID: {session.session_id}")
    print(f"容器 ID: {session.container_id}")
    
    result = session.execute("print('Hello from NanoClaw Sandbox!')", language="python")
    print(f"执行成功: {result['success']}")
    print(f"输出: {result['stdout']}")
    
    session.destroy()
    print()


def example_custom_config():
    """示例 2: 自定义配置"""
    print("=" * 50)
    print("示例 2: 自定义配置")
    print("=" * 50)
    
    config = SandboxConfig()
    config.docker_image = "python:3.11-slim"
    config.memory_limit = "256m"
    config.cpu_limit = 0.25
    config.timeout = 60
    config.docker_network_mode = "none"
    
    sandbox = Sandbox(config)
    session = sandbox.create_session()
    
    result = session.execute("import sys; print(sys.version)", language="python")
    print(f"Python 版本: {result['stdout'].strip()}")
    
    session.destroy()
    print()


def example_yaml_config():
    """示例 3: 从 YAML 文件加载配置"""
    print("=" * 50)
    print("示例 3: 从 YAML 文件加载配置")
    print("=" * 50)
    
    yaml_content = """
sandbox:
  enabled: true
  docker:
    host: "unix:///var/run/docker.sock"
    image: "python:3.10-slim"
    network_mode: "none"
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
"""
    config_path = "/tmp/sandbox_config.yaml"
    with open(config_path, "w") as f:
        f.write(yaml_content)
    
    config = SandboxConfig(config_path)
    sandbox = Sandbox(config)
    
    print(f"Docker 镜像: {config.docker_image}")
    print(f"内存限制: {config.memory_limit}")
    print(f"超时时间: {config.timeout}秒")
    
    session = sandbox.create_session()
    result = session.execute("print('Config loaded successfully!')")
    print(f"输出: {result['stdout'].strip()}")
    
    session.destroy()
    os.remove(config_path)
    print()


def example_multiple_commands():
    """示例 4: 执行多条命令"""
    print("=" * 50)
    print("示例 4: 执行多条命令")
    print("=" * 50)
    
    sandbox = Sandbox()
    session = sandbox.create_session()
    
    commands = [
        ("print('First command')", "python"),
        ("print('Second command')", "python"),
        ("echo 'Shell command'", "bash"),
        ("ls -la /tmp", "bash"),
    ]
    
    for code, lang in commands:
        result = session.execute(code, language=lang)
        print(f"[{lang}] {result['stdout'].strip()}")
    
    session.destroy()
    print()


def example_batch_sessions():
    """示例 5: 批量会话管理"""
    print("=" * 50)
    print("示例 5: 批量会话管理")
    print("=" * 50)
    
    sandbox = Sandbox()
    
    session_ids = []
    for i in range(3):
        session = sandbox.create_session()
        session_ids.append(session.session_id)
        result = session.execute(f"print('Session {i+1} started')")
        print(f"会话 {i+1}: {result['stdout'].strip()}")
    
    print(f"\n创建了 {len(session_ids)} 个会话")
    
    all_sessions = sandbox.list_sessions()
    print(f"当前会话数: {len(all_sessions)}")
    
    active = sandbox.get_active_sessions()
    print(f"活跃会话数: {len(active)}")
    
    sandbox.cleanup_all()
    print("已清理所有会话")
    print()


def example_error_handling():
    """示例 6: 错误处理"""
    print("=" * 50)
    print("示例 6: 错误处理")
    print("=" * 50)
    
    sandbox = Sandbox()
    session = sandbox.create_session()
    
    result = session.execute("raise Exception('This is a test error')", language="python")
    print(f"执行成功: {result['success']}")
    print(f"退出码: {result['exit_code']}")
    print(f"错误输出: {result['stderr']}")
    
    status = session.get_status()
    print(f"会话状态: {status['state']}")
    print(f"错误计数: {status['error_count']}")
    
    session.destroy()
    print()


def example_monitoring():
    """示例 7: 资源监控"""
    print("=" * 50)
    print("示例 7: 资源监控")
    print("=" * 50)
    
    sandbox = Sandbox()
    session = sandbox.create_session()
    
    session.execute("sum(range(10000000))", language="python")
    
    status = session.get_status()
    print(f"会话状态: {status['state']}")
    print(f"容器状态: {status['docker_status']}")
    print(f"执行次数: {status['execution_count']}")
    print(f"最后活动时间: {status['last_activity']}")
    
    stats = session.get_stats()
    if "memory" in stats:
        mem = stats["memory"]
        print(f"内存使用: {mem['usage']} / {mem['limit']} ({mem['percent']:.2f}%)")
    if "cpu" in stats:
        cpu = stats["cpu"]
        print(f"CPU 使用: {cpu['usage']} ({cpu['num_cpus']} 核心)")
    
    logs = session.get_logs(tail=5)
    print(f"最近日志: {logs[:200]}...")
    
    session.destroy()
    print()


def example_session_timeout():
    """示例 8: 会话超时管理"""
    print("=" * 50)
    print("示例 8: 会话超时管理")
    print("=" * 50)
    
    config = SandboxConfig()
    config.timeout = 2
    
    sandbox = Sandbox(config)
    session = sandbox.create_session()
    
    print(f"会话超时时间: {session.timeout}秒")
    
    session.execute("print('First execution')", language="python")
    print("执行完成，等待超时...")
    
    import time
    time.sleep(3)
    
    is_timeout = session.is_timeout()
    print(f"是否超时: {is_timeout}")
    
    if is_timeout:
        status = session.get_status()
        print(f"超时后状态: {status['state']}")
    
    sandbox.cleanup_all()
    print()


def example_auto_cleanup():
    """示例 9: 自动清理任务"""
    print("=" * 50)
    print("示例 9: 自动清理任务")
    print("=" * 50)
    
    config = SandboxConfig()
    config.timeout = 1
    
    sandbox = Sandbox(config)
    
    session1 = sandbox.create_session()
    session2 = sandbox.create_session()
    
    print(f"初始会话数: {len(sandbox.list_sessions())}")
    
    import time
    time.sleep(2)
    
    sandbox.start_cleanup_task(interval=1)
    time.sleep(2)
    
    cleaned = sandbox.cleanup_timeout_sessions()
    print(f"清理的超时会话数: {cleaned}")
    print(f"清理后会话数: {len(sandbox.list_sessions())}")
    
    sandbox.stop_cleanup_task()
    sandbox.cleanup_all()
    print()


def example_docker_manager():
    """示例 10: 直接使用 Docker 管理器"""
    print("=" * 50)
    print("示例 10: 直接使用 Docker 管理器")
    print("=" * 50)
    
    config = SandboxConfig()
    docker_manager = DockerManager(config)
    container_manager = ContainerManager(config)
    
    container_id = container_manager.create(
        name="example-container",
        image=config.docker_image,
        memory_limit=config.memory_limit,
        cpu_limit=config.cpu_limit,
        network_mode=config.docker_network_mode,
    )
    print(f"创建容器: {container_id}")
    
    started = container_manager.start(container_id, wait=True)
    print(f"容器启动: {started}")
    
    result = container_manager.execute(
        container_id,
        ["python3", "-c", "print('Direct execution!')"]
    )
    print(f"执行结果: {result['stdout'].strip()}")
    
    status = container_manager.get_status(container_id)
    print(f"容器状态: {status}")
    
    container_manager.destroy(container_id)
    print("容器已销毁")
    print()


def example_network_isolation():
    """示例 11: 网络隔离配置"""
    print("=" * 50)
    print("示例 11: 网络隔离配置")
    print("=" * 50)
    
    network = NetworkIsolation(
        mode="none",
        allowed_hosts=["api.example.com"],
        blocked_ports=[22, 3389]
    )
    
    print(f"网络模式: {network.mode}")
    print(f"允许的主机: {network.allowed_hosts}")
    print(f"阻止的端口: {network.blocked_ports}")
    
    config = SandboxConfig()
    config.docker_network_mode = network.mode
    config.allowed_hosts = network.allowed_hosts
    config.blocked_ports = network.blocked_ports
    
    sandbox = Sandbox(config)
    session = sandbox.create_session()
    
    result = session.execute(
        "import socket; socket.gethostbyname('google.com')",
        language="python"
    )
    print(f"网络请求结果: {'成功' if result['success'] else '失败'}")
    
    session.destroy()
    print()


def example_filesystem_isolation():
    """示例 12: 文件系统隔离"""
    print("=" * 50)
    print("示例 12: 文件系统隔离")
    print("=" * 50)
    
    fs = FilesystemIsolation(
        readonly_paths=["/usr", "/lib"],
        writable_paths=["/tmp/workspace"]
    )
    
    print(f"只读路径: {fs.readonly_paths}")
    print(f"可写路径: {fs.writable_paths}")
    
    workspace = fs.create_workspace("/tmp/nanoclaw")
    print(f"创建工作空间: {workspace}")
    
    fs.cleanup_workspace(workspace)
    print("已清理工作空间")
    print()


def example_with_config_file():
    """示例 13: 使用配置文件创建沙箱"""
    print("=" * 50)
    print("示例 13: 使用配置文件")
    print("=" * 50)
    
    yaml_content = """
sandbox:
  docker:
    image: "python:3.10-slim"
    network_mode: "none"
  resources:
    memory_limit: "512m"
    cpu_limit: 0.5
    timeout: 300
  security:
    enable_privileged_mode: false
    cap_drop: ["ALL"]
"""
    
    config_file = "/tmp/nanoclaw_sandbox.yaml"
    with open(config_file, "w") as f:
        f.write(yaml_content)
    
    config = SandboxConfig(config_file)
    sandbox = Sandbox(config)
    
    print(f"配置加载成功")
    print(f"  镜像: {config.docker_image}")
    print(f"  内存: {config.memory_limit}")
    print(f"  CPU: {config.cpu_limit}")
    print(f"  超时: {config.timeout}")
    print(f"  网络: {config.docker_network_mode}")
    print(f"  安全: 特权模式={config.enable_privileged_mode}, cap_drop={config.cap_drop}")
    
    session = sandbox.create_session()
    result = session.execute("print('Configuration works!')")
    print(f"输出: {result['stdout'].strip()}")
    
    session.destroy()
    os.remove(config_file)
    print()


def example_code_interpreter():
    """示例 14: 代码解释器封装"""
    print("=" * 50)
    print("示例 14: 代码解释器封装")
    print("=" * 50)
    
    class CodeInterpreter:
        def __init__(self):
            self.sandbox = Sandbox()
            self.sessions = {}
        
        def execute(self, code: str, session_id: str = None) -> dict:
            if session_id is None or session_id not in self.sessions:
                session = self.sandbox.create_session()
                self.sessions[session.session_id] = session
                session_id = session.session_id
            else:
                session = self.sessions[session_id]
            
            return {
                "session_id": session_id,
                "result": session.execute(code, language="python")
            }
        
        def close(self, session_id: str = None):
            if session_id and session_id in self.sessions:
                self.sessions[session_id].destroy()
                del self.sessions[session_id]
            elif session_id is None:
                for session in self.sessions.values():
                    session.destroy()
                self.sessions.clear()
    
    interpreter = CodeInterpreter()
    
    result1 = interpreter.execute("1 + 1")
    print(f"执行 1+1: {result1['result']['stdout'].strip()}")
    
    result2 = interpreter.execute("2 * 3", session_id=result1['session_id'])
    print(f"执行 2*3 (同一会话): {result2['result']['stdout'].strip()}")
    
    result3 = interpreter.execute("print('New session')")
    print(f"执行 print (新会话): {result3['result']['stdout'].strip()}")
    
    interpreter.close()
    print("所有会话已关闭")
    print()


def main():
    """运行所有示例"""
    print("\n" + "=" * 50)
    print("NanoClaw Sandbox 完整示例")
    print("=" * 50 + "\n")
    
    try:
        example_basic_usage()
        example_custom_config()
        example_multiple_commands()
        example_batch_sessions()
        example_error_handling()
        example_monitoring()
        example_session_timeout()
        example_auto_cleanup()
        example_docker_manager()
        example_network_isolation()
        example_filesystem_isolation()
        example_code_interpreter()
        
        print("=" * 50)
        print("所有示例执行完成!")
        print("=" * 50)
    except Exception as e:
        print(f"执行过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
