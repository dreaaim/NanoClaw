"""Test concurrent execution model"""

import time
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath("."))

from nanoclaw.agent import AgentManager
from nanoclaw.task import Task, TaskPriority

def test_task_func(agent_id, task_id, duration=1):
    """Test task function"""
    print(f"Task {task_id} starting on agent {agent_id}")
    time.sleep(duration)
    print(f"Task {task_id} completed on agent {agent_id}")
    return f"Task {task_id} result from agent {agent_id}"

def test_failed_task(agent_id, task_id):
    """Test failed task"""
    print(f"Task {task_id} starting on agent {agent_id}")
    time.sleep(0.5)
    raise Exception(f"Task {task_id} failed on agent {agent_id}")

print("Testing concurrent execution model...")

# Test 1: Create AgentManager
print("\n1. Testing AgentManager creation...")
try:
    agent_manager = AgentManager(max_workers=5)
    print("✓ AgentManager created successfully")
except Exception as e:
    print(f"✗ Error creating AgentManager: {e}")
    sys.exit(1)

# Test 2: Create agents
print("\n2. Testing agent creation...")
try:
    agent_ids = []
    for i in range(3):
        agent_id = f"agent_{i}"
        agent = agent_manager.create_agent(agent_id, "test_type")
        agent_ids.append(agent_id)
        print(f"✓ Agent created: {agent_id}")
except Exception as e:
    print(f"✗ Error creating agents: {e}")
    sys.exit(1)

# Test 3: Start agents
print("\n3. Testing agent startup...")
try:
    for agent_id in agent_ids:
        agent_manager.start_agent(agent_id)
        print(f"✓ Agent started: {agent_id}")
    # Wait for agents to start
    time.sleep(0.5)
except Exception as e:
    print(f"✗ Error starting agents: {e}")
    sys.exit(1)

# Test 4: Add tasks
print("\n4. Testing task addition...")
try:
    task_ids = []
    # Add high priority task
    task_id1 = agent_manager.add_task_with_func(
        test_task_func, agent_ids[0], "task_1", 2, 
        name="High priority task",
        priority=TaskPriority.HIGH,
        agent_id=agent_ids[0]
    )
    task_ids.append(task_id1)
    print(f"✓ High priority task added: {task_id1}")
    
    # Add medium priority tasks
    for i in range(2, 5):
        task_id = agent_manager.add_task_with_func(
            test_task_func, agent_ids[(i-2) % 3], f"task_{i}", 1,
            name=f"Medium priority task {i}",
            priority=TaskPriority.MEDIUM
        )
        task_ids.append(task_id)
        print(f"✓ Medium priority task added: {task_id}")
    
    # Add low priority task
    task_id5 = agent_manager.add_task_with_func(
        test_task_func, agent_ids[2], "task_5", 1,
        name="Low priority task",
        priority=TaskPriority.LOW,
        agent_id=agent_ids[2]
    )
    task_ids.append(task_id5)
    print(f"✓ Low priority task added: {task_id5}")
    
    # Add a task that will fail
    task_id6 = agent_manager.add_task_with_func(
        test_failed_task, agent_ids[1], "task_6",
        name="Failed task",
        priority=TaskPriority.MEDIUM,
        agent_id=agent_ids[1]
    )
    task_ids.append(task_id6)
    print(f"✓ Failed task added: {task_id6}")
except Exception as e:
    print(f"✗ Error adding tasks: {e}")
    sys.exit(1)

# Test 5: Monitor task execution
print("\n5. Monitoring task execution...")
try:
    # Wait for tasks to complete
    time.sleep(5)
    
    # Get task stats
    stats = agent_manager.get_task_stats()
    print(f"\nTask statistics:")
    print(f"  Pending: {stats.get('pending', 0)}")
    print(f"  Running: {stats.get('running', 0)}")
    print(f"  Completed: {stats.get('completed', 0)}")
    print(f"  Failed: {stats.get('failed', 0)}")
    print(f"  Cancelled: {stats.get('cancelled', 0)}")
    
    # Check task statuses
    print("\nTask statuses:")
    for task_id in task_ids:
        task = agent_manager.get_task(task_id)
        if task:
            print(f"  Task {task_id}: {task.status.value}")
            if task.result:
                print(f"    Result: {task.result}")
            if task.error:
                print(f"    Error: {task.error}")
except Exception as e:
    print(f"✗ Error monitoring tasks: {e}")
    sys.exit(1)

# Test 6: Test task cancellation
print("\n6. Testing task cancellation...")
try:
    # Add a task that will take a long time
    long_task_id = agent_manager.add_task_with_func(
        test_task_func, agent_ids[0], "long_task", 10,
        name="Long running task",
        priority=TaskPriority.MEDIUM,
        agent_id=agent_ids[0]
    )
    print(f"✓ Long running task added: {long_task_id}")
    
    # Wait a bit for it to start
    time.sleep(1)
    
    # Cancel the task
    cancelled = agent_manager.cancel_task(long_task_id)
    if cancelled:
        print(f"✓ Task cancelled: {long_task_id}")
    else:
        print(f"✗ Failed to cancel task: {long_task_id}")
    
    # Check task status
    task = agent_manager.get_task(long_task_id)
    if task:
        print(f"  Task status after cancellation: {task.status.value}")
except Exception as e:
    print(f"✗ Error testing task cancellation: {e}")
    sys.exit(1)

# Test 7: Shutdown
print("\n7. Testing shutdown...")
try:
    agent_manager.shutdown()
    print("✓ AgentManager shutdown successfully")
except Exception as e:
    print(f"✗ Error shutting down: {e}")
    sys.exit(1)

print("\nAll tests completed successfully!")