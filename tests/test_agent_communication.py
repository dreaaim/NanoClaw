"""Test agent communication functionality"""

import unittest
import time
from nanoclaw.agent.manager import AgentManager
from nanoclaw.agent.communication import AgentMessage, MessageType

class TestAgentCommunication(unittest.TestCase):
    """Test agent communication"""
    
    def setUp(self):
        """Set up test"""
        self.manager = AgentManager()
    
    def tearDown(self):
        """Tear down test"""
        self.manager.shutdown()
    
    def test_basic_message_sending(self):
        """Test basic message sending and receiving"""
        # Create agents
        agent1 = self.manager.create_agent("agent1", "test")
        agent2 = self.manager.create_agent("agent2", "test")
        
        # Send message
        message = {"type": "greeting", "content": "Hello from agent1"}
        result = self.manager.send_message("agent1", "agent2", message)
        self.assertTrue(result)
        
        # Receive message
        received = self.manager.receive_message("agent2")
        self.assertIsNotNone(received)
        self.assertEqual(received["from"], "agent1")
        self.assertEqual(received["message"], message)
    
    def test_protocol_message(self):
        """Test protocol message functionality"""
        # Create agents
        agent1 = self.manager.create_agent("agent1", "test")
        agent2 = self.manager.create_agent("agent2", "test")
        
        # Create and send protocol message
        message = AgentMessage(
            MessageType.REQUEST,
            "agent1",
            "agent2",
            {"action": "get_info", "params": {"key": "value"}}
        )
        result = self.manager.send_protocol_message(message)
        self.assertTrue(result)
        
        # Receive and verify protocol message
        received_msg = self.manager.receive_protocol_message("agent2")
        self.assertIsNotNone(received_msg)
        self.assertEqual(received_msg.from_agent, "agent1")
        self.assertEqual(received_msg.to_agent, "agent2")
        self.assertEqual(received_msg.type, "request")
        self.assertEqual(received_msg.body, {"action": "get_info", "params": {"key": "value"}})
    
    def test_message_serialization(self):
        """Test message serialization and deserialization"""
        # Create a message
        original_message = AgentMessage(
            MessageType.NOTIFICATION,
            "agent1",
            "agent2",
            {"event": "status_update", "status": "running"}
        )
        
        # Serialize to JSON
        json_str = original_message.to_json()
        self.assertIsInstance(json_str, str)
        
        # Deserialize from JSON
        deserialized_message = AgentMessage.from_json(json_str)
        self.assertIsInstance(deserialized_message, AgentMessage)
        self.assertEqual(deserialized_message.from_agent, original_message.from_agent)
        self.assertEqual(deserialized_message.to_agent, original_message.to_agent)
        self.assertEqual(deserialized_message.type, original_message.type)
        self.assertEqual(deserialized_message.body, original_message.body)
    
    def test_broadcast_message(self):
        """Test broadcast message functionality"""
        # Create multiple agents
        for i in range(3):
            self.manager.create_agent(f"agent{i+1}", "test")
        
        # Send broadcast message
        message = {"type": "broadcast", "content": "Hello everyone"}
        sent_count = self.manager.send_broadcast_message("agent1", message)
        self.assertEqual(sent_count, 2)  # Should send to 2 other agents
        
        # Check if all agents received the message
        for i in range(2, 4):
            received = self.manager.receive_message(f"agent{i}")
            self.assertIsNotNone(received)
            self.assertEqual(received["from"], "agent1")
            self.assertEqual(received["message"], message)
    
    def test_agent_groups(self):
        """Test agent group functionality"""
        # Create agents
        for i in range(4):
            self.manager.create_agent(f"agent{i+1}", "test")
        
        # Create a group
        self.manager.register_agent_group("test_group", ["agent1", "agent2", "agent3"])
        
        # Send group message
        message = {"type": "group_message", "content": "Hello group"}
        sent_count = self.manager.send_group_message("agent4", "test_group", message)
        self.assertEqual(sent_count, 3)
        
        # Check if group members received the message
        for i in range(1, 4):
            received = self.manager.receive_message(f"agent{i}")
            self.assertIsNotNone(received)
            self.assertEqual(received["from"], "agent4")
            self.assertEqual(received["message"], message)
        
        # Check if non-group member didn't receive
        received = self.manager.receive_message("agent4", block=False)
        self.assertIsNone(received)
    
    def test_message_handler(self):
        """Test message handler functionality"""
        # Create agents
        self.manager.create_agent("agent1", "test")
        self.manager.create_agent("agent2", "test")
        
        # Track received messages
        received_messages = []
        
        def message_handler(message):
            received_messages.append(message)
        
        # Register handler
        self.manager.register_message_handler("agent2", message_handler)
        
        # Send message
        message = AgentMessage(
            MessageType.REQUEST,
            "agent1",
            "agent2",
            {"action": "test"}
        )
        self.manager.send_protocol_message(message)
        
        # Process messages
        self.manager.process_messages("agent2")
        
        # Verify message was handled
        self.assertEqual(len(received_messages), 1)
        self.assertEqual(received_messages[0].from_agent, "agent1")
    
    def test_error_handling(self):
        """Test error handling in communication"""
        # Create only one agent
        self.manager.create_agent("agent1", "test")
        
        # Try to send message to non-existent agent
        message = {"type": "test", "content": "Hello"}
        result = self.manager.send_message("agent1", "non_existent", message)
        self.assertFalse(result)

if __name__ == '__main__':
    unittest.main()
