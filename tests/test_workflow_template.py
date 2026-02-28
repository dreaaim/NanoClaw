"""Test workflow template"""

import pytest
from datetime import datetime
from nanoclaw.workflow.template import (
    TemplateCategory,
    TemplateParameter,
    WorkflowTemplate,
    WorkflowTemplateManager,
)


class TestTemplateCategory:
    """Test TemplateCategory enum"""

    def test_template_category_values(self):
        """Test TemplateCategory enum values"""
        assert TemplateCategory.DATA_PROCESSING.value == "data_processing"
        assert TemplateCategory.AGENT_CHAIN.value == "agent_chain"
        assert TemplateCategory.PARALLEL_EXECUTION.value == "parallel_execution"
        assert TemplateCategory.CONDITIONAL_BRANCH.value == "conditional_branch"
        assert TemplateCategory.CUSTOM.value == "custom"


class TestTemplateParameter:
    """Test TemplateParameter model"""

    def test_template_parameter_creation(self):
        """Test creating a TemplateParameter"""
        param = TemplateParameter(
            name="model",
            type="str",
            default_value="gpt-4",
            description="The model to use",
            required=True,
        )
        assert param.name == "model"
        assert param.type == "str"
        assert param.default_value == "gpt-4"
        assert param.description == "The model to use"
        assert param.required is True

    def test_template_parameter_default_values(self):
        """Test TemplateParameter with default values"""
        param = TemplateParameter(name="param1", type="int")
        assert param.default_value is None
        assert param.description == ""
        assert param.required is True


class TestWorkflowTemplate:
    """Test WorkflowTemplate model"""

    def test_workflow_template_creation(self):
        """Test creating a WorkflowTemplate"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="A test template",
            category=TemplateCategory.AGENT_CHAIN,
            definition={"nodes": [], "edges": []},
            parameters=[],
            version="1.0.0",
        )
        assert template.id == "template1"
        assert template.name == "Test Template"
        assert template.category == TemplateCategory.AGENT_CHAIN
        assert template.version == "1.0.0"

    def test_workflow_template_default_values(self):
        """Test WorkflowTemplate with default values"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="A test template",
            category=TemplateCategory.CUSTOM,
            definition={},
        )
        assert template.parameters == []
        assert template.version == "1.0.0"


class TestWorkflowTemplateManager:
    """Test WorkflowTemplateManager"""

    def setup_method(self):
        """Set up test environment"""
        self.manager = WorkflowTemplateManager()

    def test_register_template(self):
        """Test registering a template"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="A test template",
            category=TemplateCategory.AGENT_CHAIN,
            definition={"nodes": [], "edges": []},
        )
        self.manager.register_template(template)
        retrieved = self.manager.get_template("template1")
        assert retrieved is not None
        assert retrieved.id == "template1"

    def test_get_nonexistent_template(self):
        """Test getting a nonexistent template"""
        template = self.manager.get_template("nonexistent")
        assert template is None

    def test_list_templates(self):
        """Test listing all templates"""
        template1 = WorkflowTemplate(
            id="template1",
            name="Template 1",
            description="Template 1",
            category=TemplateCategory.AGENT_CHAIN,
            definition={},
        )
        template2 = WorkflowTemplate(
            id="template2",
            name="Template 2",
            description="Template 2",
            category=TemplateCategory.DATA_PROCESSING,
            definition={},
        )
        self.manager.register_template(template1)
        self.manager.register_template(template2)
        templates = self.manager.list_templates()
        assert len(templates) == 2

    def test_list_templates_by_category(self):
        """Test listing templates by category"""
        template1 = WorkflowTemplate(
            id="template1",
            name="Template 1",
            description="Template 1",
            category=TemplateCategory.AGENT_CHAIN,
            definition={},
        )
        template2 = WorkflowTemplate(
            id="template2",
            name="Template 2",
            description="Template 2",
            category=TemplateCategory.DATA_PROCESSING,
            definition={},
        )
        self.manager.register_template(template1)
        self.manager.register_template(template2)
        templates = self.manager.list_templates(category=TemplateCategory.AGENT_CHAIN)
        assert len(templates) == 1
        assert templates[0].category == TemplateCategory.AGENT_CHAIN

    def test_delete_template(self):
        """Test deleting a template"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.CUSTOM,
            definition={},
        )
        self.manager.register_template(template)
        result = self.manager.delete_template("template1")
        assert result is True
        assert self.manager.get_template("template1") is None

    def test_delete_nonexistent_template(self):
        """Test deleting a nonexistent template"""
        result = self.manager.delete_template("nonexistent")
        assert result is False


