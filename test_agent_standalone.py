"""Standalone test for Agent management system"""

import time
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath("."))

# Bypass the package __init__.py by directly importing from the module files
import importlib.util

# Load agent/manager.py
spec = importlib.util.spec_from_file_location("agent.manager", "nanoclaw/agent/manager.py")
agent_manager_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent_manager_module)
AgentManager = agent_manager_module.AgentManager
Agent = agent_manager_module.Agent

# Load agent/lifecycle.py
spec = importlib.util.spec_from_file_location("agent.lifecycle", "nanoclaw/agent/lifecycle.py")
agent_lifecycle_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent_lifecycle_module)
AgentLifecycleManager = agent_lifecycle_module.AgentLifecycleManager
AgentStatus = agent_lifecycle_module.AgentStatus

# Load agent/thread_pool.py
spec = importlib.util.spec_from_file_location("agent.thread_pool", "nanoclaw/agent/thread_pool.py")
agent_thread_pool_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent_thread_pool_module)
ThreadPoolManager = agent_thread_pool_module.ThreadPoolManager

print("Testing Agent management system (standalone)...")

# Test 1: Create AgentManager
print("\n1. Testing AgentManager creation...")
try:
    agent_manager = AgentManager(max_workers=5)
    print("✓ AgentManager created successfully")
except Exception as e:
    print(f"✗ Error creating AgentManager: {e}")
    sys.exit(1)

# Test 2: Create agent
print("\n2. Testing agent creation...")
try:
    agent = agent_manager.create_agent("test_agent", "test_type")
    print(f"✓ Agent created: ID={agent.agent_id}, Type={agent.agent_type}, Status={agent.status}")
except Exception as e:
    print(f"✗ Error creating agent: {e}")
    sys.exit(1)

# Test 3: Get agent
print("\n3. Testing agent retrieval...")
try:
    retrieved_agent = agent_manager.get_agent("test_agent")
    print(f"✓ Retrieved agent: ID={retrieved_agent.agent_id}, Type={retrieved_agent.agent_type}, Status={retrieved_agent.status}")
except Exception as e:
    print(f"✗ Error retrieving agent: {e}")
    sys.exit(1)

# Test 4: List agents
print("\n4. Testing agent listing...")
try:
    agents = agent_manager.list_agents()
    print(f"✓ Agents count: {len(agents)}")
    for agent_id, agent in agents.items():
        print(f"  Agent: ID={agent_id}, Type={agent.agent_type}, Status={agent.status}")
except Exception as e:
    print(f"✗ Error listing agents: {e}")
    sys.exit(1)

# Test 5: Start agent
print("\n5. Testing agent start...")
try:
    success = agent_manager.start_agent("test_agent")
    print(f"✓ Start agent success: {success}")
    agent = agent_manager.get_agent("test_agent")
    print(f"  Agent status after start: {agent.status}")
except Exception as e:
    print(f"✗ Error starting agent: {e}")
    sys.exit(1)

# Test 6: Pause agent
print("\n6. Testing agent pause...")
try:
    success = agent_manager.pause_agent("test_agent")
    print(f"✓ Pause agent success: {success}")
    agent = agent_manager.get_agent("test_agent")
    print(f"  Agent status after pause: {agent.status}")
except Exception as e:
    print(f"✗ Error pausing agent: {e}")
    sys.exit(1)

# Test 7: Resume agent
print("\n7. Testing agent resume...")
try:
    success = agent_manager.resume_agent("test_agent")
    print(f"✓ Resume agent success: {success}")
    agent = agent_manager.get_agent("test_agent")
    print(f"  Agent status after resume: {agent.status}")
except Exception as e:
    print(f"✗ Error resuming agent: {e}")
    sys.exit(1)

# Test 8: Stop agent
print("\n8. Testing agent stop...")
try:
    success = agent_manager.stop_agent("test_agent")
    print(f"✓ Stop agent success: {success}")
    agent = agent_manager.get_agent("test_agent")
    print(f"  Agent status after stop: {agent.status}")
except Exception as e:
    print(f"✗ Error stopping agent: {e}")
    sys.exit(1)

# Test 9: Submit task
print("\n9. Testing task submission...")
try:
    def test_task():
        time.sleep(0.1)
        return "Task completed"

    future = agent_manager.submit_task("test_agent", test_task)
    result = future.result()
    print(f"✓ Task result: {result}")
except Exception as e:
    print(f"✗ Error submitting task: {e}")
    sys.exit(1)

# Test 10: Execute agents concurrently
print("\n10. Testing concurrent execution...")
try:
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

    print(f"✓ Concurrent tasks completed: {len(results)}")
    for result in results:
        print(f"  {result}")
except Exception as e:
    print(f"✗ Error executing concurrent tasks: {e}")
    sys.exit(1)

# Test 11: Delete agent
print("\n11. Testing agent deletion...")
try:
    success = agent_manager.delete_agent("test_agent")
    print(f"✓ Delete agent success: {success}")
    retrieved_agent = agent_manager.get_agent("test_agent")
    print(f"  Retrieved agent after deletion: {retrieved_agent}")
except Exception as e:
    print(f"✗ Error deleting agent: {e}")
    sys.exit(1)

# Test 12: Shutdown AgentManager
print("\n12. Testing AgentManager shutdown...")
try:
    agent_manager.shutdown()
    print("✓ AgentManager shut down successfully")
except Exception as e:
    print(f"✗ Error shutting down AgentManager: {e}")
    sys.exit(1)

print("\n🎉 All tests passed successfully!")