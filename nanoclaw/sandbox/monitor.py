import time
import threading
from typing import Dict, Any, List, Optional, Callable
from enum import Enum


class MonitorEventType(Enum):
    CREATED = "created"
    STARTED = "started"
    STOPPED = "stopped"
    EXECUTING = "executing"
    COMPLETED = "completed"
    ERROR = "error"
    TIMEOUT = "timeout"
    DESTROYED = "destroyed"


class ContainerMonitor:
    def __init__(self, config: Any = None):
        self.config = config
        self._monitors: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._listeners: List[Callable[[str, MonitorEventType, Dict[str, Any]], None]] = []

    def start_monitoring(
        self,
        container_id: str,
        session_id: str,
        interval: int = 5
    ) -> None:
        with self._lock:
            if container_id in self._monitors:
                return

            self._monitors[container_id] = {
                "container_id": container_id,
                "session_id": session_id,
                "interval": interval,
                "last_check": time.time(),
                "running": True
            }

            monitor_thread = threading.Thread(
                target=self._monitor_loop,
                args=(container_id,),
                daemon=True
            )
            monitor_thread.start()

    def stop_monitoring(self, container_id: str) -> None:
        with self._lock:
            if container_id in self._monitors:
                self._monitors[container_id]["running"] = False
                del self._monitors[container_id]

    def _monitor_loop(self, container_id: str) -> None:
        monitor_info = self._monitors.get(container_id)
        if not monitor_info:
            return

        while monitor_info.get("running", False):
            try:
                self._check_container_status(container_id)
                monitor_info["last_check"] = time.time()
            except Exception:
                pass

            time.sleep(monitor_info["interval"])

    def _check_container_status(self, container_id: str) -> None:
        pass

    def add_listener(
        self,
        callback: Callable[[str, MonitorEventType, Dict[str, Any]], None]
    ) -> None:
        with self._lock:
            self._listeners.append(callback)

    def remove_listener(
        self,
        callback: Callable[[str, MonitorEventType, Dict[str, Any]], None]
    ) -> None:
        with self._lock:
            if callback in self._listeners:
                self._listeners.remove(callback)

    def _emit_event(
        self,
        container_id: str,
        event_type: MonitorEventType,
        data: Dict[str, Any]
    ) -> None:
        with self._lock:
            listeners = self._listeners.copy()

        for listener in listeners:
            try:
                listener(container_id, event_type, data)
            except Exception:
                pass


class ResourceMonitor:
    def __init__(self, config: Any = None):
        self.config = config
        self._history: Dict[str, List[Dict[str, Any]]] = {}
        self._max_history = 100
        self._lock = threading.Lock()

    def record_stats(self, container_id: str, stats: Dict[str, Any]) -> None:
        with self._lock:
            if container_id not in self._history:
                self._history[container_id] = []

            entry = {
                "timestamp": time.time(),
                "stats": stats
            }

            self._history[container_id].append(entry)

            if len(self._history[container_id]) > self._max_history:
                self._history[container_id].pop(0)

    def get_history(
        self,
        container_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        with self._lock:
            history = self._history.get(container_id, [])
            if limit:
                return history[-limit:]
            return history.copy()

    def clear_history(self, container_id: str) -> None:
        with self._lock:
            if container_id in self._history:
                self._history[container_id].clear()

    def get_average_usage(self, container_id: str) -> Dict[str, float]:
        with self._lock:
            history = self._history.get(container_id, [])
            if not history:
                return {"cpu": 0.0, "memory": 0.0}

            cpu_values = []
            memory_values = []

            for entry in history:
                stats = entry.get("stats", {})
                cpu = stats.get("cpu", {}).get("usage", 0)
                memory = stats.get("memory", {}).get("percent", 0)
                cpu_values.append(cpu)
                memory_values.append(memory)

            return {
                "cpu": sum(cpu_values) / len(cpu_values) if cpu_values else 0.0,
                "memory": sum(memory_values) / len(memory_values) if memory_values else 0.0
            }


class SessionMonitor:
    def __init__(self, config: Any = None):
        self.config = config
        self.container_monitor = ContainerMonitor(config)
        self.resource_monitor = ResourceMonitor(config)

    def monitor_session(
        self,
        session_id: str,
        container_id: str,
        interval: int = 5
    ) -> None:
        self.container_monitor.start_monitoring(
            container_id,
            session_id,
            interval
        )

    def stop_session_monitoring(self, container_id: str) -> None:
        self.container_monitor.stop_monitoring(container_id)

    def record_session_stats(
        self,
        session_id: str,
        container_id: str,
        stats: Dict[str, Any]
    ) -> None:
        self.resource_monitor.record_stats(container_id, stats)

    def get_session_history(
        self,
        container_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        return self.resource_monitor.get_history(container_id, limit)

    def get_session_average_usage(self, container_id: str) -> Dict[str, float]:
        return self.resource_monitor.get_average_usage(container_id)
