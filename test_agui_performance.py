import asyncio
import httpx
import time

async def test_agui_performance():
    """测试 AG-UI 服务器性能"""
    url = "http://127.0.0.1:8888/"
    payload = {
        "messages": [
            {"role": "user", "content": "Hello, how are you?"}
        ]
    }
    
    start_time = time.time()
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        async with client.stream(
            "POST",
            url,
            json=payload,
            headers={"Accept": "text/event-stream"}
        ) as response:
            print(f"Response status: {response.status_code}")
            print(f"Connection time: {time.time() - start_time:.4f} seconds")
            
            event_start_time = None
            first_event_received = False
            
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if not first_event_received:
                        first_event_received = True
                        event_start_time = time.time()
                        print(f"First event received in: {event_start_time - start_time:.4f} seconds")
                    print(f"Received: {data[:100]}...")
    
    total_time = time.time() - start_time
    print(f"\nTotal response time: {total_time:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(test_agui_performance())
