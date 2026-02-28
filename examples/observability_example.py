"""
OpenTelemetry Observability Examples

This module demonstrates how to use the NanoClaw observability module
for distributed tracing, metrics collection, and logging with trace context.

Run this example with:
    python examples/observability_example.py

Or run specific examples:
    python -c "from examples.observability_example import example_1_basic_tracing; example_1_basic_tracing()"
"""

import time
import asyncio
import os
import sys
from typing import Dict, Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nanoclaw.observability.tracing import Tracing
from nanoclaw.observability.metrics import Metrics
from nanoclaw.observability.logging import Logging
from nanoclaw.observability.decorators import trace, monitor, log
from nanoclaw.observability.config import ObservabilityConfig, load_config, init_from_config


def example_1_basic_tracing():
    """
    Example 1: Basic Tracing
    Demonstrates how to create and manage spans manually.
    """
    print("\n" + "=" * 50)
    print("Example 1: Basic Tracing")
    print("=" * 50)

    tracing = Tracing()
    tracing.init_console_exporter()

    with tracing.start_span("example_span") as span:
        tracing.add_attribute(span, "key", "value")
        tracing.add_attribute(span, "user_id", "user_12345")
        tracing.add_event(span, "event_name", {"data": "test"})
        time.sleep(0.1)

    print("✓ Basic tracing example completed")


def example_2_exporter_configuration():
    """
    Example 2: Exporter Configuration
    Shows how to configure different exporters.
    """
    print("\n" + "=" * 50)
    print("Example 2: Exporter Configuration")
    print("=" * 50)

    tracing = Tracing()
    metrics = Metrics()

    config = {
        "console": {}
    }

    tracing.configure(config)
    metrics.configure(config)

    print("✓ Console exporter configured for both tracing and metrics")


def example_3_metrics():
    """
    Example 3: Metrics Collection
    Demonstrates creating and using counters and histograms.
    """
    print("\n" + "=" * 50)
    print("Example 3: Metrics Collection")
    print("=" * 50)

    metrics = Metrics()
    metrics.init_console_exporter()

    counter = metrics.create_counter(
        name="example_counter",
        description="An example counter for demonstration"
    )

    histogram = metrics.create_histogram(
        name="example_histogram",
        description="An example histogram for demonstration"
    )

    counter.add(1, {"label": "value1"})
    counter.add(1, {"label": "value2", "type": "demo"})
    histogram.record(0.5, {"label": "value1"})
    histogram.record(1.2, {"label": "value2"})
    histogram.record(2.5, {"label": "slow_operation"})

    print("✓ Metrics example completed")


def example_4_logging():
    """
    Example 4: Logging with Trace Context
    Shows how logging integrates with OpenTelemetry trace context.
    """
    print("\n" + "=" * 50)
    print("Example 4: Logging with Trace Context")
    print("=" * 50)

    logging = Logging()

    logging.info("Info message without trace context")
    logging.debug("Debug message without trace context")
    logging.warning("Warning message without trace context")
    logging.error("Error message without trace context")

    trace_id = logging.get_current_trace_id()
    span_id = logging.get_current_span_id()

    print(f"Trace ID (no context): {trace_id}")
    print(f"Span ID (no context): {span_id}")

    print("✓ Logging example completed")


def example_5_decorators():
    """
    Example 5: Using Decorators
    Demonstrates the @trace, @monitor, and @log decorators.
    """
    print("\n" + "=" * 50)
    print("Example 5: Using Decorators")
    print("=" * 50)

    tracing = Tracing()
    tracing.init_console_exporter()

    @trace(name="decorated_function", attributes={"custom_attr": "custom_value", "version": "1.0"})
    def my_function():
        time.sleep(0.05)
        return "result"

    @monitor(name="monitored_function", tags={"service": "api", "version": "v1", "env": "test"})
    def my_monitored_function():
        time.sleep(0.05)
        return "monitored_result"

    @log(name="logged_function", log_args=True, log_result=True)
    def my_logged_function(arg1, arg2):
        return arg1 + arg2

    result = my_function()
    print(f"my_function result: {result}")

    result = my_monitored_function()
    print(f"my_monitored_function result: {result}")

    result = my_logged_function(1, 2)
    print(f"my_logged_function result: {result}")

    print("✓ Decorators example completed")


