from __future__ import annotations

import asyncio
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional


class OrchestrationMode(Enum):
    SEQUENTIAL = "sequential"
    CONCURRENT = "concurrent"
    HANDOFF = "handoff"
    MAGNETIC = "magnetic"


@dataclass
class AgentInfo:
    id: str
    name: str
    role: str
    capabilities: List[str] = field(default_factory=list)
    config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OrchestrationContext:
    agents: Dict[str, AgentInfo] = field(default_factory=dict)
    messages: List[Dict[str, Any]] = field(default_factory=list)
    shared_context: Dict[str, Any] = field(default_factory=dict)
    current_agent: Optional[str] = None


@dataclass
class OrchestrationResult:
    mode: OrchestrationMode
    results: List[Dict[str, Any]] = field(default_factory=list)
    final_result: Optional[Dict[str, Any]] = None
    execution_time: float = 0.0


class BaseOrchestrator(ABC):
    def __init__(self, context: Optional[OrchestrationContext] = None):
        self._context = context or OrchestrationContext()
        self._agent_handlers: Dict[str, Callable[..., Any]] = {}

    @abstractmethod
    async def orchestrate(
        self,
        task: str,
        agents: List[AgentInfo],
        inputs: Optional[Dict[str, Any]] = None,
    ) -> OrchestrationResult:
        pass

    def register_agent_handler(
        self, agent_id: str, handler: Callable[..., Any]
    ) -> None:
        self._agent_handlers[agent_id] = handler

    def get_context(self) -> OrchestrationContext:
        return self._context

    def set_context(self, context: OrchestrationContext) -> None:
        self._context = context

    async def _execute_agent(
        self,
        agent: AgentInfo,
        task: str,
        inputs: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        self._context.current_agent = agent.id

        handler = self._agent_handlers.get(agent.id)
        if handler:
            result = await handler(agent, task, inputs, self._context)
            if asyncio.iscoroutine(result):
                result = await result
            return result

        return await self._default_agent_execute(agent, task, inputs)

    async def _default_agent_execute(
        self,
        agent: AgentInfo,
        task: str,
        inputs: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        await asyncio.sleep(0.01)

        return {
            "agent_id": agent.id,
            "agent_name": agent.name,
            "agent_role": agent.role,
            "task": task,
            "inputs": inputs or {},
            "status": "completed",
            "output": f"Agent {agent.name} executed task: {task}",
        }


class SequentialOrchestrator(BaseOrchestrator):
    async def orchestrate(
        self,
        task: str,
        agents: List[AgentInfo],
        inputs: Optional[Dict[str, Any]] = None,
    ) -> OrchestrationResult:
        start_time = time.time()
        results: List[Dict[str, Any]] = []

        for agent in agents:
            agent_context = dict(inputs) if inputs else {}
            if results:
                agent_context["previous_result"] = results[-1].get("output")

            result = await self._execute_agent(agent, task, agent_context)
            results.append(result)

            self._context.messages.append({
                "agent_id": agent.id,
                "agent_name": agent.name,
                "result": result,
                "timestamp": datetime.now().isoformat(),
            })

        execution_time = time.time() - start_time

        return OrchestrationResult(
            mode=OrchestrationMode.SEQUENTIAL,
            results=results,
            final_result=results[-1] if results else None,
            execution_time=execution_time,
        )


class ConcurrentOrchestrator(BaseOrchestrator):
    def __init__(
        self,
        context: Optional[OrchestrationContext] = None,
        max_concurrency: int = 10,
    ):
        super().__init__(context)
        self._max_concurrency = max_concurrency

    async def orchestrate(
        self,
        task: str,
        agents: List[AgentInfo],
        inputs: Optional[Dict[str, Any]] = None,
    ) -> OrchestrationResult:
        start_time = time.time()

        async def execute_agent_task(agent: AgentInfo) -> Dict[str, Any]:
            agent_inputs = dict(inputs) if inputs else {}
            return await self._execute_agent(agent, task, agent_inputs)

        semaphore = asyncio.Semaphore(self._max_concurrency)

        async def execute_with_limit(agent: AgentInfo) -> Dict[str, Any]:
            async with semaphore:
                return await execute_agent_task(agent)

        tasks = [execute_with_limit(agent) for agent in agents]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        processed_results: List[Dict[str, Any]] = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    "agent_id": agents[i].id,
                    "agent_name": agents[i].name,
                    "status": "error",
                    "error": str(result),
                })
            else:
                processed_results.append(result)
                self._context.messages.append({
                    "agent_id": agents[i].id,
                    "agent_name": agents[i].name,
                    "result": result,
                    "timestamp": datetime.now().isoformat(),
                })

        execution_time = time.time() - start_time

        return OrchestrationResult(
            mode=OrchestrationMode.CONCURRENT,
            results=processed_results,
            final_result={"aggregated_results": processed_results},
            execution_time=execution_time,
        )


