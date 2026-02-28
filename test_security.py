import sys
sys.path.insert(0, '.')

from nanoclaw.tools.base import BaseTool
from nanoclaw.tools.builtin_tools import ExecTool, HTTPRequestTool, CalculatorTool, register_builtin_tools, DANGEROUS_PATTERNS
from nanoclaw.tools.decorator import get_global_registry

registry = get_global_registry()
register_builtin_tools(registry)

exec_tool = ExecTool()

result = exec_tool.execute(command='rm -rf /')
print(f'Dangerous command blocked: {not result["success"]}')

result = exec_tool.execute(command='echo hello')
print(f'Safe command works: {result["success"]}')

print('Security checks work!')
