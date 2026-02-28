import pytest
from nanoclaw import NanoClaw

def test_nanoclaw():
    """Test NanoClaw class"""
    claw = NanoClaw()
    result = claw.do_something()
    assert result == "Hello from NanoClaw!"