"""API routes"""

from fastapi import APIRouter, HTTPException
from nanoclaw.agent import AgentManager

router = APIRouter()

# 创建全局 AgentManager 实例
agent_manager = AgentManager()

@router.get("/")
def root():
    """Root endpoint"""
    return {"message": "NanoClaw API"}

@router.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

# Agent 管理接口

@router.post("/agents")
def create_agent(agent_id: str, agent_type: str):
    """Create a new agent"""
    agent = agent_manager.create_agent(agent_id, agent_type)
    return {
        "agent_id": agent.agent_id,
        "agent_type": agent.agent_type,
        "status": agent.status
    }

@router.get("/agents")
def list_agents():
    """List all agents"""
    agents = agent_manager.list_agents()
    return [
        {
            "agent_id": agent.agent_id,
            "agent_type": agent.agent_type,
            "status": agent.status
        }
        for agent in agents.values()
    ]

@router.get("/agents/{agent_id}")
def get_agent(agent_id: str):
    """Get an agent by ID"""
    agent = agent_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {
        "agent_id": agent.agent_id,
        "agent_type": agent.agent_type,
        "status": agent.status
    }

@router.post("/agents/{agent_id}/start")
def start_agent(agent_id: str):
    """Start an agent"""
    success = agent_manager.start_agent(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"message": f"Agent {agent_id} started"}

@router.post("/agents/{agent_id}/stop")
def stop_agent(agent_id: str):
    """Stop an agent"""
    success = agent_manager.stop_agent(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"message": f"Agent {agent_id} stopped"}

@router.post("/agents/{agent_id}/pause")
def pause_agent(agent_id: str):
    """Pause an agent"""
    success = agent_manager.pause_agent(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"message": f"Agent {agent_id} paused"}

@router.post("/agents/{agent_id}/resume")
def resume_agent(agent_id: str):
    """Resume an agent"""
    success = agent_manager.resume_agent(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"message": f"Agent {agent_id} resumed"}

@router.delete("/agents/{agent_id}")
def delete_agent(agent_id: str):
    """Delete an agent"""
    success = agent_manager.delete_agent(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"message": f"Agent {agent_id} deleted"}