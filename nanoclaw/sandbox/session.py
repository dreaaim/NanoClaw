import uuid
import time
import threading
from typing import Dict, Any, Optional, List
from enum import Enum

from .config import SandboxConfig
from .docker import ContainerManager


class SessionState(Enum):
    CREATING = "creating"
    RUNNING = "running"
    IDLE = "idle"
    EXECUTING = "executing"
    STOPPED = "stopped"
    TIMEOUT = "timeout"
    ERROR = "error"
    DESTROYED = "destroyed"


class SandboxSession:
    def __init__(
        self,
        session_id: Optional[str] = None,
        config: Optional[SandboxConfig] = None,
        container_manager: Optional[ContainerManager] = None,
        timeout: Optional[int] = None
    ):
        self.session_id = session_id or self._generate_session_id()
        self.config = config
        self.container_manager = container_manager
        self.container_id: Optional[str] = None
        self.state = SessionState.CREATING
        self.created_at = time.time()
        self.last_activity = time.time()
        self.timeout = timeout or (config.timeout if config else 300)
        self._lock = threading.Lock()
        self._execution_count = 0
        self._error_count = 0
        self._last_error: Optional[str] = None

    def _generate_session_id(self) -> str:
        return f"sandbox_{uuid.uuid4().hex[:12]}"

    def create_container(self) -> bool:
        with self._lock:
            try:
                if self.container_manager is None:
                    self.container_manager = ContainerManager(self.config)

                self.container_id = self.container_manager.create(
                    name=self.session_id,
                    image=self.config.docker_image if self.config else None,
                    network_mode=self.config.docker_network_mode if self.config else "none",
                    memory_limit=self.config.memory_limit if self.config else None,
                    cpu_limit=self.config.cpu_limit if self.config else None,
                )

                started = self.container_manager.start(self.container_id, wait=True)
                if started:
                    self.state = SessionState.RUNNING
                    self.last_activity = time.time()
                    return True
                else:
                    self.state = SessionState.ERROR
                    self._last_error = "Failed to start container"
                    return False
            except Exception as e:
                self.state = SessionState.ERROR
                self._last_error = str(e)
                return False

    def execute(self, code: str, language: str = "python", timeout: Optional[int] = None) -> Dict[str, Any]:
        with self._lock:
            if self.state not in [SessionState.RUNNING, SessionState.IDLE]:
                return {
                    "success": False,
                    "exit_code": -1,
                    "stdout": "",
                    "stderr": f"Session is not in executable state: {self.state.value}",
                    "output": ""
                }

            self.state = SessionState.EXECUTING
            self._execution_count += 1
            self.last_activity = time.time()

            exec_timeout = timeout or self.timeout

            try:
                if self.container_manager is None or self.container_id is None:
                    raise RuntimeError("Container not initialized")

                command = self._build_command(code, language)
                result = self.container_manager.execute(
                    self.container_id,
                    command,
                    timeout=exec_timeout
                )

                success = result.get("exit_code", -1) == 0
                if success:
                    self.state = SessionState.RUNNING
                else:
                    self.state = SessionState.ERROR
                    self._error_count += 1
                    self._last_error = result.get("stderr", "")

                return {
                    "success": success,
                    "exit_code": result.get("exit_code", -1),
                    "stdout": result.get("stdout", ""),
                    "stderr": result.get("stderr", ""),
                    "output": result.get("output", ""),
                    "session_id": self.session_id,
                    "execution_count": self._execution_count
                }

            except Exception as e:
                self.state = SessionState.ERROR
                self._error_count += 1
                self._last_error = str(e)
                return {
                    "success": False,
                    "exit_code": -1,
                    "stdout": "",
                    "stderr": str(e),
                    "output": str(e),
                    "session_id": self.session_id,
                    "execution_count": self._execution_count
                }

    def _build_command(self, code: str, language: str) -> List[str]:
        if language.lower() == "python":
            return ["python3", "-c", code]
        elif language.lower() == "bash":
            return ["bash", "-c", code]
        elif language.lower() == "shell":
            return ["sh", "-c", code]
        else:
            return ["python3", "-c", code]

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            if self.container_id and self.container_manager:
                docker_status = self.container_manager.get_status(self.container_id)
            else:
                docker_status = "unknown"

            return {
                "session_id": self.session_id,
                "state": self.state.value,
                "container_id": self.container_id,
                "docker_status": docker_status,
                "created_at": self.created_at,
                "last_activity": self.last_activity,
                "timeout": self.timeout,
                "execution_count": self._execution_count,
                "error_count": self._error_count,
                "last_error": self._last_error
            }

    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            if not self.container_id or not self.container_manager:
                return {
                    "session_id": self.session_id,
                    "container_id": self.container_id,
                    "stats": {}
                }

            try:
                raw_stats = self.container_manager.get_stats(self.container_id)
                cpu_stats = raw_stats.get("cpu_stats", {})
                memory_stats = raw_stats.get("memory_stats", {})

                cpu_delta = cpu_stats.get("cpu_usage", {}).get("total_usage", 0)
                system_cpu_delta = cpu_stats.get("system_cpu_usage", 0)
                cpu_num = cpu_stats.get("online_cpus", 1)

                memory_usage = memory_stats.get("usage", 0)
                memory_limit = memory_stats.get("limit", 1)
                memory_percent = (memory_usage / memory_limit * 100) if memory_limit > 0 else 0

                return {
                    "session_id": self.session_id,
                    "container_id": self.container_id,
                    "cpu": {
                        "usage": cpu_delta,
                        "system_usage": system_cpu_delta,
                        "num_cpus": cpu_num
                    },
                    "memory": {
                        "usage": memory_usage,
                        "limit": memory_limit,
                        "percent": memory_percent
                    },
                    "networks": raw_stats.get("networks", {})
                }
            except Exception as e:
                return {
                    "session_id": self.session_id,
                    "container_id": self.container_id,
                    "error": str(e)
                }

    def get_logs(self, tail: int = 100) -> str:
        with self._lock:
            if not self.container_id or not self.container_manager:
                return ""

            try:
                return self.container_manager.get_logs(self.container_id, tail)
            except Exception:
                return ""

    def destroy(self) -> bool:
        with self._lock:
            if self.state == SessionState.DESTROYED:
                return True

            try:
                if self.container_id and self.container_manager:
                    self.container_manager.destroy(self.container_id, force=True)

                self.state = SessionState.DESTROYED
                self.container_id = None
                return True

            except Exception as e:
                self._last_error = str(e)
                return False

    def is_timeout(self) -> bool:
        with self._lock:
            elapsed = time.time() - self.last_activity
            return elapsed > self.timeout

    def check_and_update_timeout(self) -> bool:
        with self._lock:
            if self.is_timeout():
                self.state = SessionState.TIMEOUT
                return True
            return False

    def reset_activity(self) -> None:
        with self._lock:
            self.last_activity = time.time()
            if self.state == SessionState.IDLE:
                self.state = SessionState.RUNNING


