"""Helper functions"""

import json
from typing import Dict, Any

class Helpers:
    """Helper functions class"""
    
    @staticmethod
    def json_loads(data: str) -> Dict[str, Any]:
        """Load JSON string"""
        try:
            return json.loads(data)
        except json.JSONDecodeError:
            return {}
    
    @staticmethod
    def json_dumps(data: Any) -> str:
        """Dump to JSON string"""
        try:
            return json.dumps(data)
        except Exception:
            return "{}"
    
    @staticmethod
    def generate_id() -> str:
        """Generate unique ID"""
        import uuid
        return str(uuid.uuid4())
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email address"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None