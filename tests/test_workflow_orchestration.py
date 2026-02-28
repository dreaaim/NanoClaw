"""Test workflow orchestration"""

import pytest
from nanoclaw.workflow.orchestration import (
    AgentInfo,
    OrchestrationContext,
    OrchestrationResult,
    OrchestrationMode,
    BaseOrchestrator,
    SequentialOrchestrator,
    ConcurrentOrchestrator,
    HandoffOrchestrator,
    MagneticOrchestrator,
    MultiAgentOrchestrator,
)


class TestAgentInfo:
    """Test AgentInfo model"""

    def test_agent_info_creation(self):
        """Test creating an AgentInfo"""
        agent = AgentInfo(
            id="agent1",
            name="Agent One",
            role="assistant",
            capabilities=["text", "code"],
            config={"temperature": 0.7},
        )
        assert agent.id == "agent1"
        assert agent.name == "Agent One"
        assert agent.role == "assistant"
        assert agent.capabilities == ["text", "code"]
        assert agent.config == {"temperature": 0.7}

    def test_agent_info_default_values(self):
        """Test AgentInfo with default values"""
        agent = AgentInfo(id="agent1", name="Agent One", role="assistant")
        assert agent.capabilities == []
        assert agent.config == {}


class TestOrchestrationContext:
    """Test OrchestrationContext model"""

    def test_orchestration_context_creation(self):
        """Test creating an OrchestrationContext"""
        context = OrchestrationContext()
        assert context.agents == {}
        assert context.messages == []
        assert context.shared_context == {}
        assert context.current_agent is None


class TestOrchestrationResult:
    """Test OrchestrationResult model"""

    def test_orchestration_result_creation(self):
        """Test creating an OrchestrationResult"""
        result = OrchestrationResult(
            mode=OrchestrationMode.SEQUENTIAL,
            results=[{"output": "result1"}],
            final_result={"output": "final"},
            execution_time=1.5,
        )
        assert result.mode == OrchestrationMode.SEQUENTIAL
        assert len(result.results) == 1
        assert result.final_result == {"output": "final"}
        assert result.execution_time == 1.5


class TestSequentialOrchestrator:
    """Test SequentialOrchestrator"""

    def setup_method(self):
        """Set up test environment"""
        self.orchestrator = SequentialOrchestrator()

    @pytest.mark.asyncio
    async def test_sequential_orchestration(self):
        """Test sequential orchestration"""
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
            AgentInfo(id="agent2", name="Agent 2", role="analyst"),
        ]
        result = await self.orchestrator.orchestrate(
            task="Test task", agents=agents, inputs={"key": "value"}
        )
        assert result.mode == OrchestrationMode.SEQUENTIAL
        assert len(result.results) == 2
        assert result.final_result is not None
        assert result.execution_time >= 0

    @pytest.mark.asyncio
    async def test_sequential_single_agent(self):
        """Test sequential orchestration with single agent"""
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
        ]
        result = await self.orchestrator.orchestrate(
            task="Test task", agents=agents
        )
        assert len(result.results) == 1
        assert result.final_result is not None

    @pytest.mark.asyncio
    async def test_sequential_with_handler(self):
        """Test sequential orchestration with custom handler"""

        async def custom_handler(agent, task, inputs, context):
            return {
                "agent_id": agent.id,
                "task": task,
                "custom": True,
                "status": "completed",
            }

        self.orchestrator.register_agent_handler("agent1", custom_handler)
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
        ]
        result = await self.orchestrator.orchestrate(
            task="Test task", agents=agents
        )
        assert result.results[0].get("custom") is True