async def example_6_async_decorators():
    """
    Example 6: Async Decorators
    Shows how to use decorators with async functions.
    """
    print("\n" + "=" * 50)
    print("Example 6: Async Decorators")
    print("=" * 50)

    @trace(name="async_function")
    async def my_async_function():
        await asyncio.sleep(0.05)
        return "async_result"

    @trace(name="async_with_attributes", attributes={"async": "true"})
    async def async_with_attributes():
        await asyncio.sleep(0.05)
        return "async_with_attributes_result"

    result = await my_async_function()
    print(f"my_async_function result: {result}")

    result = await async_with_attributes()
    print(f"async_with_attributes result: {result}")

    print("✓ Async decorators example completed")


def example_7_configuration():
    """
    Example 7: Configuration Management
    Demonstrates loading configuration from environment variables or files.
    """
    print("\n" + "=" * 50)
    print("Example 7: Configuration Management")
    print("=" * 50)

    config = load_config()
    print(f"Loaded config from environment: {config}")

    init_from_config({
        "console": {}
    })

    print("✓ Configuration example completed")


def example_8_nested_spans():
    """
    Example 8: Nested Spans
    Shows how to create nested spans for detailed tracing.
    """
    print("\n" + "=" * 50)
    print("Example 8: Nested Spans")
    print("=" * 50)

    tracing = Tracing()
    tracing.init_console_exporter()

    with tracing.start_span("parent_operation") as parent_span:
        tracing.add_attribute(parent_span, "operation", "parent")

        with tracing.start_span("child_operation_1") as child_span:
            tracing.add_attribute(child_span, "operation", "child1")
            time.sleep(0.05)

        with tracing.start_span("child_operation_2") as child_span:
            tracing.add_attribute(child_span, "operation", "child2")
            time.sleep(0.05)

        with tracing.start_span("nested_child") as nested_span:
            tracing.add_attribute(nested_span, "depth", "3")
            time.sleep(0.05)

    print("✓ Nested spans example completed")


def example_9_trace_context_propagation():
    """
    Example 9: Trace Context in Logging
    Demonstrates logging with active trace context.
    """
    print("\n" + "=" * 50)
    print("Example 9: Trace Context in Logging")
    print("=" * 50)

    tracing = Tracing()
    tracing.init_console_exporter()
    logging = Logging()

    with tracing.start_span("logged_operation") as span:
        tracing.add_attribute(span, "operation", "with_logging")

        logging.info("Message within trace context")
        logging.info("Another message with data", user_id="user_123", action="test")

        current_trace = logging.get_current_trace_id()
        current_span = logging.get_current_span_id()

        print(f"Trace ID (with context): {current_trace}")
        print(f"Span ID (with context): {current_span}")

    print("✓ Trace context propagation example completed")


def example_10_full_integration():
    """
    Example 10: Full Integration
    Complete example combining all features.
    """
    print("\n" + "=" * 50)
    print("Example 10: Full Integration")
    print("=" * 50)

    tracing = Tracing()
    tracing.configure({"console": {}})

    metrics = Metrics()
    metrics.configure({"console": {}})

    logging = Logging()
    logging.info("Starting full integration example")

    request_counter = metrics.create_counter(
        name="http_requests_total",
        description="Total HTTP requests"
    )

    request_duration = metrics.create_histogram(
        name="http_request_duration",
        description="HTTP request duration"
    )

    @trace(name="handle_request", attributes={"http.method": "GET", "http.route": "/api/users"})
    @monitor(name="handle_request", tags={"endpoint": "/api/users"})
    def handle_request(user_id: str) -> Dict[str, Any]:
        logging.info(f"Processing request for user: {user_id}")

        request_counter.add(1, {"method": "GET", "status": "200"})

        start_time = time.time()
        result = fetch_user_data(user_id)
        duration = time.time() - start_time

        request_duration.record(duration, {"method": "GET", "endpoint": "/api/users"})

        logging.info(f"Request completed in {duration:.3f}s")
        return result

    def fetch_user_data(user_id: str) -> Dict[str, Any]:
        time.sleep(0.1)
        return {"user_id": user_id, "name": "Test User", "status": "active"}

    result = handle_request("user_12345")
    print(f"Handle request result: {result}")

    print("✓ Full integration example completed")


def example_11_otlp_export():
    """
    Example 11: OTLP Export Configuration
    Shows how to configure OTLP exporter for production use.

    Note: Requires OpenTelemetry Collector running at the specified endpoint.
    """
    print("\n" + "=" * 50)
    print("Example 11: OTLP Export Configuration")
    print("=" * 50)

    tracing = Tracing()
    metrics = Metrics()

    otlp_endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")

    tracing_result = tracing.init_otlp_exporter(
        endpoint=otlp_endpoint,
        insecure=True
    )

    metrics_result = metrics.init_otlp_exporter(
        endpoint=otlp_endpoint,
        interval=60000
    )

    print(f"Tracing OTLP exporter initialized: {tracing_result}")
    print(f"Metrics OTLP exporter initialized: {metrics_result}")
    print(f"OTLP endpoint: {otlp_endpoint}")

    with tracing.start_span("otlp_test_span") as span:
        tracing.add_attribute(span, "test", "otlp_export")
        time.sleep(0.05)

    print("✓ OTLP export example completed")


