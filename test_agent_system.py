"""Test Agent management system"""

import time
from nanoclaw.agent.manager import AgentManager

print("Testing Agent management system...")

# Create AgentManager instance
agent_manager = AgentManager(max_workers=5)
print("AgentManager created successfully")

# Test 1: Create agent
print("\n1. Testing agent creation...")
agent = agent_manager.create_agent("test_agent", "test_type")
print(f"Agent created: ID={agent.agent_id}, Type={agent.agent_type}, Status={agent.status}")

# Test 2: Get agent
print("\n2. Testing agent retrieval...")
retrieved_agent = agent_manager.get_agent("test_agent")
print(f"Retrieved agent: ID={retrieved_agent.agent_id}, Type={retrieved_agent.agent_type}, Status={retrieved_agent.status}")

# Test 3: List agents
print("\n3. Testing agent listing...")
agents = agent_manager.list_agents()
print(f"Agents count: {len(agents)}")
for agent_id, agent in agents.items():
    print(f"  Agent: ID={agent_id}, Type={agent.agent_type}, Status={agent.status}")

# Test 4: Start agent
print("\n4. Testing agent start...")
success = agent_manager.start_agent("test_agent")
print(f"Start agent success: {success}")
agent = agent_manager.get_agent("test_agent")
print(f"Agent status after start: {agent.status}")

# Test 5: Pause agent
print("\n5. Testing agent pause...")
success = agent_manager.pause_agent("test_agent")
print(f"Pause agent success: {success}")
agent = agent_manager.get_agent("test_agent")
print(f"Agent status after pause: {agent.status}")

# Test 6: Resume agent
print("\n6. Testing agent resume...")
success = agent_manager.resume_agent("test_agent")
print(f"Resume agent success: {success}")
agent = agent_manager.get_agent("test_agent")
print(f"Agent status after resume: {agent.status}")

# Test 7: Stop agent
print("\n7. Testing agent stop...")
success = agent_manager.stop_agent("test_agent")
print(f"Stop agent success: {success}")
agent = agent_manager.get_agent("test_agent")
print(f"Agent status after stop: {agent.status}")

# Test 8: Submit task
print("\n8. Testing task submission...")

def test_task():
    time.sleep(0.1)
    return "Task completed"

future = agent_manager.submit_task("test_agent", test_task)
result = future.result()
print(f"Task result: {result}")

# Test 9: Execute agents concurrently
print("\n9. Testing concurrent execution...")

# Create multiple agents
for i in range(3):
    agent_manager.create_agent(f"agent{i}", "test_type")

results = []

def test_concurrent_task(agent_id):
    time.sleep(0.1)
    result = f"Task completed for {agent_id}"
    results.append(result)
    return result

futures = agent_manager.execute_agents_concurrently(test_concurrent_task)
for future in futures:
    future.result()

print(f"Concurrent tasks completed: {len(results)}")
for result in results:
    print(f"  {result}")

# Test 10: Delete agent
print("\n10. Testing agent deletion...")
success = agent_manager.delete_agent("test_agent")
print(f"Delete agent success: {success}")
retrieved_agent = agent_manager.get_agent("test_agent")
print(f"Retrieved agent after deletion: {retrieved_agent}")

# Shutdown AgentManager
print("\nShutting down AgentManager...")
agent_manager.shutdown()
print("AgentManager shut down successfully")

print("\nAll tests completed!")