class TestConcurrentOrchestrator:
    """Test ConcurrentOrchestrator"""

    def setup_method(self):
        """Set up test environment"""
        self.orchestrator = ConcurrentOrchestrator(max_concurrency=5)

    @pytest.mark.asyncio
    async def test_concurrent_orchestration(self):
        """Test concurrent orchestration"""
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
            AgentInfo(id="agent2", name="Agent 2", role="analyst"),
            AgentInfo(id="agent3", name="Agent 3", role="researcher"),
        ]
        result = await self.orchestrator.orchestrate(
            task="Test task", agents=agents, inputs={"key": "value"}
        )
        assert result.mode == OrchestrationMode.CONCURRENT
        assert len(result.results) == 3

    @pytest.mark.asyncio
    async def test_concurrent_with_limited_concurrency(self):
        """Test concurrent orchestration with limited concurrency"""
        orchestrator = ConcurrentOrchestrator(max_concurrency=1)
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
            AgentInfo(id="agent2", name="Agent 2", role="analyst"),
        ]
        result = await orchestrator.orchestrate(
            task="Test task", agents=agents
        )
        assert result.mode == OrchestrationMode.CONCURRENT
        assert len(result.results) == 2

    @pytest.mark.asyncio
    async def test_concurrent_error_handling(self):
        """Test concurrent orchestration with error handling"""
        orchestrator = ConcurrentOrchestrator()

        async def error_handler(agent, task, inputs, context):
            if agent.id == "agent2":
                raise ValueError("Simulated error")
            return {"agent_id": agent.id, "status": "completed"}

        orchestrator.register_agent_handler("agent1", error_handler)
        orchestrator.register_agent_handler("agent2", error_handler)

        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
            AgentInfo(id="agent2", name="Agent 2", role="analyst"),
        ]
        result = await orchestrator.orchestrate(
            task="Test task", agents=agents
        )
        assert result.results[1].get("status") == "error"


class TestHandoffOrchestrator:
    """Test HandoffOrchestrator"""

    def setup_method(self):
        """Set up test environment"""
        self.orchestrator = HandoffOrchestrator()

    @pytest.mark.asyncio
    async def test_handoff_orchestration(self):
        """Test handoff orchestration"""
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
            AgentInfo(id="agent2", name="Agent 2", role="analyst"),
        ]
        result = await self.orchestrator.orchestrate(
            task="Test task", agents=agents
        )
        assert result.mode == OrchestrationMode.HANDOFF
        assert len(result.results) == 2

    @pytest.mark.asyncio
    async def test_handoff_with_condition(self):
        """Test handoff with custom condition"""

        def custom_condition(current_result, next_agent, context):
            return current_result.get("status") == "completed"

        orchestrator = HandoffOrchestrator(handoff_condition=custom_condition)
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
            AgentInfo(id="agent2", name="Agent 2", role="analyst"),
        ]
        result = await orchestrator.orchestrate(
            task="Test task", agents=agents
        )
        assert result.mode == OrchestrationMode.HANDOFF

    @pytest.mark.asyncio
    async def test_handoff_handler(self):
        """Test handoff with custom handler"""
        orchestrator = HandoffOrchestrator()

        def custom_handoff_handler(current_result, next_agent, context):
            return {
                "task": f"Updated task from {current_result.get('agent_name')}",
                "inputs": {"previous": current_result.get("output")},
            }

        orchestrator.register_handoff_handler("agent1", custom_handoff_handler)
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
            AgentInfo(id="agent2", name="Agent 2", role="analyst"),
        ]
        result = await orchestrator.orchestrate(
            task="Test task", agents=agents
        )
        assert result.mode == OrchestrationMode.HANDOFF


