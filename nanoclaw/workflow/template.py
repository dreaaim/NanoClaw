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
                result[key] = []
                for item in value:
                    if isinstance(item, dict):
                        result[key].append(self._replace_parameters(item, parameters))
                    elif isinstance(item, str):
                        processed = item
                        for param_name, param_value in parameters.items():
                            placeholder = f"{{{{{param_name}}}}}"
                            if placeholder in processed:
                                processed = processed.replace(placeholder, str(param_value))
                        result[key].append(processed)
                    else:
                        result[key].append(item)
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
