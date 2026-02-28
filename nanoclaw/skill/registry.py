"""Skill registry"""

from typing import Dict, Any, List

class SkillRegistry:
    """Skill registry class"""
    
    def __init__(self):
        """Initialize SkillRegistry"""
        self.skills: Dict[str, Dict[str, Any]] = {}
    
    def register_skill(self, skill_id: str, skill_info: Dict[str, Any]):
        """Register a skill"""
        self.skills[skill_id] = skill_info
    
    def get_skill(self, skill_id: str) -> Dict[str, Any]:
        """Get a skill by ID"""
        return self.skills.get(skill_id)
    
    def list_skills(self) -> List[Dict[str, Any]]:
        """List all skills"""
        return list(self.skills.values())
    
    def unregister_skill(self, skill_id: str) -> bool:
        """Unregister a skill"""
        if skill_id in self.skills:
            del self.skills[skill_id]
            return True
        return False
    
    def search_skills(self, query: str) -> List[Dict[str, Any]]:
        """Search skills by query"""
        results = []
        for skill in self.skills.values():
            if query.lower() in skill.get("name", "").lower() or query.lower() in skill.get("description", "").lower():
                results.append(skill)
        return results