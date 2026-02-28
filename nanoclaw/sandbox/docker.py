import docker
import time
from typing import Dict, Any, Optional, List

class DockerManager:
    def __init__(self, config: Any = None):
        self.client = docker.from_env()
        self.config = config
        self._container_cache: Dict[str, Any] = {}

    def create_container(
        self,
        image: str = None,
        command: str = None,
        network_mode: str = None,
        memory_limit: str = None,
        cpu_limit: float = None,
        disk_limit: str = None,
        volumes: Dict[str, Dict[str, str]] = None,
        environment: Dict[str, str] = None,
        working_dir: str = None,
        **kwargs
    ) -> str:
        if self.config and image is None:
            image = self.config.docker_image
        if self.config and network_mode is None:
            network_mode = self.config.docker_network_mode
        if self.config and memory_limit is None:
            memory_limit = self.config.memory_limit
        if self.config and cpu_limit is None:
            cpu_limit = self.config.cpu_limit
        if self.config and environment is None:
            environment = {}

        host_config = {}
        if memory_limit:
            host_config['mem_limit'] = memory_limit
        if cpu_limit is not None:
            host_config['cpu_period'] = 100000
            host_config['cpu_quota'] = int(cpu_limit * 100000)
        if disk_limit:
            host_config['storage_opt'] = {'size': disk_limit}

        container_config = {
            'image': image,
            'command': command,
            'network_mode': network_mode,
            'host_config': docker.models.containers.create_host_config(**host_config) if host_config else None,
            'volumes': volumes,
            'environment': environment,
            'working_dir': working_dir,
            'detach': True,
        }

        for key in ['image', 'command', 'network_mode', 'host_config', 'volumes', 'environment', 'working_dir', 'detach']:
            if container_config[key] is None:
                del container_config[key]

        container_config.update(kwargs)

        container = self.client.containers.create(**container_config)
        self._container_cache[container.id] = container
        return container.id

    def list_containers(self, all: bool = True) -> List[Dict[str, Any]]:
        containers = self.client.containers.list(all=all)
        return [
            {
                'id': c.id,
                'name': c.name,
                'image': c.image.tags[0] if c.image.tags else c.image.short_id,
                'status': c.status,
                'created': c.attrs.get('Created', None),
            }
            for c in containers
        ]

    def get_container(self, container_id: str) -> Any:
        if container_id in self._container_cache:
            return self._container_cache[container_id]
        container = self.client.containers.get(container_id)
        self._container_cache[container_id] = container
        return container

    def wait_container(self, container_id: str, timeout: int = None) -> bool:
        if self.config and timeout is None:
            timeout = self.config.timeout
        if timeout is None:
            timeout = 300

        container = self.get_container(container_id)
        start_time = time.time()

        while time.time() - start_time < timeout:
            container.reload()
            if container.status == 'running':
                return True
            elif container.status in ['exited', 'dead']:
                return False
            time.sleep(0.5)

        return container.status == 'running'

    def start_container(self, container_id: str) -> bool:
        try:
            container = self.get_container(container_id)
            container.start()
            return True
        except Exception:
            return False

    def stop_container(self, container_id: str, timeout: int = 10) -> bool:
        try:
            container = self.get_container(container_id)
            container.stop(timeout=timeout)
            return True
        except Exception:
            return False

    def remove_container(self, container_id: str, force: bool = True) -> bool:
        try:
            container = self.get_container(container_id)
            container.remove(force=force)
            if container_id in self._container_cache:
                del self._container_cache[container_id]
            return True
        except Exception:
            return False

    def get_container_status(self, container_id: str) -> str:
        try:
            container = self.get_container(container_id)
            container.reload()
            return container.status
        except Exception:
            return "unknown"

    def execute_in_container(
        self,
        container_id: str,
        command: List[str],
        environment: Dict[str, str] = None,
        working_dir: str = None,
        timeout: int = None
    ) -> Dict[str, Any]:
        if self.config and timeout is None:
            timeout = self.config.timeout
        if timeout is None:
            timeout = 300

        container = self.get_container(container_id)

        exec_result = container.exec_run(
            cmd=command,
            environment=environment,
            workdir=working_dir,
            demux=True
        )

        stdout, stderr = exec_result.output
        exit_code = exec_result.exit_code

        return {
            'exit_code': exit_code,
            'stdout': stdout.decode('utf-8') if stdout else '',
            'stderr': stderr.decode('utf-8') if stderr else '',
            'output': (stdout.decode('utf-8') if stdout else '') + (stderr.decode('utf-8') if stderr else ''),
        }

    def get_container_logs(self, container_id: str, tail: int = 100) -> str:
        try:
            container = self.get_container(container_id)
            logs = container.logs(tail=tail, timestamps=True)
            return logs.decode('utf-8') if isinstance(logs, bytes) else str(logs)
        except Exception:
            return ""

    def get_container_stats(self, container_id: str) -> Dict[str, Any]:
        try:
            container = self.get_container(container_id)
            stats = container.stats(stream=False)
            return {
                'cpu_stats': stats.get('cpu_stats', {}),
                'memory_stats': stats.get('memory_stats', {}),
                'networks': stats.get('networks', {}),
            }
        except Exception:
            return {}

    def inspect_container(self, container_id: str) -> Dict[str, Any]:
        try:
            container = self.get_container(container_id)
            return container.attrs
        except Exception:
            return {}