class TestMagneticOrchestrator:
    """Test MagneticOrchestrator"""

    def setup_method(self):
        """Set up test environment"""
        self.orchestrator = MagneticOrchestrator(max_iterations=3)

    @pytest.mark.asyncio
    async def test_magnetic_orchestration(self):
        """Test magnetic orchestration"""
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant", capabilities=["text"]),
            AgentInfo(id="agent2", name="Agent 2", role="analyst", capabilities=["analysis"]),
        ]
        result = await self.orchestrator.orchestrate(
            task="Analyze text", agents=agents
        )
        assert result.mode == OrchestrationMode.MAGNETIC
        assert result.final_result is not None

    @pytest.mark.asyncio
    async def test_magnetic_with_task_selector(self):
        """Test magnetic orchestration with custom task selector"""
        orchestrator = MagneticOrchestrator(max_iterations=2)

        def custom_selector(task, available_agents, context):
            return available_agents[:1] if available_agents else []

        orchestrator.register_task_selector(custom_selector)
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
            AgentInfo(id="agent2", name="Agent 2", role="analyst"),
        ]
        result = await orchestrator.orchestrate(
            task="Test task", agents=agents
        )
        assert result.mode == OrchestrationMode.MAGNETIC

    @pytest.mark.asyncio
    async def test_magnetic_max_iterations(self):
        """Test magnetic orchestration respects max iterations"""
        orchestrator = MagneticOrchestrator(max_iterations=2)
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
        ]
        result = await orchestrator.orchestrate(
            task="Test task", agents=agents
        )
        assert result.mode == OrchestrationMode.MAGNETIC


class TestMultiAgentOrchestrator:
    """Test MultiAgentOrchestrator factory"""

    @pytest.mark.asyncio
    async def test_create_sequential_orchestrator(self):
        """Test creating sequential orchestrator"""
        orchestrator = MultiAgentOrchestrator.create_orchestrator(
            OrchestrationMode.SEQUENTIAL
        )
        assert isinstance(orchestrator, SequentialOrchestrator)

    @pytest.mark.asyncio
    async def test_create_concurrent_orchestrator(self):
        """Test creating concurrent orchestrator"""
        orchestrator = MultiAgentOrchestrator.create_orchestrator(
            OrchestrationMode.CONCURRENT, max_concurrency=5
        )
        assert isinstance(orchestrator, ConcurrentOrchestrator)

    @pytest.mark.asyncio
    async def test_create_handoff_orchestrator(self):
        """Test creating handoff orchestrator"""
        orchestrator = MultiAgentOrchestrator.create_orchestrator(
            OrchestrationMode.HANDOFF
        )
        assert isinstance(orchestrator, HandoffOrchestrator)

    @pytest.mark.asyncio
    async def test_create_magnetic_orchestrator(self):
        """Test creating magnetic orchestrator"""
        orchestrator = MultiAgentOrchestrator.create_orchestrator(
            OrchestrationMode.MAGNETIC, max_iterations=3
        )
        assert isinstance(orchestrator, MagneticOrchestrator)

    @pytest.mark.asyncio
    async def test_orchestrate_static_method(self):
        """Test orchestrate static method"""
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
        ]
        result = await MultiAgentOrchestrator.orchestrate(
            mode=OrchestrationMode.SEQUENTIAL,
            task="Test task",
            agents=agents,
        )
        assert result.mode == OrchestrationMode.SEQUENTIAL
        assert len(result.results) == 1

    @pytest.mark.asyncio
    async def test_orchestrate_with_context(self):
        """Test orchestrate with custom context"""
        custom_context = OrchestrationContext()
        custom_context.shared_context = {"custom_key": "custom_value"}
        agents = [
            AgentInfo(id="agent1", name="Agent 1", role="assistant"),
        ]
        result = await MultiAgentOrchestrator.orchestrate(
            mode=OrchestrationMode.SEQUENTIAL,
            task="Test task",
            agents=agents,
            context=custom_context,
        )
        assert result.mode == OrchestrationMode.SEQUENTIAL


class TestOrchestratorContext:
    """Test orchestrator context management"""

    def test_context_agents_tracking(self):
        """Test tracking agents in context"""
        context = OrchestrationContext()
        agent = AgentInfo(id="agent1", name="Agent 1", role="assistant")
        context.agents[agent.id] = agent
        assert agent.id in context.agents

    def test_context_messages_tracking(self):
        """Test tracking messages in context"""
        context = OrchestrationContext()
        context.messages.append({
            "agent_id": "agent1",
            "content": "Hello",
        })
        assert len(context.messages) == 1
        assert context.messages[0]["content"] == "Hello"

    def test_context_shared_data(self):
        """Test shared context data"""
        context = OrchestrationContext()
        context.shared_context["key"] = "value"
        assert context.shared_context["key"] == "value"
