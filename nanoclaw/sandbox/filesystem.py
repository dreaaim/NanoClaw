import os
import shutil
import tempfile
from typing import Dict, Any, List, Optional


class FilesystemIsolation:
    def __init__(self, config: Any = None):
        self.config = config
        self.readonly_paths = config.readonly_paths if config else ["/usr", "/lib"]
        self.writable_paths = config.writable_paths if config else ["/tmp/workspace"]
        self._workspace_dirs: Dict[str, str] = {}

    def get_readonly_bind_mounts(self) -> Dict[str, Dict[str, str]]:
        mounts = {}
        for path in self.readonly_paths:
            if os.path.exists(path):
                mounts[path] = {"bind": path, "mode": "ro"}
        return mounts

    def get_writable_bind_mounts(self) -> Dict[str, Dict[str, str]]:
        mounts = {}
        for path in self.writable_paths:
            os.makedirs(path, exist_ok=True)
            mounts[path] = {"bind": path, "mode": "rw"}
        return mounts

    def create_workspace(self, session_id: str) -> str:
        workspace = tempfile.mkdtemp(prefix=f"sandbox_{session_id}_")
        self._workspace_dirs[session_id] = workspace
        return workspace

    def cleanup_workspace(self, session_id: str) -> bool:
        workspace = self._workspace_dirs.get(session_id)
        if workspace and os.path.exists(workspace):
            try:
                shutil.rmtree(workspace)
                del self._workspace_dirs[session_id]
                return True
            except Exception:
                return False
        return False

    def get_workspace(self, session_id: str) -> Optional[str]:
        return self._workspace_dirs.get(session_id)


class FilesystemManager:
    def __init__(self, config: Any = None):
        self.config = config
        self.isolation = FilesystemIsolation(config)

    def prepare_volumes(self, session_id: str) -> Dict[str, Dict[str, str]]:
        volumes = {}

        workspace = self.isolation.create_workspace(session_id)
        volumes[workspace] = {"bind": "/workspace", "mode": "rw"}

        readonly_mounts = self.isolation.get_readonly_bind_mounts()
        volumes.update(readonly_mounts)

        writable_mounts = self.isolation.get_writable_bind_mounts()
        volumes.update(writable_mounts)

        return volumes

    def cleanup_volumes(self, session_id: str) -> bool:
        return self.isolation.cleanup_workspace(session_id)

    def get_volume_info(self, volume_path: str) -> Dict[str, Any]:
        if not os.path.exists(volume_path):
            return {}

        try:
            stat = os.stat(volume_path)
            return {
                "path": volume_path,
                "size": self._get_dir_size(volume_path),
                "exists": True
            }
        except Exception:
            return {"path": volume_path, "exists": False}

    def _get_dir_size(self, path: str) -> int:
        total = 0
        try:
            for dirpath, dirnames, filenames in os.walk(path):
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    try:
                        total += os.path.getsize(fp)
                    except OSError:
                        pass
        except Exception:
            pass
        return total
