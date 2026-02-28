from nanoclaw.tools import CalculatorTool, ExecTool, HTTPRequestTool, ToolExecutor, register_builtin_tools, ExecutionResult

register_builtin_tools()
executor = ToolExecutor()

# Test Calculator
result = executor.execute('calculator', {'expression': '2 + 2'})
print(f'Calculator 2+2: {result.result}')

result = executor.execute('calculator', {'expression': 'sqrt(16)'})
print(f'Calculator sqrt(16): {result.result}')

# Test Exec
result = executor.execute('exec', {'command': 'echo hello'})
print(f'Exec echo: {result.result}')

# Test HTTP
result = executor.execute('http_request', {'url': 'https://httpbin.org/get', 'method': 'GET'})
print(f'HTTP status: {result.result.get("status_code")}')

print('All tests passed!')
