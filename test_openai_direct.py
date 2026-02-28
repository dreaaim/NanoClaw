"""Direct test for OpenAI client"""

import sys
import os

# 直接导入openai.py文件，避免通过nanoclaw.__init__导入
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'nanoclaw', 'model')))
from openai import OpenAIClient, OpenAISession, OpenAICache

print("Testing OpenAI client initialization...")

# Test 1: OpenAIClient initialization
try:
    client = OpenAIClient("test-api-key")
    print("✓ OpenAIClient initialized successfully")
except Exception as e:
    print(f"✗ OpenAIClient initialization failed: {e}")

# Test 2: OpenAISession initialization
try:
    client = OpenAIClient("test-api-key")
    session = OpenAISession(client, "gpt-3.5-turbo")
    print("✓ OpenAISession initialized successfully")
except Exception as e:
    print(f"✗ OpenAISession initialization failed: {e}")

# Test 3: OpenAICache initialization
try:
    cache = OpenAICache()
    print("✓ OpenAICache initialized successfully")
except Exception as e:
    print(f"✗ OpenAICache initialization failed: {e}")

# Test 4: Session message handling
try:
    client = OpenAIClient("test-api-key")
    session = OpenAISession(client, "gpt-3.5-turbo")
    session.add_message("user", "Hello")
    messages = session.get_messages()
    print(f"✓ Session message handling: {len(messages)} message(s) added")
except Exception as e:
    print(f"✗ Session message handling failed: {e}")

# Test 5: Cache functionality
try:
    cache = OpenAICache()
    model = "gpt-3.5-turbo"
    messages = [{"role": "user", "content": "Test"}]
    response = {"text": "Test response"}
    cache.set(model, messages, response)
    cached_response = cache.get(model, messages)
    print(f"✓ Cache functionality: {'Cache hit' if cached_response else 'Cache miss'}")
except Exception as e:
    print(f"✗ Cache functionality failed: {e}")

print("\nBasic tests completed!")