class TestTemplateInstantiation:
    """Test template instantiation"""

    def setup_method(self):
        """Set up test environment"""
        self.manager = WorkflowTemplateManager()

    def test_instantiate_template(self):
        """Test instantiating a template"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.AGENT_CHAIN,
            definition={
                "id": "workflow1",
                "name": "Workflow {{name}}",
                "nodes": [],
                "edges": [],
            },
            parameters=[
                TemplateParameter(name="name", type="str", required=True),
            ],
        )
        self.manager.register_template(template)
        instance = self.manager.instantiate_template("template1", {"name": "MyWorkflow"})
        assert instance["name"] == "Workflow MyWorkflow"

    def test_instantiate_with_parameters(self):
        """Test instantiating with parameters"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.DATA_PROCESSING,
            definition={
                "id": "workflow_{{id}}",
                "nodes": [{"id": "node_{{node_id}}", "type": "{{node_type}}"}],
            },
            parameters=[
                TemplateParameter(name="id", type="str", required=True),
                TemplateParameter(name="node_id", type="str", required=True),
                TemplateParameter(name="node_type", type="str", required=True),
            ],
        )
        self.manager.register_template(template)
        instance = self.manager.instantiate_template(
            "template1", {"id": "wf1", "node_id": "n1", "node_type": "agent"}
        )
        assert instance["id"] == "workflow_wf1"
        assert instance["nodes"][0]["id"] == "node_n1"
        assert instance["nodes"][0]["type"] == "agent"

    def test_instantiate_nonexistent_template(self):
        """Test instantiating a nonexistent template"""
        with pytest.raises(ValueError, match="not found"):
            self.manager.instantiate_template("nonexistent", {})


class TestParameterValidation:
    """Test parameter validation"""

    def setup_method(self):
        """Set up test environment"""
        self.manager = WorkflowTemplateManager()

    def test_validate_required_parameters(self):
        """Test validating required parameters"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.CUSTOM,
            definition={},
            parameters=[
                TemplateParameter(name="param1", type="str", required=True),
                TemplateParameter(name="param2", type="int", required=False),
            ],
        )
        self.manager.register_template(template)
        errors = self.manager.validate_parameters("template1", {"param1": "value"})
        assert len(errors) == 0

    def test_validate_missing_required_parameter(self):
        """Test validation with missing required parameter"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.CUSTOM,
            definition={},
            parameters=[
                TemplateParameter(name="param1", type="str", required=True),
            ],
        )
        self.manager.register_template(template)
        errors = self.manager.validate_parameters("template1", {})
        assert any("missing" in err for err in errors)

    def test_validate_parameter_type(self):
        """Test validating parameter type"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.CUSTOM,
            definition={},
            parameters=[
                TemplateParameter(name="param1", type="int", required=True),
            ],
        )
        self.manager.register_template(template)
        errors = self.manager.validate_parameters("template1", {"param1": 42})
        assert len(errors) == 0

    def test_validate_invalid_parameter_type(self):
        """Test validation with invalid parameter type"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.CUSTOM,
            definition={},
            parameters=[
                TemplateParameter(name="param1", type="int", required=True),
            ],
        )
        self.manager.register_template(template)
        errors = self.manager.validate_parameters("template1", {"param1": "not_an_int"})
        assert any("should be of type" in err for err in errors)

    def test_validate_multiple_parameters(self):
        """Test validating multiple parameters"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.CUSTOM,
            definition={},
            parameters=[
                TemplateParameter(name="param1", type="str", required=True),
                TemplateParameter(name="param2", type="int", required=True),
                TemplateParameter(name="param3", type="bool", required=False),
            ],
        )
        self.manager.register_template(template)
        errors = self.manager.validate_parameters(
            "template1", {"param1": "value", "param2": 42, "param3": True}
        )
        assert len(errors) == 0

    def test_validate_with_default_values(self):
        """Test validation with default parameter values"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.CUSTOM,
            definition={},
            parameters=[
                TemplateParameter(
                    name="param1",
                    type="str",
                    required=True,
                    default_value="default",
                ),
            ],
        )
        self.manager.register_template(template)
        errors = self.manager.validate_parameters("template1", {})
        assert any("missing" in err for err in errors)


class TestParameterReplacement:
    """Test parameter replacement in templates"""

    def setup_method(self):
        """Set up test environment"""
        self.manager = WorkflowTemplateManager()

    def test_replace_string_parameters(self):
        """Test replacing string parameters"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.CUSTOM,
            definition={
                "name": "{{name}} workflow",
                "description": "Created for {{user}}",
            },
        )
        self.manager.register_template(template)
        instance = self.manager.instantiate_template(
            "template1", {"name": "Test", "user": "admin"}
        )
        assert instance["name"] == "Test workflow"
        assert instance["description"] == "Created for admin"

    def test_replace_nested_parameters(self):
        """Test replacing nested parameters"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.CUSTOM,
            definition={
                "nodes": [
                    {
                        "id": "{{node_id}}",
                        "config": {"model": "{{model}}"},
                    }
                ]
            },
        )
        self.manager.register_template(template)
        instance = self.manager.instantiate_template(
            "template1", {"node_id": "node1", "model": "gpt-4"}
        )
        assert instance["nodes"][0]["id"] == "node1"
        assert instance["nodes"][0]["config"]["model"] == "gpt-4"

    def test_replace_list_parameters(self):
        """Test replacing parameters in lists"""
        template = WorkflowTemplate(
            id="template1",
            name="Test Template",
            description="Test",
            category=TemplateCategory.CUSTOM,
            definition={
                "nodes": [
                    {"id": "node1", "name": "{{name}}"},
                    {"id": "node2"},
                ]
            },
        )
        self.manager.register_template(template)
        instance = self.manager.instantiate_template(
            "template1", {"name": "TestNode"}
        )
        assert instance["nodes"][0]["name"] == "TestNode"
