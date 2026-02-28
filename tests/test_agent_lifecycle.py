"""Test Agent lifecycle functionality"""

import time
import pytest
from nanoclaw.agent import AgentManager
from nanoclaw.agent.lifecycle import AgentStatus

class TestAgentLifecycle:
    """Test Agent lifecycle management"""
    
    def setup_method(self):
        """Set up test environment"""
        self.agent_manager = AgentManager(max_workers=5)
    
    def teardown_method(self):
        """Clean up test environment"""
        self.agent_manager.shutdown()
    
    def test_lifecycle_transitions(self):
        """Test all valid lifecycle transitions"""
        # Create agent
        agent_id = "test_agent"
        self.agent_manager.create_agent(agent_id, "test_type")
        
        # Check initial status
        agent = self.agent_manager.get_agent(agent_id)
        assert agent.status == "created"
        
        # Test start from created
        assert self.agent_manager.start_agent(agent_id)
        time.sleep(0.2)  # Wait for state transition
        assert agent.status == "running"
        
        # Test pause from running
        assert self.agent_manager.pause_agent(agent_id)
        time.sleep(0.1)
        assert agent.status == "paused"
        
        # Test resume from paused
        assert self.agent_manager.resume_agent(agent_id)
        time.sleep(0.1)
        assert agent.status == "running"
        
        # Test stop from running
        assert self.agent_manager.stop_agent(agent_id)
        time.sleep(0.2)  # Wait for state transition
        assert agent.status == "stopped"
        
        # Test start from stopped
        assert self.agent_manager.start_agent(agent_id)
        time.sleep(0.2)
        assert agent.status == "running"
        
        # Test stop from running again
        assert self.agent_manager.stop_agent(agent_id)
        time.sleep(0.2)
        assert agent.status == "stopped"
    
    def test_invalid_transitions(self):
        """Test invalid lifecycle transitions"""
        agent_id = "test_agent"
        self.agent_manager.create_agent(agent_id, "test_type")
        
        # Try to pause agent that's not running
        assert not self.agent_manager.pause_agent(agent_id)
        
        # Try to resume agent that's not paused
        assert not self.agent_manager.resume_agent(agent_id)
        
        # Try to stop agent that's not running
        assert not self.agent_manager.stop_agent(agent_id)
        
        # Start agent
        assert self.agent_manager.start_agent(agent_id)
        time.sleep(0.2)
        
        # Try to start agent that's already running
        assert not self.agent_manager.start_agent(agent_id)
        
        # Pause agent
        assert self.agent_manager.pause_agent(agent_id)
        time.sleep(0.1)
        
        # Try to pause agent that's already paused
        assert not self.agent_manager.pause_agent(agent_id)
        
        # Try to start agent that's paused
        assert not self.agent_manager.start_agent(agent_id)
    
    def test_lifecycle_manager_status_sync(self):
        """Test that lifecycle manager status syncs with agent status"""
        agent_id = "test_agent"
        self.agent_manager.create_agent(agent_id, "test_type")
        
        # Check initial status
        assert self.agent_manager.lifecycle_manager.get_status_value(agent_id) == "created"
        
        # Start agent
        assert self.agent_manager.start_agent(agent_id)
        time.sleep(0.2)
        assert self.agent_manager.lifecycle_manager.get_status_value(agent_id) == "running"
        
        # Pause agent
        assert self.agent_manager.pause_agent(agent_id)
        time.sleep(0.1)
        assert self.agent_manager.lifecycle_manager.get_status_value(agent_id) == "paused"
        
        # Resume agent
        assert self.agent_manager.resume_agent(agent_id)
        time.sleep(0.1)
        assert self.agent_manager.lifecycle_manager.get_status_value(agent_id) == "running"
        
        # Stop agent
        assert self.agent_manager.stop_agent(agent_id)
        time.sleep(0.2)
        assert self.agent_manager.lifecycle_manager.get_status_value(agent_id) == "stopped"
    
    def test_agent_metadata(self):
        """Test agent metadata tracking"""
        agent_id = "test_agent"
        self.agent_manager.create_agent(agent_id, "test_type")
        
        # Check metadata exists
        metadata = self.agent_manager.lifecycle_manager.get_metadata(agent_id)
        assert "last_status_change" in metadata
        assert "current_status" in metadata
        assert metadata["current_status"] == "created"
        
        # Start agent and check metadata update
        assert self.agent_manager.start_agent(agent_id)
        time.sleep(0.2)
        metadata = self.agent_manager.lifecycle_manager.get_metadata(agent_id)
        assert metadata["current_status"] == "running"
        
        # Pause agent and check metadata update
        assert self.agent_manager.pause_agent(agent_id)
        time.sleep(0.1)
        metadata = self.agent_manager.lifecycle_manager.get_metadata(agent_id)
        assert metadata["current_status"] == "paused"