class HandoffOrchestrator(BaseOrchestrator):
    def __init__(
        self,
        context: Optional[OrchestrationContext] = None,
        handoff_condition: Optional[Callable[..., bool]] = None,
    ):
        super().__init__(context)
        self._handoff_condition = handoff_condition or self._default_handoff_condition
        self._handoff_handlers: Dict[str, Callable[..., Optional[str]]] = {}

    def register_handoff_handler(
        self, from_agent: str, handler: Callable[..., Optional[str]]
    ) -> None:
        self._handoff_handlers[from_agent] = handler

    def _default_handoff_condition(
        self,
        current_result: Dict[str, Any],
        next_agent: AgentInfo,
        context: OrchestrationContext,
    ) -> bool:
        return current_result.get("status") == "completed"

    async def orchestrate(
        self,
        task: str,
        agents: List[AgentInfo],
        inputs: Optional[Dict[str, Any]] = None,
    ) -> OrchestrationResult:
        start_time = time.time()
        results: List[Dict[str, Any]] = []
        current_task = task
        current_inputs = dict(inputs) if inputs else {}

        for i, agent in enumerate(agents):
            result = await self._execute_agent(agent, current_task, current_inputs)
            results.append(result)

            self._context.messages.append({
                "agent_id": agent.id,
                "agent_name": agent.name,
                "result": result,
                "timestamp": datetime.now().isoformat(),
            })

            if i < len(agents) - 1:
                next_agent = agents[i + 1]
                should_handoff = self._handoff_condition(result, next_agent, self._context)

                if not should_handoff:
                    break

                handoff_handler = self._handoff_handlers.get(agent.id)
                if handoff_handler:
                    handoff_result = handoff_handler(result, next_agent, self._context)
                    if asyncio.iscoroutine(handoff_result):
                        handoff_result = await handoff_result
                    if handoff_result is None:
                        break
                    current_task = handoff_result.get("task", current_task)
                    current_inputs = handoff_result.get("inputs", current_inputs)
                else:
                    current_task = f"{current_task} (continued)"
                    current_inputs = {
                        **current_inputs,
                        "previous_output": result.get("output"),
                    }

        execution_time = time.time() - start_time

        return OrchestrationResult(
            mode=OrchestrationMode.HANDOFF,
            results=results,
            final_result=results[-1] if results else None,
            execution_time=execution_time,
        )


class MagneticOrchestrator(BaseOrchestrator):
    def __init__(
        self,
        context: Optional[OrchestrationContext] = None,
        max_iterations: int = 5,
    ):
        super().__init__(context)
        self._max_iterations = max_iterations
        self._task_selector: Optional[Callable[..., List[AgentInfo]]] = None

    def register_task_selector(
        self, selector: Callable[..., List[AgentInfo]]
    ) -> None:
        self._task_selector = selector

    def _default_task_selector(
        self,
        task: str,
        available_agents: List[AgentInfo],
        context: OrchestrationContext,
    ) -> List[AgentInfo]:
        if not available_agents:
            return []

        task_lower = task.lower()
        selected = []

        for agent in available_agents:
            if any(cap in task_lower for cap in agent.capabilities):
                selected.append(agent)

        if not selected and available_agents:
            selected = [available_agents[0]]

        return selected

    async def orchestrate(
        self,
        task: str,
        agents: List[AgentInfo],
        inputs: Optional[Dict[str, Any]] = None,
    ) -> OrchestrationResult:
        start_time = time.time()
        results: List[Dict[str, Any]] = []

        available_agents = list(agents)
        current_task = task
        current_inputs = dict(inputs) if inputs else {}

        selector = self._task_selector or self._default_task_selector

        for iteration in range(self._max_iterations):
            if not available_agents:
                break

            selected_agents = selector(current_task, available_agents, self._context)

            if not selected_agents:
                break

            iteration_results = []
            for agent in selected_agents:
                result = await self._execute_agent(agent, current_task, current_inputs)
                iteration_results.append(result)
                results.append(result)

                self._context.messages.append({
                    "agent_id": agent.id,
                    "agent_name": agent.name,
                    "result": result,
                    "iteration": iteration + 1,
                    "timestamp": datetime.now().isoformat(),
                })

            all_completed = all(
                r.get("status") == "completed" for r in iteration_results
            )

            if all_completed:
                break

            current_inputs = {
                **current_inputs,
                "iteration_results": iteration_results,
            }
            current_task = f"Continue: {task}"

            for agent in selected_agents:
                if agent.id in self._context.shared_context.get("completed_agents", []):
                    continue
                if any(r.get("agent_id") == agent.id for r in iteration_results):
                    completed = self._context.shared_context.get("completed_agents", [])
                    completed.append(agent.id)
                    self._context.shared_context["completed_agents"] = completed

        execution_time = time.time() - start_time

        return OrchestrationResult(
            mode=OrchestrationMode.MAGNETIC,
            results=results,
            final_result={
                "task": task,
                "total_iterations": len(results),
                "output": "Magnetic orchestration completed",
            },
            execution_time=execution_time,
        )


class MultiAgentOrchestrator:
    @staticmethod
    def create_orchestrator(
        mode: OrchestrationMode,
        context: Optional[OrchestrationContext] = None,
        **kwargs: Any,
    ) -> BaseOrchestrator:
        if mode == OrchestrationMode.SEQUENTIAL:
            return SequentialOrchestrator(context)
        elif mode == OrchestrationMode.CONCURRENT:
            max_concurrency = kwargs.get("max_concurrency", 10)
            return ConcurrentOrchestrator(context, max_concurrency)
        elif mode == OrchestrationMode.HANDOFF:
            handoff_condition = kwargs.get("handoff_condition")
            return HandoffOrchestrator(context, handoff_condition)
        elif mode == OrchestrationMode.MAGNETIC:
            max_iterations = kwargs.get("max_iterations", 5)
            return MagneticOrchestrator(context, max_iterations)
        else:
            raise ValueError(f"Unknown orchestration mode: {mode}")

    @staticmethod
    async def orchestrate(
        mode: OrchestrationMode,
        task: str,
        agents: List[AgentInfo],
        inputs: Optional[Dict[str, Any]] = None,
        context: Optional[OrchestrationContext] = None,
        **kwargs: Any,
    ) -> OrchestrationResult:
        orchestrator = MultiAgentOrchestrator.create_orchestrator(mode, context, **kwargs)
        return await orchestrator.orchestrate(task, agents, inputs)