class ContainerManager:
    def __init__(self, config: Any = None):
        self.docker_manager = DockerManager(config)
        self.config = config
        self._active_containers: Dict[str, Dict[str, Any]] = {}

    def create(self, name: str = None, **kwargs) -> str:
        container_id = self.docker_manager.create_container(**kwargs)
        self._active_containers[container_id] = {
            'id': container_id,
            'name': name,
            'state': 'created',
            'created_at': time.time(),
        }
        return container_id

    def start(self, container_id: str, wait: bool = True, timeout: int = None) -> bool:
        if self.config and timeout is None:
            timeout = self.config.timeout

        success = self.docker_manager.start_container(container_id)
        if success and wait:
            success = self.docker_manager.wait_container(container_id, timeout)

        if container_id in self._active_containers:
            self._active_containers[container_id]['state'] = 'running' if success else 'failed'
            self._active_containers[container_id]['started_at'] = time.time()

        return success

    def stop(self, container_id: str, timeout: int = 10) -> bool:
        success = self.docker_manager.stop_container(container_id, timeout)

        if container_id in self._active_containers:
            self._active_containers[container_id]['state'] = 'stopped' if success else 'failed'
            self._active_containers[container_id]['stopped_at'] = time.time()

        return success

    def destroy(self, container_id: str, force: bool = True) -> bool:
        if container_id in self._active_containers:
            self._active_containers[container_id]['state'] = 'destroying'

        success = self.docker_manager.remove_container(container_id, force=force)

        if success and container_id in self._active_containers:
            del self._active_containers[container_id]

        return success

    def execute(self, container_id: str, command: List[str], **kwargs) -> Dict[str, Any]:
        return self.docker_manager.execute_in_container(container_id, command, **kwargs)

    def get_status(self, container_id: str) -> str:
        return self.docker_manager.get_container_status(container_id)

    def get_state(self, container_id: str) -> Dict[str, Any]:
        if container_id in self._active_containers:
            state = self._active_containers[container_id].copy()
            current_status = self.docker_manager.get_container_status(container_id)
            state['docker_status'] = current_status
            return state
        return {
            'id': container_id,
            'docker_status': self.docker_manager.get_container_status(container_id),
            'state': 'unknown',
        }

    def list_active(self) -> List[Dict[str, Any]]:
        return list(self._active_containers.values())

    def cleanup_all(self) -> int:
        cleaned = 0
        container_ids = list(self._active_containers.keys())
        for container_id in container_ids:
            if self.destroy(container_id):
                cleaned += 1
        return cleaned

    def wait_for_ready(self, container_id: str, timeout: int = None) -> bool:
        if self.config and timeout is None:
            timeout = self.config.timeout
        if timeout is None:
            timeout = 300

        return self.docker_manager.wait_container(container_id, timeout)

    def get_logs(self, container_id: str, tail: int = 100) -> str:
        return self.docker_manager.get_container_logs(container_id, tail)

    def get_stats(self, container_id: str) -> Dict[str, Any]:
        return self.docker_manager.get_container_stats(container_id)

    def inspect(self, container_id: str) -> Dict[str, Any]:
        return self.docker_manager.inspect_container(container_id)
