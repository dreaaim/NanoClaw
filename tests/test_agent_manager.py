"""Test AgentManager functionality"""

import time
import pytest
from nanoclaw.agent import AgentManager

class TestAgentManager:
    """Test AgentManager class"""
    
    def setup_method(self):
        """Set up test environment"""
        self.agent_manager = AgentManager(max_workers=5)
    
    def teardown_method(self):
        """Clean up test environment"""
        self.agent_manager.shutdown()
    
    def test_create_agent(self):
        """Test creating a new agent"""
        agent = self.agent_manager.create_agent("test_agent", "test_type")
        assert agent.agent_id == "test_agent"
        assert agent.agent_type == "test_type"
        assert agent.status == "created"
    
    def test_get_agent(self):
        """Test getting an agent by ID"""
        self.agent_manager.create_agent("test_agent", "test_type")
        agent = self.agent_manager.get_agent("test_agent")
        assert agent is not None
        assert agent.agent_id == "test_agent"
    
    def test_list_agents(self):
        """Test listing all agents"""
        self.agent_manager.create_agent("agent1", "type1")
        self.agent_manager.create_agent("agent2", "type2")
        agents = self.agent_manager.list_agents()
        assert len(agents) == 2
        assert "agent1" in agents
        assert "agent2" in agents
    
    def test_start_agent(self):
        """Test starting an agent"""
        self.agent_manager.create_agent("test_agent", "test_type")
        success = self.agent_manager.start_agent("test_agent")
        assert success
        agent = self.agent_manager.get_agent("test_agent")
        assert agent.status == "running"
    
    def test_stop_agent(self):
        """Test stopping an agent"""
        self.agent_manager.create_agent("test_agent", "test_type")
        self.agent_manager.start_agent("test_agent")
        success = self.agent_manager.stop_agent("test_agent")
        assert success
        agent = self.agent_manager.get_agent("test_agent")
        assert agent.status == "stopped"
    
    def test_pause_agent(self):
        """Test pausing an agent"""
        self.agent_manager.create_agent("test_agent", "test_type")
        self.agent_manager.start_agent("test_agent")
        success = self.agent_manager.pause_agent("test_agent")
        assert success
        agent = self.agent_manager.get_agent("test_agent")
        assert agent.status == "paused"
    
    def test_resume_agent(self):
        """Test resuming an agent"""
        self.agent_manager.create_agent("test_agent", "test_type")
        self.agent_manager.start_agent("test_agent")
        self.agent_manager.pause_agent("test_agent")
        success = self.agent_manager.resume_agent("test_agent")
        assert success
        agent = self.agent_manager.get_agent("test_agent")
        assert agent.status == "running"
    
    def test_delete_agent(self):
        """Test deleting an agent"""
        self.agent_manager.create_agent("test_agent", "test_type")
        success = self.agent_manager.delete_agent("test_agent")
        assert success
        agent = self.agent_manager.get_agent("test_agent")
        assert agent is None
    
    def test_submit_task(self):
        """Test submitting a task to an agent"""
        self.agent_manager.create_agent("test_agent", "test_type")
        
        def test_task():
            time.sleep(0.1)
            return "Task completed"
        
        future = self.agent_manager.submit_task("test_agent", test_task)
        assert future is not None
        result = future.result()
        assert result == "Task completed"
    
    def test_execute_agents_concurrently(self):
        """Test executing tasks concurrently across multiple agents"""
        # Create multiple agents
        for i in range(3):
            self.agent_manager.create_agent(f"agent{i}", "test_type")
        
        results = []
        
        def test_task(agent_id):
            time.sleep(0.1)
            results.append(f"Task completed for {agent_id}")
            return f"Result for {agent_id}"
        
        futures = self.agent_manager.execute_agents_concurrently(test_task)
        assert len(futures) == 3
        
        # Wait for all tasks to complete
        for future in futures:
            future.result()
        
        assert len(results) == 3
        assert any("agent0" in result for result in results)
        assert any("agent1" in result for result in results)
        assert any("agent2" in result for result in results)