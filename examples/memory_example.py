"""
Agent Memory Module Example
============================

This example demonstrates how to use the Agent Memory module in NanoClaw.
The memory module provides short-term and long-term memory capabilities
with semantic search powered by mem0.

Run: python examples/memory_example.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nanoclaw.agent.memory import AgentMemory
from nanoclaw.agent.memory.short_term import ShortTermMemory
from nanoclaw.agent.memory.long_term import LongTermMemory
from nanoclaw.agent.memory.mem0_client import FallbackMemoryStore


def print_section(title):
    """Print a section header"""
    print()
    print("=" * 60)
    print(f"  {title}")
    print("=" * 60)


def example_basic_usage():
    """Example 1: Basic memory usage"""
    print_section("Example 1: Basic Memory Usage")

    memory = AgentMemory(use_fallback=True)

    print("\n1. Adding short-term memory...")
    memory.add_short_term_memory({
        "content": "User asked: What is Python?",
        "agent_id": "assistant_01",
        "session_id": "session_001"
    })
    memory.add_short_term_memory({
        "content": "Response: Python is a high-level programming language",
        "agent_id": "assistant_01",
        "session_id": "session_001"
    })
    print("   Added 2 short-term memories")

    print("\n2. Getting short-term memories...")
    short_memories = memory.get_short_term_memory(limit=10)
    print(f"   Retrieved {len(short_memories)} memories")
    for m in short_memories:
        print(f"   - {m['content'][:50]}...")

    print("\n3. Adding long-term memory...")
    memory.add_long_term_memory("user_preference", "prefers_dark_mode")
    print("   Added long-term memory: user_preference = prefers_dark_mode")

    print("\n4. Getting long-term memory...")
    value = memory.get_long_term_memory("user_preference")
    print(f"   Retrieved: {value}")

    print("\n5. Searching memories...")
    results = memory.search_memory("Python")
    print(f"   Found {len(results)} results for 'Python'")


def example_memory_limits():
    """Example 2: Memory limits and automatic cleanup"""
    print_section("Example 2: Memory Limits")

    memory = AgentMemory(use_fallback=True, short_term_limit=5)
    print(f"\nCreated memory with limit: {memory.short_term_limit}")

    print("\nAdding 10 memories (limit is 5)...")
    for i in range(10):
        memory.add_short_term_memory({"content": f"Memory item {i}"})

    stats = memory.get_memory_stats()
    print(f"   Current count: {stats['short_term_count']}")
    print(f"   Limit: {stats['short_term_limit']}")
    print(f"   Is full: {stats['short_term_full']}")

    memories = memory.get_short_term_memory(limit=10)
    print(f"   Remaining memories: {len(memories)}")


def example_semantic_search():
    """Example 3: Semantic search"""
    print_section("Example 3: Semantic Search")

    memory = AgentMemory(use_fallback=True)

    print("\nAdding various memories...")
    memories_data = [
        "Python is a programming language for general-purpose programming",
        "JavaScript is a language primarily used for web development",
        "The capital of France is Paris",
        "Machine learning is a subset of artificial intelligence",
        "Docker is a platform for containerized applications"
    ]

    for content in memories_data:
        memory.add_short_term_memory({"content": content})

    print("   Added 5 memories")

    print("\nSearching for 'programming'...")
    results = memory.search_memory("programming")
    print(f"   Found {len(results)} results:")
    for r in results:
        print(f"   - {r['content'][:60]}...")

    print("\nSearching for 'web'...")
    results = memory.search_memory("web")
    print(f"   Found {len(results)} results:")
    for r in results:
        print(f"   - {r['content'][:60]}...")


def example_memory_types():
    """Example 4: Filter by memory type"""
    print_section("Example 4: Filter by Memory Type")

    memory = AgentMemory(use_fallback=True)

    print("\nAdding short-term memories...")
    memory.add_short_term_memory({"content": "Short term: conversation about AI"})
    memory.add_short_term_memory({"content": "Short term: user asked about ML"})

    print("\nAdding long-term memories...")
    memory.add_long_term_memory("fact_ai", "AI stands for Artificial Intelligence")
    memory.add_long_term_memory("fact_ml", "ML stands for Machine Learning")

    print("\nSearching all memories...")
    all_results = memory.search_memory("AI")
    print(f"   Found {len(all_results)} results")

    print("\nSearching only short-term memories...")
    short_results = memory.search_memory("AI", memory_type="short_term")
    print(f"   Found {len(short_results)} short-term results")

    print("\nSearching only long-term memories...")
    long_results = memory.search_memory("AI", memory_type="long_term")
    print(f"   Found {len(long_results)} long-term results")


def example_clear_memory():
    """Example 5: Clear memories"""
    print_section("Example 5: Clear Memories")

    memory = AgentMemory(use_fallback=True)

    print("\nAdding test memories...")
    memory.add_short_term_memory({"content": "Temporary data 1"})
    memory.add_short_term_memory({"content": "Temporary data 2"})
    memory.add_long_term_memory("persistent", "Important data")

    print(f"   Short-term count: {len(memory.get_short_term_memory())}")

    print("\nClearing short-term memory...")
    memory.clear_short_term_memory()
    print(f"   Short-term count after clear: {len(memory.get_short_term_memory())}")

    print("\nClearing long-term memory...")
    memory.clear_long_term_memory()
    print(f"   Long-term memory: {memory.get_long_term_memory('persistent')}")


def example_with_agent():
    """Example 6: Using memory with Agent"""
    print_section("Example 6: Using Memory with Agent")

    from nanoclaw.agent.manager import AgentManager

    print("\nCreating agent with memory...")
    manager = AgentManager()
    agent = manager.create_agent("assistant", "assistant")

    print(f"   Agent ID: {agent.agent_id}")
    print(f"   Has memory: {agent.memory is not None}")

    print("\nAdding conversation to memory...")
    agent.memory.add_short_term_memory({
        "content": "User: Hello, I like programming",
        "session_id": "chat_001"
    })
    agent.memory.add_short_term_memory({
        "content": "Assistant: Great! What language do you prefer?",
        "session_id": "chat_001"
    })

    recent = agent.memory.get_short_term_memory(limit=10)
    print(f"   Conversation length: {len(recent)} messages")

    print("\nSaving user preference to long-term memory...")
    agent.memory.add_long_term_memory("language_preference", "Python")

    pref = agent.memory.get_long_term_memory("language_preference")
    print(f"   Saved preference: {pref}")


def example_standalone_components():
    """Example 7: Using standalone components"""
    print_section("Example 7: Standalone Components")

    print("\n1. Using ShortTermMemory directly...")
    stm = ShortTermMemory(limit=10)
    stm.add("First message", agent_id="agent1")
    stm.add("Second message", agent_id="agent1")
    print(f"   Messages: {stm.size()}")
    print(f"   Recent: {[m.content for m in stm.get(limit=5)]}")

    print("\n2. Using LongTermMemory directly...")
    ltm = LongTermMemory(use_fallback=True)
    ltm.add("Important fact: Water boils at 100C", agent_id="agent1")
    results = ltm.search("boiling")
    print(f"   Search results: {len(results)}")

    print("\n3. Using FallbackMemoryStore directly...")
    store = FallbackMemoryStore()
    from nanoclaw.agent.memory.base import MemoryEntry, MemoryType
    entry = MemoryEntry(
        id="test1",
        content="Test memory",
        memory_type=MemoryType.SHORT_TERM
    )
    store.add(entry)
    retrieved = store.get("test1")
    print(f"   Stored and retrieved: {retrieved.content}")


def main():
    """Run all examples"""
    print()
    print("#" * 60)
    print("#  NanoClaw Agent Memory Module Examples")
    print("#" * 60)

    try:
        example_basic_usage()
        example_memory_limits()
        example_semantic_search()
        example_memory_types()
        example_clear_memory()
        example_with_agent()
        example_standalone_components()

        print()
        print("#" * 60)
        print("#  All Examples Completed Successfully!")
        print("#" * 60)
        print()

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