def example_12_jaeger_export():
    """
    Example 12: Jaeger Export Configuration
    Shows how to configure Jaeger exporter.

    Note: Requires Jaeger agent running.
    """
    print("\n" + "=" * 50)
    print("Example 12: Jaeger Export Configuration")
    print("=" * 50)

    tracing = Tracing()

    jaeger_result = tracing.init_jaeger_exporter(
        agent_host="localhost",
        agent_port=6831
    )

    print(f"Jaeger exporter initialized: {jaeger_result}")

    with tracing.start_span("jaeger_test_span") as span:
        tracing.add_attribute(span, "test", "jaeger_export")
        tracing.add_event(span, "test_event", {"key": "value"})
        time.sleep(0.05)

    print("✓ Jaeger export example completed")


def example_13_config_file():
    """
    Example 13: Configuration from File
    Shows how to load configuration from a file.
    """
    print("\n" + "=" * 50)
    print("Example 13: Configuration from File")
    print("=" * 50)

    import tempfile
    import json

    config_data = {
        "console_exporter": True,
        "otlp": {
            "endpoint": "http://localhost:4317",
            "protocol": "grpc"
        },
        "service_name": "nanoclaw-demo"
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(config_data, f)
        config_file = f.name

    try:
        config = load_config(config_file)
        print(f"Loaded config from file: {config}")

        init_from_config({
            "console": {}
        })

        print("✓ Configuration from file example completed")
    finally:
        os.unlink(config_file)


def run_all_examples():
    """Run all examples in sequence."""
    print("\n" + "=" * 60)
    print("NanoClaw Observability Examples")
    print("=" * 60)
    print("\nThese examples demonstrate the OpenTelemetry integration")
    print("capabilities of the NanoClaw framework.")
    print("=" * 60)

    example_1_basic_tracing()
    example_2_exporter_configuration()
    example_3_metrics()
    example_4_logging()
    example_5_decorators()
    asyncio.run(example_6_async_decorators())
    example_7_configuration()
    example_8_nested_spans()
    example_9_trace_context_propagation()
    example_10_full_integration()

    print("\n" + "=" * 60)
    print("All basic examples completed!")
    print("=" * 60)

    print("\n--- Additional Examples (may require external services) ---")

    example_11_otlp_export()

    example_12_jaeger_export()

    example_13_config_file()

    print("\n" + "=" * 60)
    print("All examples completed successfully!")
    print("=" * 60)


def quick_demo():
    """A quick demonstration of key features."""
    print("\n=== Quick Demo ===\n")

    tracing = Tracing()
    tracing.init_console_exporter()

    metrics = Metrics()
    metrics.init_console_exporter()

    logging = Logging()

    @trace(name="demo_function", attributes={"demo": "true"})
    @monitor(name="demo_function", tags={"type": "demo"})
    @log(name="demo_function", log_args=True, log_result=True)
    def demo_function(x, y):
        counter = metrics.create_counter("demo_counter", "Demo counter")
        counter.add(1, {"demo": "true"})
        return x + y

    result = demo_function(10, 20)
    print(f"Result: {result}\n")


def main():
    """Main entry point."""
    import sys

    if len(sys.argv) > 1:
        command = sys.argv[1].lower()

        if command == "quick" or command == "demo":
            quick_demo()
        elif command == "all":
            run_all_examples()
        elif command.startswith("example_"):
            try:
                example_num = int(command.split("_")[1])
                examples = [
                    example_1_basic_tracing,
                    example_2_exporter_configuration,
                    example_3_metrics,
                    example_4_logging,
                    example_5_decorators,
                    lambda: asyncio.run(example_6_async_decorators()),
                    example_7_configuration,
                    example_8_nested_spans,
                    example_9_trace_context_propagation,
                    example_10_full_integration,
                    example_11_otlp_export,
                    example_12_jaeger_export,
                    example_13_config_file,
                ]

                if 1 <= example_num <= len(examples):
                    examples[example_num - 1]()
                else:
                    print(f"Invalid example number. Use 1-{len(examples)}")
            except (ValueError, IndexError):
                print(f"Invalid command: {command}")
        else:
            print(f"Unknown command: {command}")
            print("Usage: python observability_example.py [quick|all|example_N]")
    else:
        quick_demo()


if __name__ == "__main__":
    main()
