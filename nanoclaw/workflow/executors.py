from __future__ import annotations

import asyncio
import uuid
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional

from .engine import WorkflowContext
from .events import WorkflowEventListener
from .models import Node, NodeType


class BaseExecutor(ABC):
    def __init__(
        self,
        event_listener: Optional[WorkflowEventListener] = None,
    ):
        self.event_listener = event_listener or WorkflowEventListener()

    @abstractmethod
    async def execute(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        pass

    async def pre_execute(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> None:
        pass

    async def post_execute(
        self,
        context: WorkflowContext,
        node: Node,
        output: Dict[str, Any],
    ) -> None:
        pass


class AgentExecutor(BaseExecutor):
    def __init__(
        self,
        agent_manager: Optional[Any] = None,
        event_listener: Optional[WorkflowEventListener] = None,
    ):
        super().__init__(event_listener)
        self._agent_manager = agent_manager
        self._execution_handlers: Dict[str, Callable[..., Any]] = {}

    def set_agent_manager(self, agent_manager: Any) -> None:
        self._agent_manager = agent_manager

    def register_execution_handler(
        self, agent_type: str, handler: Callable[..., Any]
    ) -> None:
        self._execution_handlers[agent_type] = handler

    async def execute(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        await self.pre_execute(context, node)

        agent_id = node.config.get("agent_id", node.id)
        agent_type = node.config.get("agent_type", "default")

        inputs = self._prepare_inputs(context, node)

        output = await self._execute_agent(agent_id, agent_type, inputs, context, node)

        await self.post_execute(context, node, output)

        return output

    async def _execute_agent(
        self,
        agent_id: str,
        agent_type: str,
        inputs: Dict[str, Any],
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        handler = self._execution_handlers.get(agent_type)
        if handler:
            return await handler(context, node, inputs)

        if self._agent_manager:
            return await self._execute_with_agent_manager(
                agent_id, agent_type, inputs, context, node
            )

        return await self._fallback_execute(agent_id, agent_type, inputs, context, node)

    async def _execute_with_agent_manager(
        self,
        agent_id: str,
        agent_type: str,
        inputs: Dict[str, Any],
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        try:
            agent = self._agent_manager.get_agent(agent_id)
            if not agent:
                agent = self._agent_manager.create_agent(
                    agent_id=agent_id,
                    agent_type=agent_type,
                    config=node.config.get("config", {}),
                )

            self._agent_manager.start_agent(agent_id)

            task_input = {
                "inputs": inputs,
                "context": context.data,
                "node_id": node.id,
            }

            result = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self._agent_manager.submit_task(agent_id, self._run_agent_task, agent, task_input)
            )

            if asyncio.iscoroutine(result):
                result = await result

            return {
                "status": "success",
                "agent_id": agent_id,
                "result": result,
            }

        except Exception as e:
            return {
                "status": "error",
                "agent_id": agent_id,
                "error": str(e),
            }

    def _run_agent_task(self, agent: Any, task_input: Dict[str, Any]) -> Any:
        if agent.ms_agent:
            try:
                return agent.ms_agent.run(task_input)
            except Exception as e:
                return {"error": str(e)}
        return {"message": "Agent executed in fallback mode", "input": task_input}

    async def _fallback_execute(
        self,
        agent_id: str,
        agent_type: str,
        inputs: Dict[str, Any],
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        await asyncio.sleep(0.01)

        return {
            "status": "success",
            "agent_id": agent_id,
            "agent_type": agent_type,
            "inputs": inputs,
            "message": "Agent executed in fallback mode",
        }

    def _prepare_inputs(
        self, context: WorkflowContext, node: Node
    ) -> Dict[str, Any]:
        inputs = dict(node.inputs)

        for key, value in inputs.items():
            if isinstance(value, str) and value.startswith("${"):
                var_path = value[2:-1]
                inputs[key] = self._resolve_variable(context, var_path)

        return inputs

    def _resolve_variable(self, context: WorkflowContext, path: str) -> Any:
        parts = path.split(".")
        value = context.data

        for part in parts:
            if isinstance(value, dict):
                value = value.get(part)
            else:
                return None

        return value


class LogicExecutor(BaseExecutor):
    def __init__(
        self,
        event_listener: Optional[WorkflowEventListener] = None,
    ):
        super().__init__(event_listener)
        self._logic_handlers: Dict[str, Callable[..., Any]] = {}

    def register_logic_handler(
        self, logic_type: str, handler: Callable[..., Any]
    ) -> None:
        self._logic_handlers[logic_type] = handler

    async def execute(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        await self.pre_execute(context, node)

        logic_type = node.config.get("logic_type", "default")
        inputs = self._prepare_inputs(context, node)

        handler = self._logic_handlers.get(logic_type)
        if handler:
            output = await handler(context, node, inputs)
        else:
            output = await self._default_execute(logic_type, inputs, context, node)

        await self.post_execute(context, node, output)

        return output

    async def _default_execute(
        self,
        logic_type: str,
        inputs: Dict[str, Any],
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        if logic_type == "transform":
            return self._execute_transform(inputs, node.config)
        elif logic_type == "aggregate":
            return self._execute_aggregate(inputs, node.config)
        elif logic_type == "filter":
            return self._execute_filter(inputs, node.config)
        elif logic_type == "map":
            return self._execute_map(inputs, node.config)
        else:
            return inputs

    def _execute_transform(
        self, inputs: Dict[str, Any], config: Dict[str, Any]
    ) -> Dict[str, Any]:
        transform_func = config.get("transform_func")
        if transform_func:
            try:
                result = eval(transform_func, {"__builtins__": {}}, {"input": inputs})
                return result if isinstance(result, dict) else {"result": result}
            except Exception as e:
                return {"error": str(e)}
        return inputs

    def _execute_aggregate(
        self, inputs: Dict[str, Any], config: Dict[str, Any]
    ) -> Dict[str, Any]:
        aggregate_keys = config.get("aggregate_keys", [])
        result = {}

        for key in aggregate_keys:
            if key in inputs:
                value = inputs[key]
                if isinstance(value, list):
                    result[key] = {
                        "count": len(value),
                        "sum": sum(v for v in value if isinstance(v, (int, float))),
                        "avg": sum(v for v in value if isinstance(v, (int, float))) / len(value)
                        if value
                        else 0,
                    }

        return result

    def _execute_filter(
        self, inputs: Dict[str, Any], config: Dict[str, Any]
    ) -> Dict[str, Any]:
        filter_key = config.get("filter_key")
        filter_condition = config.get("filter_condition")

        if filter_key and filter_condition:
            try:
                filtered = {}
                for k, v in inputs.items():
                    if k == filter_key:
                        local_vars = {"value": v}
                        if eval(filter_condition, {"__builtins__": {}}, local_vars):
                            filtered[k] = v
                    else:
                        filtered[k] = v
                return filtered
            except Exception as e:
                return {"error": str(e)}

        return inputs

    def _execute_map(
        self, inputs: Dict[str, Any], config: Dict[str, Any]
    ) -> Dict[str, Any]:
        map_func = config.get("map_func")
        if map_func:
            try:
                result = {}
                for k, v in inputs.items():
                    local_vars = {"key": k, "value": v}
                    mapped = eval(map_func, {"__builtins__": {}}, local_vars)
                    result[k] = mapped
                return result
            except Exception as e:
                return {"error": str(e)}
        return inputs

    def _prepare_inputs(
        self, context: WorkflowContext, node: Node
    ) -> Dict[str, Any]:
        inputs = dict(node.inputs)
        inputs.update(context.data)
        return inputs


class ConditionExecutor(BaseExecutor):
    def __init__(
        self,
        event_listener: Optional[WorkflowEventListener] = None,
    ):
        super().__init__(event_listener)
        self._condition_handlers: Dict[str, Callable[..., Any]] = {}

    def register_condition_handler(
        self, condition_type: str, handler: Callable[..., Any]
    ) -> None:
        self._condition_handlers[condition_type] = handler

    async def execute(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        await self.pre_execute(context, node)

        condition_type = node.config.get("condition_type", "simple")
        inputs = self._prepare_inputs(context, node)

        handler = self._condition_handlers.get(condition_type)
        if handler:
            result = await handler(context, node, inputs)
        else:
            result = await self._evaluate_condition(condition_type, inputs, node.config)

        output = {
            "condition_met": result,
            "inputs": inputs,
        }

        await self.post_execute(context, node, output)

        return output

    async def _evaluate_condition(
        self,
        condition_type: str,
        inputs: Dict[str, Any],
        config: Dict[str, Any],
    ) -> bool:
        if condition_type == "simple":
            return self._evaluate_simple_condition(inputs, config)
        elif condition_type == "complex":
            return self._evaluate_complex_condition(inputs, config)
        elif condition_type == "regex":
            return self._evaluate_regex_condition(inputs, config)
        else:
            return False

    def _evaluate_simple_condition(
        self, inputs: Dict[str, Any], config: Dict[str, Any]
    ) -> bool:
        condition_expr = config.get("condition")
        if not condition_expr:
            return True

        try:
            local_vars = {"inputs": inputs, "data": inputs}
            result = eval(condition_expr, {"__builtins__": {}}, local_vars)
            return bool(result)
        except Exception:
            return False

    def _evaluate_complex_condition(
        self, inputs: Dict[str, Any], config: Dict[str, Any]
    ) -> bool:
        conditions = config.get("conditions", [])
        operator = config.get("operator", "and")

        if not conditions:
            return True

        results = []
        for cond in conditions:
            try:
                local_vars = {"inputs": inputs, "data": inputs}
                result = eval(cond, {"__builtins__": {}}, local_vars)
                results.append(bool(result))
            except Exception:
                results.append(False)

        if operator == "and":
            return all(results)
        elif operator == "or":
            return any(results)
        else:
            return False

    def _evaluate_regex_condition(
        self, inputs: Dict[str, Any], config: Dict[str, Any]
    ) -> bool:
        import re

        pattern = config.get("pattern")
        field = config.get("field")

        if not pattern or not field:
            return False

        try:
            value = inputs.get(field, "")
            return bool(re.match(pattern, str(value)))
        except Exception:
            return False

    def _prepare_inputs(
        self, context: WorkflowContext, node: Node
    ) -> Dict[str, Any]:
        inputs = dict(node.inputs)
        inputs.update(context.data)

        if context.current_node:
            current_state = context.node_states.get(context.current_node)
            if current_state:
                inputs["outputs"] = current_state.outputs

        return inputs


class ParallelExecutor(BaseExecutor):
    def __init__(
        self,
        max_concurrency: int = 5,
        event_listener: Optional[WorkflowEventListener] = None,
    ):
        super().__init__(event_listener)
        self._max_concurrency = max_concurrency
        self._node_handlers: Dict[str, Callable[..., Any]] = {}

    def register_node_handler(
        self, node_id: str, handler: Callable[..., Any]
    ) -> None:
        self._node_handlers[node_id] = handler

    async def execute(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        await self.pre_execute(context, node)

        parallel_nodes = node.config.get("nodes", [])
        inputs = self._prepare_inputs(context, node)

        outputs = await self._execute_parallel(
            parallel_nodes, inputs, context, node
        )

        await self.post_execute(context, node, outputs)

        return outputs

    async def _execute_parallel(
        self,
        node_configs: List[Dict[str, Any]],
        inputs: Dict[str, Any],
        context: WorkflowContext,
        parent_node: Node,
    ) -> Dict[str, Any]:
        semaphore = asyncio.Semaphore(self._max_concurrency)

        async def execute_with_semaphore(node_config: Dict[str, Any]) -> Dict[str, Any]:
            async with semaphore:
                node_id = node_config.get("id")
                node_type = node_config.get("type", "logic")

                handler = self._node_handlers.get(node_id)
                if handler:
                    return await handler(context, node_config, inputs)

                node_inputs = node_config.get("inputs", {})
                node_inputs.update(inputs)

                await asyncio.sleep(0.01)

                return {
                    "node_id": node_id,
                    "node_type": node_type,
                    "status": "completed",
                    "inputs": node_inputs,
                }

        tasks = [execute_with_semaphore(config) for config in node_configs]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        outputs = {"results": []}
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                outputs["results"].append({
                    "node_id": node_configs[i].get("id"),
                    "status": "error",
                    "error": str(result),
                })
            else:
                outputs["results"].append(result)

        outputs["count"] = len(outputs["results"])
        outputs["successful"] = sum(
            1 for r in outputs["results"] if r.get("status") == "completed"
        )

        return outputs

    def _prepare_inputs(
        self, context: WorkflowContext, node: Node
    ) -> Dict[str, Any]:
        inputs = dict(node.inputs)
        inputs.update(context.data)
        return inputs


class CompositeExecutor(BaseExecutor):
    def __init__(
        self,
        event_listener: Optional[WorkflowEventListener] = None,
    ):
        super().__init__(event_listener)
        self._executors: Dict[NodeType, BaseExecutor] = {}

    def register_executor(self, node_type: NodeType, executor: BaseExecutor) -> None:
        self._executors[node_type] = executor

    def get_executor(self, node_type: NodeType) -> Optional[BaseExecutor]:
        return self._executors.get(node_type)

    async def execute(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        executor = self.get_executor(node.type)
        if not executor:
            raise ValueError(f"No executor registered for node type: {node.type}")

        return await executor.execute(context, node)

    async def pre_execute(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> None:
        pass

    async def post_execute(
        self,
        context: WorkflowContext,
        node: Node,
        output: Dict[str, Any],
    ) -> None:
        pass


def create_executor(
    node_type: NodeType,
    agent_manager: Optional[Any] = None,
    event_listener: Optional[WorkflowEventListener] = None,
) -> BaseExecutor:
    if node_type == NodeType.AGENT:
        return AgentExecutor(agent_manager=agent_manager, event_listener=event_listener)
    elif node_type == NodeType.LOGIC:
        return LogicExecutor(event_listener=event_listener)
    elif node_type == NodeType.CONDITION:
        return ConditionExecutor(event_listener=event_listener)
    elif node_type == NodeType.PARALLEL:
        return ParallelExecutor(event_listener=event_listener)
    else:
        return BaseExecutor(event_listener=event_listener)
