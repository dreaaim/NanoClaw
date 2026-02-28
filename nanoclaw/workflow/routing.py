from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional, Set

from .engine import WorkflowContext
from .models import Edge, Node, WorkflowDefinition


class RouteResult:
    def __init__(
        self,
        target_nodes: List[str],
        is_default: bool = False,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.target_nodes = target_nodes
        self.is_default = is_default
        self.metadata = metadata or {}


class RoutingRule:
    def __init__(
        self,
        edge: Edge,
        condition: Optional[Callable[[WorkflowContext], bool]] = None,
    ):
        self.edge = edge
        self.condition = condition
        self.priority = 0

    def evaluate(self, context: WorkflowContext) -> bool:
        if self.condition:
            return self.condition(context)
        if self.edge.condition:
            return self._evaluate_edge_condition(context, self.edge.condition)
        return True

    def _evaluate_edge_condition(
        self, context: WorkflowContext, condition: str
    ) -> bool:
        try:
            local_vars = {
                "data": context.data,
                "variables": context.variables,
                "outputs": (
                    context.node_states.get(context.current_node).outputs
                    if context.current_node
                    else {}
                ),
                "inputs": (
                    context.node_states.get(context.current_node).inputs
                    if context.current_node
                    else {}
                ),
            }
            result = eval(condition, {"__builtins__": {}}, local_vars)
            return bool(result)
        except Exception:
            return False


class ConditionParser:
    @staticmethod
    def parse_simple_condition(condition: str) -> Callable[[WorkflowContext], bool]:
        def evaluator(context: WorkflowContext) -> bool:
            try:
                local_vars = {
                    "data": context.data,
                    "variables": context.variables,
                }
                return bool(eval(condition, {"__builtins__": {}}, local_vars))
            except Exception:
                return False

        return evaluator

    @staticmethod
    def parse_complex_condition(
        conditions: List[str], operator: str = "and"
    ) -> Callable[[WorkflowContext], bool]:
        def evaluator(context: WorkflowContext) -> bool:
            try:
                local_vars = {
                    "data": context.data,
                    "variables": context.variables,
                }
                results = [
                    bool(eval(cond, {"__builtins__": {}}, local_vars))
                    for cond in conditions
                ]
                if operator == "and":
                    return all(results)
                elif operator == "or":
                    return any(results)
                return False
            except Exception:
                return False

        return evaluator

    @staticmethod
    def parse_regex_condition(
        field: str, pattern: str
    ) -> Callable[[WorkflowContext], bool]:
        compiled_pattern = re.compile(pattern)

        def evaluator(context: WorkflowContext) -> bool:
            try:
                value = context.data.get(field, "")
                return bool(compiled_pattern.match(str(value)))
            except Exception:
                return False

        return evaluator

    @staticmethod
    def parse_jsonpath_condition(
        field: str, expected_value: Any
    ) -> Callable[[WorkflowContext], bool]:
        def evaluator(context: WorkflowContext) -> bool:
            try:
                value = context.data
                for part in field.split("."):
                    if isinstance(value, dict):
                        value = value.get(part)
                    else:
                        return False
                return value == expected_value
            except Exception:
                return False

        return evaluator


class EdgeValidator:
    def __init__(self, workflow: WorkflowDefinition):
        self.workflow = workflow

    def validate_edge(self, edge: Edge) -> List[str]:
        errors = []

        source_node = self.workflow.get_node(edge.source)
        target_node = self.workflow.get_node(edge.target)

        if not source_node:
            errors.append(f"Source node '{edge.source}' does not exist")
        if not target_node:
            errors.append(f"Target node '{edge.target}' does not exist")

        if edge.condition:
            condition_errors = self._validate_condition(edge.condition)
            errors.extend(condition_errors)

        return errors

    def _validate_condition(self, condition: str) -> List[str]:
        errors = []
        try:
            compile(condition, "<string>", "eval")
        except SyntaxError as e:
            errors.append(f"Invalid condition syntax: {e}")

        forbidden_patterns = [
            r"import\s+",
            r"__import__",
            r"exec\s*\(",
            r"eval\s*\(",
        ]
        for pattern in forbidden_patterns:
            if re.search(pattern, condition):
                errors.append(f"Condition contains forbidden pattern: {pattern}")

        return errors

    def validate_all_edges(self) -> Dict[str, List[str]]:
        all_errors = {}
        for edge in self.workflow.edges:
            errors = self.validate_edge(edge)
            if errors:
                all_errors[edge.id] = errors
        return all_errors


class WorkflowRouter:
    def __init__(self, workflow: WorkflowDefinition):
        self.workflow = workflow
        self._routing_rules: Dict[str, List[RoutingRule]] = {}
        self._default_routes: Dict[str, str] = {}
        self._build_routing_rules()

    def _build_routing_rules(self) -> None:
        for edge in self.workflow.edges:
            if edge.source not in self._routing_rules:
                self._routing_rules[edge.source] = []

            rule = RoutingRule(edge=edge)
            self._routing_rules[edge.source].append(rule)

            if not edge.condition:
                self._default_routes[edge.source] = edge.target

        for source in self._routing_rules:
            self._routing_rules[source].sort(key=lambda r: r.priority, reverse=True)

    def route(
        self, context: WorkflowContext, source_node_id: str
    ) -> RouteResult:
        rules = self._routing_rules.get(source_node_id, [])

        if not rules:
            default_target = self._default_routes.get(source_node_id)
            if default_target:
                return RouteResult(
                    target_nodes=[default_target],
                    is_default=True,
                )
            return RouteResult(target_nodes=[], is_default=True)

        matching_targets = []
        for rule in rules:
            if rule.evaluate(context):
                matching_targets.append(rule.edge.target)

        if not matching_targets:
            default_target = self._default_routes.get(source_node_id)
            if default_target:
                return RouteResult(
                    target_nodes=[default_target],
                    is_default=True,
                    metadata={"reason": "no_condition_matched"},
                )
            return RouteResult(
                target_nodes=[],
                is_default=True,
                metadata={"reason": "no_route_available"},
            )

        return RouteResult(
            target_nodes=matching_targets,
            is_default=False,
            metadata={"matched_rules": len(matching_targets)},
        )

    def get_next_nodes(
        self, context: WorkflowContext, current_node_id: str
    ) -> List[str]:
        result = self.route(context, current_node_id)
        return result.target_nodes

    def has_outgoing_edges(self, node_id: str) -> bool:
        return node_id in self._routing_rules

    def get_default_route(self, node_id: str) -> Optional[str]:
        return self._default_routes.get(node_id)

    def add_route(
        self,
        source_node_id: str,
        target_node_id: str,
        condition: Optional[str] = None,
        priority: int = 0,
    ) -> None:
        edge = Edge(
            id=f"{source_node_id}->{target_node_id}",
            source=source_node_id,
            target=target_node_id,
            condition=condition,
        )

        rule = RoutingRule(edge=edge)
        rule.priority = priority

        if source_node_id not in self._routing_rules:
            self._routing_rules[source_node_id] = []

        self._routing_rules[source_node_id].append(rule)

        if not condition:
            self._default_routes[source_node_id] = target_node_id

    def remove_route(
        self, source_node_id: str, target_node_id: str
    ) -> bool:
        if source_node_id not in self._routing_rules:
            return False

        original_length = len(self._routing_rules[source_node_id])
        self._routing_rules[source_node_id] = [
            r for r in self._routing_rules[source_node_id]
            if r.edge.target != target_node_id
        ]

        if len(self._routing_rules[source_node_id]) < original_length:
            if self._default_routes.get(source_node_id) == target_node_id:
                remaining = [r.edge.target for r in self._routing_rules[source_node_id]]
                self._default_routes[source_node_id] = remaining[0] if remaining else None
            return True

        return False


class DynamicPathSelector:
    def __init__(self, workflow: WorkflowDefinition):
        self.workflow = workflow
        self._path_selectors: Dict[str, Callable[..., List[str]]] = {}

    def register_selector(
        self, node_id: str, selector: Callable[[WorkflowContext], List[str]]
    ) -> None:
        self._path_selectors[node_id] = selector

    def select_paths(
        self, context: WorkflowContext, node_id: str
    ) -> List[str]:
        selector = self._path_selectors.get(node_id)
        if selector:
            return selector(context)

        router = WorkflowRouter(self.workflow)
        return router.get_next_nodes(context, node_id)

    def select_weighted_path(
        self,
        context: WorkflowContext,
        weights: Dict[str, float],
    ) -> Optional[str]:
        import random

        total_weight = sum(weights.values())
        if total_weight <= 0:
            return None

        rand = random.random() * total_weight
        cumulative = 0

        for path, weight in weights.items():
            cumulative += weight
            if rand <= cumulative:
                return path

        return None

    def select_round_robin(
        self,
        context: WorkflowContext,
        paths: List[str],
        node_id: str,
    ) -> str:
        state = context.get_node_state(node_id)
        execution_count = state.execution_count

        return paths[execution_count % len(paths)]


class RoutingManager:
    def __init__(self, workflow: WorkflowDefinition):
        self.workflow = workflow
        self.router = WorkflowRouter(workflow)
        self.validator = EdgeValidator(workflow)
        self.dynamic_selector = DynamicPathSelector(workflow)

    def get_routes(
        self, context: WorkflowContext, node_id: str
    ) -> RouteResult:
        return self.router.route(context, node_id)

    def validate(self) -> Dict[str, List[str]]:
        return self.validator.validate_all_edges()

    def add_dynamic_route(
        self,
        source_node_id: str,
        target_node_id: str,
        condition: Optional[str] = None,
    ) -> None:
        if condition:
            parsed_condition = ConditionParser.parse_simple_condition(condition)
            self.dynamic_selector.register_selector(
                source_node_id,
                lambda ctx: [target_node_id]
                if parsed_condition(ctx)
                else [],
            )
        else:
            self.router.add_route(source_node_id, target_node_id)

    def get_executable_paths(
        self, start_node_id: str, end_node_ids: Set[str]
    ) -> List[List[str]]:
        paths: List[List[str]] = []

        def dfs(current: str, path: List[str], visited: Set[str]):
            if current in end_node_ids:
                paths.append(path + [current])
                return

            if current in visited:
                return

            visited.add(current)

            next_nodes = self.router.get_next_nodes(
                WorkflowContext(self.workflow.id, "temp"), current
            )

            for next_node in next_nodes:
                dfs(next_node, path + [current], visited.copy())

        dfs(start_node_id, [], set())
        return paths

    def get_execution_branches(
        self, context: WorkflowContext
    ) -> Dict[str, List[str]]:
        branches = {}

        for node in self.workflow.nodes:
            next_nodes = self.router.get_next_nodes(context, node.id)
            if len(next_nodes) > 1:
                branches[node.id] = next_nodes

        return branches

    def optimize_routes(self) -> None:
        for node in self.workflow.nodes:
            outgoing = self.workflow.get_edges_from_node(node.id)

            if len(outgoing) > 1:
                has_conditions = any(edge.condition for edge in outgoing)
                if not has_conditions:
                    pass
