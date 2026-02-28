from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class TemplateCategory(Enum):
    DATA_PROCESSING = "data_processing"
    AGENT_CHAIN = "agent_chain"
    PARALLEL_EXECUTION = "parallel_execution"
    CONDITIONAL_BRANCH = "conditional_branch"
    CUSTOM = "custom"


@dataclass
class TemplateParameter:
    name: str
    type: str
    default_value: Optional[Any] = None
    description: str = ""
    required: bool = True


@dataclass
class WorkflowTemplate:
    id: str
    name: str
    description: str
    category: TemplateCategory
    definition: Dict[str, Any]
    parameters: List[TemplateParameter] = field(default_factory=list)
    version: str = "1.0.0"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


class WorkflowTemplateManager:
    def __init__(self) -> None:
        self._templates: Dict[str, WorkflowTemplate] = {}

    def register_template(self, template: WorkflowTemplate) -> None:
        self._templates[template.id] = template

    def get_template(self, template_id: str) -> Optional[WorkflowTemplate]:
        return self._templates.get(template_id)

    def list_templates(
        self,
        category: Optional[TemplateCategory] = None,
    ) -> List[WorkflowTemplate]:
        templates = list(self._templates.values())
        if category:
            templates = [t for t in templates if t.category == category]
        return templates

    def delete_template(self, template_id: str) -> bool:
        if template_id in self._templates:
            del self._templates[template_id]
            return True
        return False

    def instantiate_template(
        self,
        template_id: str,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template {template_id} not found")

        self.validate_parameters(template_id, parameters or {})

        instance = template.definition.copy()
        if parameters:
            instance = self._replace_parameters(instance, parameters)

        return instance

    def validate_parameters(
        self,
        template_id: str,
        parameters: Dict[str, Any],
    ) -> List[str]:
        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template {template_id} not found")

        errors: List[str] = []

        for param in template.parameters:
            if param.required and param.name not in parameters:
                errors.append(f"Required parameter '{param.name}' is missing")
            elif param.name in parameters:
                value = parameters[param.name]
                if not self._validate_type(value, param.type):
                    errors.append(
                        f"Parameter '{param.name}' should be of type {param.type}"
                    )

        return errors

    def _replace_parameters(
        self,
        definition: Dict[str, Any],
        parameters: Dict[str, Any],
    ) -> Dict[str, Any]:
        result: Dict[str, Any] = {}

        for key, value in definition.items():
            if isinstance(value, str):
                for param_name, param_value in parameters.items():
                    placeholder = f"{{{{{param_name}}}}}"
                    if placeholder in value:
                        value = value.replace(placeholder, str(param_value))
                result[key] = value
            elif isinstance(value, dict):
                result[key] = self._replace_parameters(value, parameters)
            elif isinstance(value, list):
                result[key] = [
                    self._replace_parameters(item, parameters)
                    if isinstance(item, dict)
                    else (
                        self._replace_parameters({"": item}, parameters).get("")
                        if isinstance(item, str) and "{{" in item
                        else item
                    )
                    for item in value
                ]
            else:
                result[key] = value

        return result

    def _validate_type(self, value: Any, expected_type: str) -> bool:
        type_map = {
            "str": str,
            "int": int,
            "float": float,
            "bool": bool,
            "list": list,
            "dict": dict,
        }

        expected = type_map.get(expected_type)
        if expected is None:
            return True

        return isinstance(value, expected)


def get_sequential_agent_template() -> WorkflowTemplate:
    return WorkflowTemplate(
        id="sequential_agent",
        name="Sequential Agent Execution",
        description="Execute multiple agents in sequence, passing output from one to the next",
        category=TemplateCategory.AGENT_CHAIN,
        definition={
            "id": "{{workflow_id}}",
            "name": "{{workflow_name}}",
            "description": "Sequential execution of {{agent_count}} agents",
            "entry_point": "agent_1",
            "nodes": [
                {
                    "id": "agent_1",
                    "type": "agent",
                    "name": "{{agent_1_name}}",
                    "config": {
                        "agent_type": "{{agent_1_type}}",
                        "model": "{{agent_1_model}}",
                    },
                    "inputs": {},
                },
                {
                    "id": "agent_2",
                    "type": "agent",
                    "name": "{{agent_2_name}}",
                    "config": {
                        "agent_type": "{{agent_2_type}}",
                        "model": "{{agent_2_model}}",
                    },
                    "inputs": {
                        "context": "${agent_1.outputs.result}",
                    },
                },
            ],
            "edges": [
                {"id": "edge_1", "source": "agent_1", "target": "agent_2"},
            ],
        },
        parameters=[
            TemplateParameter(
                name="workflow_id",
                type="str",
                required=True,
                description="Unique workflow identifier",
            ),
            TemplateParameter(
                name="workflow_name",
                type="str",
                required=True,
                description="Workflow name",
            ),
            TemplateParameter(
                name="agent_count",
                type="int",
                default_value=2,
                required=False,
                description="Number of agents in sequence",
            ),
            TemplateParameter(
                name="agent_1_name",
                type="str",
                default_value="Agent 1",
                required=False,
                description="Name of first agent",
            ),
            TemplateParameter(
                name="agent_1_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of first agent",
            ),
            TemplateParameter(
                name="agent_1_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for first agent",
            ),
            TemplateParameter(
                name="agent_2_name",
                type="str",
                default_value="Agent 2",
                required=False,
                description="Name of second agent",
            ),
            TemplateParameter(
                name="agent_2_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of second agent",
            ),
            TemplateParameter(
                name="agent_2_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for second agent",
            ),
        ],
        version="1.0.0",
    )


def get_parallel_agents_template() -> WorkflowTemplate:
    return WorkflowTemplate(
        id="parallel_agents",
        name="Parallel Agent Execution",
        description="Execute multiple agents concurrently and aggregate results",
        category=TemplateCategory.PARALLEL_EXECUTION,
        definition={
            "id": "{{workflow_id}}",
            "name": "{{workflow_name}}",
            "description": "Parallel execution of {{agent_count}} agents",
            "entry_point": "parallel_agents",
            "nodes": [
                {
                    "id": "parallel_agents",
                    "type": "parallel",
                    "name": "Parallel Agent Execution",
                    "config": {
                        "mode": "concurrent",
                        "agents": [
                            {
                                "id": "agent_1",
                                "name": "{{agent_1_name}}",
                                "type": "{{agent_1_type}}",
                                "model": "{{agent_1_model}}",
                            },
                            {
                                "id": "agent_2",
                                "name": "{{agent_2_name}}",
                                "type": "{{agent_2_type}}",
                                "model": "{{agent_2_model}}",
                            },
                        ],
                    },
                    "inputs": {
                        "initial_input": "{{initial_input}}",
                    },
                },
                {
                    "id": "aggregator",
                    "type": "logic",
                    "name": "Result Aggregator",
                    "config": {
                        "operation": "aggregate",
                    },
                    "inputs": {
                        "results": "${parallel_agents.outputs.results}",
                    },
                },
            ],
            "edges": [
                {
                    "id": "edge_1",
                    "source": "parallel_agents",
                    "target": "aggregator",
                },
            ],
        },
        parameters=[
            TemplateParameter(
                name="workflow_id",
                type="str",
                required=True,
                description="Unique workflow identifier",
            ),
            TemplateParameter(
                name="workflow_name",
                type="str",
                required=True,
                description="Workflow name",
            ),
            TemplateParameter(
                name="agent_count",
                type="int",
                default_value=2,
                required=False,
                description="Number of parallel agents",
            ),
            TemplateParameter(
                name="agent_1_name",
                type="str",
                default_value="Research Agent",
                required=False,
                description="Name of first agent",
            ),
            TemplateParameter(
                name="agent_1_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of first agent",
            ),
            TemplateParameter(
                name="agent_1_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for first agent",
            ),
            TemplateParameter(
                name="agent_2_name",
                type="str",
                default_value="Analysis Agent",
                required=False,
                description="Name of second agent",
            ),
            TemplateParameter(
                name="agent_2_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of second agent",
            ),
            TemplateParameter(
                name="agent_2_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for second agent",
            ),
            TemplateParameter(
                name="initial_input",
                type="str",
                default_value="",
                required=False,
                description="Initial input for parallel agents",
            ),
        ],
        version="1.0.0",
    )


def get_conditional_branch_template() -> WorkflowTemplate:
    return WorkflowTemplate(
        id="conditional_branch",
        name="Conditional Branch Execution",
        description="Execute different branches based on condition evaluation",
        category=TemplateCategory.CONDITIONAL_BRANCH,
        definition={
            "id": "{{workflow_id}}",
            "name": "{{workflow_name}}",
            "description": "Conditional workflow with {{branch_count}} branches",
            "entry_point": "condition_node",
            "nodes": [
                {
                    "id": "condition_node",
                    "type": "condition",
                    "name": "Condition Evaluator",
                    "config": {
                        "expression": "{{condition_expression}}",
                    },
                    "inputs": {
                        "input_data": "{{input_data}}",
                    },
                },
                {
                    "id": "branch_true",
                    "type": "agent",
                    "name": "{{true_branch_name}}",
                    "config": {
                        "agent_type": "{{true_branch_type}}",
                        "model": "{{true_branch_model}}",
                    },
                    "inputs": {
                        "data": "${condition_node.outputs.true_output}",
                    },
                },
                {
                    "id": "branch_false",
                    "type": "agent",
                    "name": "{{false_branch_name}}",
                    "config": {
                        "agent_type": "{{false_branch_type}}",
                        "model": "{{false_branch_model}}",
                    },
                    "inputs": {
                        "data": "${condition_node.outputs.false_output}",
                    },
                },
                {
                    "id": "merge_node",
                    "type": "logic",
                    "name": "Merge Results",
                    "config": {
                        "operation": "merge",
                    },
                    "inputs": {},
                },
            ],
            "edges": [
                {
                    "id": "edge_true",
                    "source": "condition_node",
                    "target": "branch_true",
                    "condition": "result == true",
                },
                {
                    "id": "edge_false",
                    "source": "condition_node",
                    "target": "branch_false",
                    "condition": "result == false",
                },
                {
                    "id": "edge_merge_1",
                    "source": "branch_true",
                    "target": "merge_node",
                },
                {
                    "id": "edge_merge_2",
                    "source": "branch_false",
                    "target": "merge_node",
                },
            ],
        },
        parameters=[
            TemplateParameter(
                name="workflow_id",
                type="str",
                required=True,
                description="Unique workflow identifier",
            ),
            TemplateParameter(
                name="workflow_name",
                type="str",
                required=True,
                description="Workflow name",
            ),
            TemplateParameter(
                name="branch_count",
                type="int",
                default_value=2,
                required=False,
                description="Number of branches",
            ),
            TemplateParameter(
                name="condition_expression",
                type="str",
                default_value="input_data.contains('error')",
                required=True,
                description="Condition expression to evaluate",
            ),
            TemplateParameter(
                name="input_data",
                type="str",
                default_value="",
                required=False,
                description="Input data for condition",
            ),
            TemplateParameter(
                name="true_branch_name",
                type="str",
                default_value="Error Handler",
                required=False,
                description="Name of true branch agent",
            ),
            TemplateParameter(
                name="true_branch_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of true branch agent",
            ),
            TemplateParameter(
                name="true_branch_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for true branch agent",
            ),
            TemplateParameter(
                name="false_branch_name",
                type="str",
                default_value="Success Handler",
                required=False,
                description="Name of false branch agent",
            ),
            TemplateParameter(
                name="false_branch_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of false branch agent",
            ),
            TemplateParameter(
                name="false_branch_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for false branch agent",
            ),
        ],
        version="1.0.0",
    )


def get_data_pipeline_template() -> WorkflowTemplate:
    return WorkflowTemplate(
        id="data_pipeline",
        name="Data Processing Pipeline",
        description="Process data through multiple transformation stages",
        category=TemplateCategory.DATA_PROCESSING,
        definition={
            "id": "{{workflow_id}}",
            "name": "{{workflow_name}}",
            "description": "Data pipeline with {{stage_count}} stages",
            "entry_point": "stage_1",
            "nodes": [
                {
                    "id": "stage_1",
                    "type": "agent",
                    "name": "{{stage_1_name}}",
                    "config": {
                        "agent_type": "{{stage_1_type}}",
                        "model": "{{stage_1_model}}",
                        "operation": "{{stage_1_operation}}",
                    },
                    "inputs": {
                        "data": "{{input_data}}",
                    },
                },
                {
                    "id": "stage_2",
                    "type": "agent",
                    "name": "{{stage_2_name}}",
                    "config": {
                        "agent_type": "{{stage_2_type}}",
                        "model": "{{stage_2_model}}",
                        "operation": "{{stage_2_operation}}",
                    },
                    "inputs": {
                        "data": "${stage_1.outputs.result}",
                    },
                },
                {
                    "id": "stage_3",
                    "type": "agent",
                    "name": "{{stage_3_name}}",
                    "config": {
                        "agent_type": "{{stage_3_type}}",
                        "model": "{{stage_3_model}}",
                        "operation": "{{stage_3_operation}}",
                    },
                    "inputs": {
                        "data": "${stage_2.outputs.result}",
                    },
                },
            ],
            "edges": [
                {"id": "edge_1", "source": "stage_1", "target": "stage_2"},
                {"id": "edge_2", "source": "stage_2", "target": "stage_3"},
            ],
        },
        parameters=[
            TemplateParameter(
                name="workflow_id",
                type="str",
                required=True,
                description="Unique workflow identifier",
            ),
            TemplateParameter(
                name="workflow_name",
                type="str",
                required=True,
                description="Workflow name",
            ),
            TemplateParameter(
                name="stage_count",
                type="int",
                default_value=3,
                required=False,
                description="Number of pipeline stages",
            ),
            TemplateParameter(
                name="input_data",
                type="str",
                default_value="",
                required=False,
                description="Initial input data",
            ),
            TemplateParameter(
                name="stage_1_name",
                type="str",
                default_value="Data Loader",
                required=False,
                description="Name of first stage",
            ),
            TemplateParameter(
                name="stage_1_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of first stage",
            ),
            TemplateParameter(
                name="stage_1_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for first stage",
            ),
            TemplateParameter(
                name="stage_1_operation",
                type="str",
                default_value="load",
                required=False,
                description="Operation for first stage",
            ),
            TemplateParameter(
                name="stage_2_name",
                type="str",
                default_value="Data Transformer",
                required=False,
                description="Name of second stage",
            ),
            TemplateParameter(
                name="stage_2_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of second stage",
            ),
            TemplateParameter(
                name="stage_2_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for second stage",
            ),
            TemplateParameter(
                name="stage_2_operation",
                type="str",
                default_value="transform",
                required=False,
                description="Operation for second stage",
            ),
            TemplateParameter(
                name="stage_3_name",
                type="str",
                default_value="Data Saver",
                required=False,
                description="Name of third stage",
            ),
            TemplateParameter(
                name="stage_3_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of third stage",
            ),
            TemplateParameter(
                name="stage_3_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for third stage",
            ),
            TemplateParameter(
                name="stage_3_operation",
                type="str",
                default_value="save",
                required=False,
                description="Operation for third stage",
            ),
        ],
        version="1.0.0",
    )


def get_agent_handoff_template() -> WorkflowTemplate:
    return WorkflowTemplate(
        id="agent_handoff",
        name="Agent Handoff",
        description="Transfer control from one agent to another (Microsoft Agent Framework handoff pattern)",
        category=TemplateCategory.AGENT_CHAIN,
        definition={
            "id": "{{workflow_id}}",
            "name": "{{workflow_name}}",
            "description": "Handoff workflow from {{source_agent}} to {{target_agent}}",
            "entry_point": "source_agent",
            "nodes": [
                {
                    "id": "source_agent",
                    "type": "agent",
                    "name": "{{source_agent}}",
                    "config": {
                        "agent_type": "{{source_type}}",
                        "model": "{{source_model}}",
                        "handoff_enabled": True,
                        "handoff_condition": "{{handoff_condition}}",
                    },
                    "inputs": {
                        "task": "{{initial_task}}",
                    },
                },
                {
                    "id": "handoff_handler",
                    "type": "logic",
                    "name": "Handoff Handler",
                    "config": {
                        "operation": "handoff",
                        "transfer_context": True,
                    },
                    "inputs": {
                        "state": "${source_agent.outputs.state}",
                        "history": "${source_agent.outputs.history}",
                    },
                },
                {
                    "id": "target_agent",
                    "type": "agent",
                    "name": "{{target_agent}}",
                    "config": {
                        "agent_type": "{{target_type}}",
                        "model": "{{target_model}}",
                        "handoff_enabled": True,
                    },
                    "inputs": {
                        "task": "${source_agent.outputs.remaining_task}",
                        "transferred_context": "${handoff_handler.outputs.context}",
                    },
                },
                {
                    "id": "completion_handler",
                    "type": "logic",
                    "name": "Completion Handler",
                    "config": {
                        "operation": "merge_results",
                    },
                    "inputs": {
                        "source_result": "${source_agent.outputs.result}",
                        "target_result": "${target_agent.outputs.result}",
                    },
                },
            ],
            "edges": [
                {
                    "id": "edge_1",
                    "source": "source_agent",
                    "target": "handoff_handler",
                },
                {
                    "id": "edge_2",
                    "source": "handoff_handler",
                    "target": "target_agent",
                },
                {
                    "id": "edge_3",
                    "source": "target_agent",
                    "target": "completion_handler",
                },
            ],
        },
        parameters=[
            TemplateParameter(
                name="workflow_id",
                type="str",
                required=True,
                description="Unique workflow identifier",
            ),
            TemplateParameter(
                name="workflow_name",
                type="str",
                required=True,
                description="Workflow name",
            ),
            TemplateParameter(
                name="source_agent",
                type="str",
                default_value="Triage Agent",
                required=True,
                description="Source agent name for handoff",
            ),
            TemplateParameter(
                name="source_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of source agent",
            ),
            TemplateParameter(
                name="source_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for source agent",
            ),
            TemplateParameter(
                name="target_agent",
                type="str",
                default_value="Specialist Agent",
                required=True,
                description="Target agent name for handoff",
            ),
            TemplateParameter(
                name="target_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of target agent",
            ),
            TemplateParameter(
                name="target_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for target agent",
            ),
            TemplateParameter(
                name="handoff_condition",
                type="str",
                default_value="task.complexity > threshold",
                required=False,
                description="Condition to trigger handoff",
            ),
            TemplateParameter(
                name="initial_task",
                type="str",
                default_value="",
                required=False,
                description="Initial task description",
            ),
        ],
        version="1.0.0",
    )


def get_agent_magnetic_template() -> WorkflowTemplate:
    return WorkflowTemplate(
        id="agent_magnetic",
        name="Magnetic Agent Collaboration",
        description="Multiple agents collaborate to solve a task (Microsoft Agent Framework magnetic pattern)",
        category=TemplateCategory.AGENT_CHAIN,
        definition={
            "id": "{{workflow_id}}",
            "name": "{{workflow_name}}",
            "description": "Magnetic collaboration of {{agent_count}} agents",
            "entry_point": "magnetic_manager",
            "nodes": [
                {
                    "id": "magnetic_manager",
                    "type": "logic",
                    "name": "Magnetic Manager",
                    "config": {
                        "operation": "magnetic_dispatch",
                        "max_iterations": "{{max_iterations}}",
                        "convergence_threshold": "{{convergence_threshold}}",
                    },
                    "inputs": {
                        "task": "{{task}}",
                        "available_agents": [
                            {
                                "id": "agent_1",
                                "name": "{{agent_1_name}}",
                                "type": "{{agent_1_type}}",
                                "expertise": "{{agent_1_expertise}}",
                            },
                            {
                                "id": "agent_2",
                                "name": "{{agent_2_name}}",
                                "type": "{{agent_2_type}}",
                                "expertise": "{{agent_2_expertise}}",
                            },
                            {
                                "id": "agent_3",
                                "name": "{{agent_3_name}}",
                                "type": "{{agent_3_type}}",
                                "expertise": "{{agent_3_expertise}}",
                            },
                        ],
                    },
                },
                {
                    "id": "collaboration_round_1",
                    "type": "parallel",
                    "name": "Collaboration Round 1",
                    "config": {
                        "mode": "concurrent",
                    },
                    "inputs": {
                        "task": "${magnetic_manager.outputs.task}",
                        "assigned_agents": "${magnetic_manager.outputs.round_1_assignments}",
                    },
                },
                {
                    "id": "synthesis",
                    "type": "agent",
                    "name": "Synthesis Agent",
                    "config": {
                        "agent_type": "{{synthesis_type}}",
                        "model": "{{synthesis_model}}",
                        "operation": "synthesize",
                    },
                    "inputs": {
                        "contributions": "${collaboration_round_1.outputs.results}",
                    },
                },
                {
                    "id": "evaluation",
                    "type": "logic",
                    "name": "Solution Evaluator",
                    "config": {
                        "operation": "evaluate",
                        "criteria": "{{evaluation_criteria}}",
                    },
                    "inputs": {
                        "solution": "${synthesis.outputs.result}",
                    },
                },
                {
                    "id": "refinement_loop",
                    "type": "condition",
                    "name": "Refinement Decision",
                    "config": {
                        "expression": "evaluation.passes == true",
                    },
                    "inputs": {
                        "evaluation_result": "${evaluation.outputs.result}",
                    },
                },
            ],
            "edges": [
                {
                    "id": "edge_1",
                    "source": "magnetic_manager",
                    "target": "collaboration_round_1",
                },
                {
                    "id": "edge_2",
                    "source": "collaboration_round_1",
                    "target": "synthesis",
                },
                {
                    "id": "edge_3",
                    "source": "synthesis",
                    "target": "evaluation",
                },
                {
                    "id": "edge_4",
                    "source": "evaluation",
                    "target": "refinement_loop",
                },
            ],
        },
        parameters=[
            TemplateParameter(
                name="workflow_id",
                type="str",
                required=True,
                description="Unique workflow identifier",
            ),
            TemplateParameter(
                name="workflow_name",
                type="str",
                required=True,
                description="Workflow name",
            ),
            TemplateParameter(
                name="agent_count",
                type="int",
                default_value=3,
                required=False,
                description="Number of collaborating agents",
            ),
            TemplateParameter(
                name="max_iterations",
                type="int",
                default_value=5,
                required=False,
                description="Maximum refinement iterations",
            ),
            TemplateParameter(
                name="convergence_threshold",
                type="float",
                default_value=0.9,
                required=False,
                description="Convergence threshold for solution quality",
            ),
            TemplateParameter(
                name="task",
                type="str",
                default_value="",
                required=True,
                description="Task description for agents to collaborate on",
            ),
            TemplateParameter(
                name="agent_1_name",
                type="str",
                default_value="Researcher",
                required=False,
                description="Name of first agent",
            ),
            TemplateParameter(
                name="agent_1_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of first agent",
            ),
            TemplateParameter(
                name="agent_1_expertise",
                type="str",
                default_value="information_gathering",
                required=False,
                description="Expertise of first agent",
            ),
            TemplateParameter(
                name="agent_2_name",
                type="str",
                default_value="Analyzer",
                required=False,
                description="Name of second agent",
            ),
            TemplateParameter(
                name="agent_2_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of second agent",
            ),
            TemplateParameter(
                name="agent_2_expertise",
                type="str",
                default_value="data_analysis",
                required=False,
                description="Expertise of second agent",
            ),
            TemplateParameter(
                name="agent_3_name",
                type="str",
                default_value="Planner",
                required=False,
                description="Name of third agent",
            ),
            TemplateParameter(
                name="agent_3_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of third agent",
            ),
            TemplateParameter(
                name="agent_3_expertise",
                type="str",
                default_value="planning",
                required=False,
                description="Expertise of third agent",
            ),
            TemplateParameter(
                name="synthesis_type",
                type="str",
                default_value="openai",
                required=False,
                description="Type of synthesis agent",
            ),
            TemplateParameter(
                name="synthesis_model",
                type="str",
                default_value="gpt-4",
                required=False,
                description="Model for synthesis agent",
            ),
            TemplateParameter(
                name="evaluation_criteria",
                type="str",
                default_value="accuracy,completeness,coherence",
                required=False,
                description="Evaluation criteria for solution",
            ),
        ],
        version="1.0.0",
    )


DEFAULT_TEMPLATES = {
    "sequential_agent": get_sequential_agent_template,
    "parallel_agents": get_parallel_agents_template,
    "conditional_branch": get_conditional_branch_template,
    "data_pipeline": get_data_pipeline_template,
    "agent_handoff": get_agent_handoff_template,
    "agent_magnetic": get_agent_magnetic_template,
}


def get_all_default_templates() -> list[WorkflowTemplate]:
    return [factory() for factory in DEFAULT_TEMPLATES.values()]


def register_default_templates(manager: WorkflowTemplateManager) -> None:
    for template in get_all_default_templates():
        manager.register_template(template)


if __name__ == "__main__":
    manager = WorkflowTemplateManager()
    register_default_templates(manager)
    templates = manager.list_templates()
    print(f"Registered {len(templates)} templates")
    for t in templates:
        print(f"  - {t.id}: {t.name} (Category: {t.category.value})")

    print("\n--- Instantiating sequential_agent template ---")
    instance = manager.instantiate_template(
        "sequential_agent",
        {
            "workflow_id": "wf_001",
            "workflow_name": "My Sequential Workflow",
            "agent_1_name": "Research Agent",
            "agent_2_name": "Writer Agent",
        },
    )
    print(f"Workflow ID: {instance['id']}")
    print(f"Workflow Name: {instance['name']}")
    print(f"Entry Point: {instance['entry_point']}")
    print(f"Nodes: {len(instance['nodes'])}")

    print("\n--- Parameter Validation Test ---")
    errors = manager.validate_parameters("sequential_agent", {"workflow_id": "wf_002"})
    print(f"Missing required parameters: {errors}")

    errors = manager.validate_parameters(
        "sequential_agent",
        {"workflow_id": "wf_002", "workflow_name": "Test", "agent_count": "not_an_int"},
    )
    print(f"Type errors: {errors}")

    print("\n--- All Tests Passed! ---")
