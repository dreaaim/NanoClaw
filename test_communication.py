"""Test agent communication functionality"""

import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.abspath('.'))

from nanoclaw.agent.communication import AgentCommunication, AgentMessage, MessageType

def test_basic_communication():
    """Test basic communication functionality"""
    print("Testing basic communication...")
    
    # Create communication manager
    comm = AgentCommunication()
    
    # Register agents
    comm.register_agent("agent1")
    comm.register_agent("agent2")
    
    # Test basic message sending
    message = {"type": "greeting", "content": "Hello from agent1"}
    result = comm.send_message("agent1", "agent2", message)
    print(f"Basic message send result: {result}")
    
    # Test basic message receiving
    received = comm.receive_message("agent2")
    print(f"Basic message received: {received}")
    
    # Test protocol message
    print("\nTesting protocol message...")
    protocol_message = AgentMessage(
        MessageType.REQUEST,
        "agent1",
        "agent2",
        {"action": "get_info", "params": {"key": "value"}}
    )
    result = comm.send_protocol_message(protocol_message)
    print(f"Protocol message send result: {result}")
    
    # Test protocol message receiving
    received_protocol = comm.receive_protocol_message("agent2")
    print(f"Protocol message received: {received_protocol}")
    if received_protocol:
        print(f"Message type: {received_protocol.type}")
        print(f"From: {received_protocol.from_agent}")
        print(f"To: {received_protocol.to_agent}")
        print(f"Body: {received_protocol.body}")
    
    # Test message serialization
    print("\nTesting message serialization...")
    original_message = AgentMessage(
        MessageType.NOTIFICATION,
        "agent1",
        "agent2",
        {"event": "status_update", "status": "running"}
    )
    
    # Serialize to JSON
    json_str = original_message.to_json()
    print(f"Serialized JSON: {json_str}")
    
    # Deserialize from JSON
    deserialized_message = AgentMessage.from_json(json_str)
    print(f"Deserialized message: {deserialized_message}")
    print(f"Deserialized body: {deserialized_message.body}")
    
    # Test broadcast message
    print("\nTesting broadcast message...")
    comm.register_agent("agent3")
    broadcast_message = {"type": "broadcast", "content": "Hello everyone"}
    sent_count = comm.send_broadcast_message("agent1", broadcast_message)
    print(f"Broadcast sent to {sent_count} agents")
    
    # Check if agents received broadcast
    for agent_id in ["agent2", "agent3"]:
        received = comm.receive_message(agent_id)
        print(f"{agent_id} received: {received}")
    
    # Test agent groups
    print("\nTesting agent groups...")
    comm.register_agent("agent4")
    comm.register_agent_group("test_group", ["agent2", "agent3"])
    
    group_message = {"type": "group_message", "content": "Hello group"}
    sent_count = comm.send_group_message("agent1", "test_group", group_message)
    print(f"Group message sent to {sent_count} agents")
    
    # Check if group members received message
    for agent_id in ["agent2", "agent3"]:
        received = comm.receive_message(agent_id)
        print(f"{agent_id} received group message: {received}")
    
    # Check if non-group member didn't receive
    received = comm.receive_message("agent4", block=False)
    print(f"agent4 (non-group) received: {received}")
    
    # Test error handling
    print("\nTesting error handling...")
    result = comm.send_message("agent1", "non_existent", {"type": "test"})
    print(f"Sending to non-existent agent: {result}")
    
    print("\nAll tests completed!")

if __name__ == "__main__":
    test_basic_communication()
