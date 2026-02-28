#!/usr/bin/env python
import sys
sys.path.insert(0, 'd:\\project\\opensource\\NanoClaw')

exec(open('d:\\project\\opensource\\NanoClaw\\nanoclaw\\sandbox\\config.py').read())

c = SandboxConfig()
print('Default config loaded successfully')
print('Docker image:', c.docker_image)
print('Memory limit:', c.memory_limit)
print('Timeout:', c.timeout)
print('Enabled:', c.enabled)
print('Network mode:', c.docker_network_mode)
print('Cap drop:', c.cap_drop)
print()
print('Example YAML:')
print(SandboxConfig.get_example_yaml())