class Sandbox:
    def __init__(self, config: Optional[SandboxConfig] = None):
        self.config = config or SandboxConfig()
        self.container_manager = ContainerManager(self.config)
        self._sessions: Dict[str, SandboxSession] = {}
        self._lock = threading.Lock()
        self._cleanup_thread: Optional[threading.Thread] = None
        self._cleanup_interval = 60
        self._running = False

    def create_session(self, timeout: Optional[int] = None) -> SandboxSession:
        with self._lock:
            session = SandboxSession(
                config=self.config,
                container_manager=self.container_manager,
                timeout=timeout
            )

            created = session.create_container()
            if not created:
                session.state = SessionState.ERROR

            self._sessions[session.session_id] = session
            return session

    def get_session(self, session_id: str) -> Optional[SandboxSession]:
        with self._lock:
            return self._sessions.get(session_id)

    def list_sessions(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [
                session.get_status()
                for session in self._sessions.values()
            ]

    def get_active_sessions(self) -> List[SandboxSession]:
        with self._lock:
            return [
                session for session in self._sessions.values()
                if session.state in [SessionState.RUNNING, SessionState.IDLE, SessionState.EXECUTING]
            ]

    def destroy_session(self, session_id: str) -> bool:
        with self._lock:
            session = self._sessions.get(session_id)
            if not session:
                return False

            result = session.destroy()
            if result:
                del self._sessions[session_id]

            return result

    def cleanup_timeout_sessions(self) -> int:
        cleaned = 0
        with self._lock:
            session_ids = list(self._sessions.keys())

        for session_id in session_ids:
            session = self._sessions.get(session_id)
            if session and session.check_and_update_timeout():
                session.destroy()
                with self._lock:
                    del self._sessions[session_id]
                cleaned += 1

        return cleaned

    def start_cleanup_task(self, interval: Optional[int] = None) -> None:
        if interval:
            self._cleanup_interval = interval

        self._running = True
        self._cleanup_thread = threading.Thread(target=self._cleanup_loop, daemon=True)
        self._cleanup_thread.start()

    def stop_cleanup_task(self) -> None:
        self._running = False
        if self._cleanup_thread:
            self._cleanup_thread.join(timeout=5)
            self._cleanup_thread = None

    def _cleanup_loop(self) -> None:
        while self._running:
            try:
                self.cleanup_timeout_sessions()
            except Exception:
                pass
            time.sleep(self._cleanup_interval)

    def cleanup_all(self) -> int:
        cleaned = 0
        with self._lock:
            session_ids = list(self._sessions.keys())

        for session_id in session_ids:
            if self.destroy_session(session_id):
                cleaned += 1

        return cleaned

    def get_all_stats(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [
                session.get_stats()
                for session in self._sessions.values()
            ]
