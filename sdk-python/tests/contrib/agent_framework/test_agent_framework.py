"""Tests for the Microsoft Agent Framework Temporal integration.

Covers:
- Public API imports
- activity_as_tool schema generation (the Agent Framework introspects __signature__)
- TemporalAwareChatClient: out-of-workflow direct calls, as_agent wiring, contextvar params
- Workflow path: serialization -> activity dispatch -> deserialization (mocked)
- make_agent_durable idempotency
- TestChatClient and AgentEnvironment testing utilities
"""

import asyncio
import inspect
from datetime import timedelta
from typing import Annotated
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import BaseModel, Field

from agent_framework import Agent, ChatResponse, FunctionTool, Message

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _MockRealClient:
    """Minimal chat client that records calls and returns canned responses."""

    _is_temporal_wrapper = False

    def __init__(self, response_text: str = "mock response") -> None:
        self.response_text = response_text
        self.calls: list[tuple] = []

    async def get_response(self, messages, *, stream=False, options=None, **kwargs):
        self.calls.append((messages, options))
        return ChatResponse(messages=[Message(role="assistant", text=self.response_text)])

    def as_agent(self, **kwargs):
        return Agent(self, **kwargs)


def _make_agent(name: str = "TestAgent", response_text: str = "ok") -> tuple:
    """Return (real_client, agent) pair."""
    real_client = _MockRealClient(response_text)
    agent = real_client.as_agent(name=name, instructions="Be helpful")
    return real_client, agent


# ---------------------------------------------------------------------------
# 1. Public API imports
# ---------------------------------------------------------------------------


def test_public_api_imports():
    from temporalio.contrib.agent_framework import (
        AgentFrameworkPayloadConverter,
        AgentFrameworkPlugin,
        AgentFrameworkWorkflowError,
        ChatClientActivityParameters,
        ChatClientSummaryProvider,
        TemporalAwareChatClient,
        ToolSerializationError,
        testing,
        workflow,
    )

    assert AgentFrameworkPlugin is not None
    assert TemporalAwareChatClient is not None
    assert ChatClientActivityParameters is not None


def test_workflow_module_exports():
    from temporalio.contrib.agent_framework.workflow import (
        activity_as_tool,
        make_agent_durable,
        AgentFrameworkWorkflowError,
        ToolSerializationError,
    )

    assert callable(activity_as_tool)
    assert callable(make_agent_durable)


def test_testing_module_exports():
    from temporalio.contrib.agent_framework.testing import (
        AgentEnvironment,
        TestChatClient,
    )

    assert AgentEnvironment is not None
    assert TestChatClient is not None


# ---------------------------------------------------------------------------
# 2. activity_as_tool — schema generation (the critical fix)
# ---------------------------------------------------------------------------

from temporalio import activity as temporal_activity


@temporal_activity.defn
async def get_weather(city: str, units: str = "celsius") -> str:
    """Get the current weather for a city."""
    return f"Weather in {city}: sunny, 20{units}"


@temporal_activity.defn
async def search_docs(
    query: Annotated[str, Field(description="The search query")],
    max_results: int = 5,
) -> str:
    """Search documentation."""
    return f"Results for {query}"


@temporal_activity.defn
async def no_params_activity() -> str:
    """Activity with no parameters."""
    return "done"


def test_activity_as_tool_requires_timeout():
    from temporalio.contrib.agent_framework.workflow import activity_as_tool

    with pytest.raises(ValueError, match="start_to_close_timeout or schedule_to_close_timeout"):
        activity_as_tool(get_weather)  # no timeout supplied


def test_activity_as_tool_returns_function_tool():
    from temporalio.contrib.agent_framework.workflow import activity_as_tool

    tool = activity_as_tool(get_weather, start_to_close_timeout=timedelta(seconds=10))

    assert isinstance(tool, FunctionTool)
    assert tool.name == "get_weather"
    assert tool.description == "Get the current weather for a city."


def test_activity_as_tool_schema_has_correct_parameters():
    """Core fix: schema must include typed parameters (not empty) so the LLM knows what to pass."""
    from temporalio.contrib.agent_framework.workflow import activity_as_tool

    tool = activity_as_tool(get_weather, start_to_close_timeout=timedelta(seconds=10))
    schema = tool.to_json_schema_spec()

    params = schema["function"]["parameters"]
    assert "city" in params["properties"], "Required param 'city' missing from schema"
    assert "units" in params["properties"], "Optional param 'units' missing from schema"
    assert params["properties"]["city"]["type"] == "string"
    assert params["properties"]["units"]["type"] == "string"
    assert "city" in params["required"]
    assert "units" not in params["required"]  # has default


def test_activity_as_tool_schema_survives_serialization_roundtrip():
    """Schema must survive FunctionTool.to_dict() / from_dict() — crucial for activity boundary."""
    from temporalio.contrib.agent_framework.workflow import activity_as_tool

    tool = activity_as_tool(get_weather, start_to_close_timeout=timedelta(seconds=10))
    d = tool.to_dict()
    reconstructed = FunctionTool.from_dict(d)

    schema = reconstructed.to_json_schema_spec()
    params = schema["function"]["parameters"]
    assert "city" in params["properties"]
    assert "units" in params["properties"]


def test_activity_as_tool_annotated_field_description():
    """Annotated[str, Field(description=...)] should appear in the schema."""
    from temporalio.contrib.agent_framework.workflow import activity_as_tool

    tool = activity_as_tool(search_docs, start_to_close_timeout=timedelta(seconds=10))
    schema = tool.to_json_schema_spec()
    params = schema["function"]["parameters"]
    assert "query" in params["properties"]
    # description from Field should propagate
    query_schema = params["properties"]["query"]
    assert query_schema.get("description") or query_schema.get("title")


def test_activity_as_tool_no_params_activity():
    """Activity with no parameters should produce a schema with empty properties."""
    from temporalio.contrib.agent_framework.workflow import activity_as_tool

    tool = activity_as_tool(no_params_activity, start_to_close_timeout=timedelta(seconds=10))
    schema = tool.to_json_schema_spec()
    params = schema["function"]["parameters"]
    # Either empty properties or no required keys
    assert isinstance(params.get("properties", {}), dict)
    assert params.get("required", []) == []


def test_activity_as_tool_rejects_bare_function():
    from temporalio.contrib.agent_framework.workflow import activity_as_tool
    from temporalio.exceptions import ApplicationError

    async def bare(city: str) -> str:
        return city

    with pytest.raises(ApplicationError, match="activity decorator"):
        activity_as_tool(bare, start_to_close_timeout=timedelta(seconds=10))


# ---------------------------------------------------------------------------
# 3. TemporalAwareChatClient — out-of-workflow path
# ---------------------------------------------------------------------------

from temporalio.contrib.agent_framework import TemporalAwareChatClient
from temporalio.contrib.agent_framework._chat_client_parameters import (
    ChatClientActivityParameters,
)


@pytest.mark.asyncio
async def test_temporal_aware_client_calls_real_client_outside_workflow():
    """Outside a workflow, get_response must delegate directly to the real client."""
    real_client = _MockRealClient("hello world")
    tac = TemporalAwareChatClient(real_client, chat_client_params=ChatClientActivityParameters())

    messages = [Message(role="user", text="hi")]
    response = await tac.get_response(messages, options={})

    assert response.text == "hello world"
    assert len(real_client.calls) == 1


@pytest.mark.asyncio
async def test_temporal_aware_client_passes_options_through():
    real_client = _MockRealClient()
    tac = TemporalAwareChatClient(real_client)
    messages = [Message(role="user", text="hi")]

    captured_options = []

    async def spy(msgs, *, stream=False, options=None, **kw):
        captured_options.append(options)
        return ChatResponse(messages=[Message(role="assistant", text="ok")])

    real_client.get_response = spy
    await tac.get_response(messages, options={"temperature": 0.5})

    assert captured_options[0] == {"temperature": 0.5}


# ---------------------------------------------------------------------------
# 4. TemporalAwareChatClient — as_agent wiring
# ---------------------------------------------------------------------------


def test_as_agent_wraps_client_with_named_wrapper():
    """as_agent() must inject a TemporalAwareChatClient with the agent's name."""
    real_client = _MockRealClient()
    tac = TemporalAwareChatClient(real_client)

    agent = tac.as_agent(name="WeatherBot", instructions="Be helpful")

    assert isinstance(agent.client, TemporalAwareChatClient)
    assert agent.client._agent_name == "WeatherBot"
    assert agent.client._real_client is real_client


def test_as_agent_each_agent_gets_own_named_wrapper():
    """Two agents created from same TemporalAwareChatClient must have independent wrappers."""
    real_client = _MockRealClient()
    tac = TemporalAwareChatClient(real_client)

    writer = tac.as_agent(name="Writer", instructions="Write")
    reviewer = tac.as_agent(name="Reviewer", instructions="Review")

    assert writer.client._agent_name == "Writer"
    assert reviewer.client._agent_name == "Reviewer"
    assert writer.client is not reviewer.client


def test_as_agent_wrapper_preserves_real_client():
    """The named wrapper must hold a reference to the same real client."""
    real_client = _MockRealClient()
    tac = TemporalAwareChatClient(real_client)
    agent = tac.as_agent(name="A", instructions="")

    assert agent.client._real_client is real_client


def test_is_temporal_wrapper_marker():
    real_client = _MockRealClient()
    tac = TemporalAwareChatClient(real_client)
    assert tac._is_temporal_wrapper is True
    assert real_client._is_temporal_wrapper is False


def test_getattr_forwarding():
    """Unknown attributes should forward to the real client."""

    class ClientWithExtra(_MockRealClient):
        custom_flag = True

    real_client = ClientWithExtra()
    tac = TemporalAwareChatClient(real_client)
    assert tac.custom_flag is True


def test_getattr_guard_against_missing_real_client():
    """__getattr__ must not recurse if _real_client itself is missing."""
    from temporalio.contrib.agent_framework._temporal_aware_chat_client import (
        TemporalAwareChatClient as TAC,
    )

    obj = object.__new__(TAC)  # bypass __init__
    with pytest.raises(AttributeError):
        _ = obj.anything


# ---------------------------------------------------------------------------
# 5. TemporalAwareChatClient — params resolution
# ---------------------------------------------------------------------------

from temporalio.contrib.agent_framework import _temporal_aware_chat_client as _tac_module


@pytest.mark.asyncio
async def test_get_params_raises_when_no_params_and_no_contextvar():
    """Should raise RuntimeError when no params available at all."""
    real_client = _MockRealClient()
    tac = TemporalAwareChatClient(real_client)  # no params

    # Reset module global to ensure it's clear
    previous = _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS
    _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS = None
    try:
        with pytest.raises(RuntimeError, match="ChatClientActivityParameters"):
            tac._get_params()
    finally:
        _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS = previous


def test_get_params_reads_from_module_global():
    """When no params passed at construction, should read from module global."""
    real_client = _MockRealClient()
    tac = TemporalAwareChatClient(real_client)  # no params

    params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=30))
    previous = _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS
    _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS = params
    try:
        resolved = tac._get_params()
        assert resolved is params
    finally:
        _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS = previous


def test_get_params_constructor_takes_precedence_over_module_global():
    """Explicitly passed params must win over the module global."""
    real_client = _MockRealClient()
    explicit_params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=10))
    tac = TemporalAwareChatClient(real_client, chat_client_params=explicit_params)

    contextvar_params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=999))
    previous = _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS
    _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS = contextvar_params
    try:
        resolved = tac._get_params()
        assert resolved is explicit_params
    finally:
        _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS = previous


# ---------------------------------------------------------------------------
# 6. TemporalAwareChatClient — in-workflow path (mocked)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_in_workflow_dispatches_activity():
    """In workflow, get_response must serialize and call execute_activity_method."""
    real_client = _MockRealClient()
    params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=30))
    tac = TemporalAwareChatClient(real_client, chat_client_params=params, agent_name="Bot")

    expected_response = ChatResponse(messages=[Message(role="assistant", text="activity result")])

    with (
        patch("temporalio.contrib.agent_framework._temporal_aware_chat_client.workflow") as mock_wf,
    ):
        mock_wf.in_workflow.return_value = True
        mock_wf.execute_activity_method = AsyncMock(return_value=expected_response.to_dict())

        messages = [Message(role="user", text="hello")]
        result = await tac.get_response(messages, options={})

    assert result.text == "activity result"
    # real client must NOT have been called
    assert len(real_client.calls) == 0
    mock_wf.execute_activity_method.assert_called_once()


@pytest.mark.asyncio
async def test_in_workflow_serializes_messages_correctly():
    """Messages must be serialized to dicts before crossing the activity boundary."""
    real_client = _MockRealClient()
    params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=30))
    tac = TemporalAwareChatClient(real_client, chat_client_params=params)

    expected_response = ChatResponse(messages=[Message(role="assistant", text="ok")])
    captured_inputs = []

    async def mock_execute(fn, input, **kwargs):
        captured_inputs.append(input)
        return expected_response.to_dict()

    with patch("temporalio.contrib.agent_framework._temporal_aware_chat_client.workflow") as mock_wf:
        mock_wf.in_workflow.return_value = True
        mock_wf.execute_activity_method = mock_execute

        messages = [Message(role="user", text="test")]
        await tac.get_response(messages, options={})

    assert len(captured_inputs) == 1
    activity_input = captured_inputs[0]
    # messages must be serialized dicts
    assert isinstance(activity_input.messages, list)
    assert isinstance(activity_input.messages[0], dict)
    assert activity_input.messages[0].get("role") == "user"


@pytest.mark.asyncio
async def test_in_workflow_tools_serialized_without_func():
    """FunctionTool callables must not cross the activity boundary — only declarations."""

    async def my_func(x: str) -> str:
        return x

    tool = FunctionTool(name="my_tool", description="A tool", func=my_func)

    real_client = _MockRealClient()
    params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=30))
    tac = TemporalAwareChatClient(real_client, chat_client_params=params)
    expected = ChatResponse(messages=[Message(role="assistant", text="ok")])
    captured = []

    async def mock_execute(fn, input, **kwargs):
        captured.append(input)
        return expected.to_dict()

    with patch("temporalio.contrib.agent_framework._temporal_aware_chat_client.workflow") as mock_wf:
        mock_wf.in_workflow.return_value = True
        mock_wf.execute_activity_method = mock_execute

        await tac.get_response(
            [Message(role="user", text="hi")],
            options={"tools": [tool]},
        )

    tool_list = captured[0].tools
    assert tool_list is not None
    assert len(tool_list) == 1
    # Must be a dict, not a live FunctionTool with a callable
    assert isinstance(tool_list[0], dict)
    assert tool_list[0]["name"] == "my_tool"


@pytest.mark.asyncio
async def test_in_workflow_response_format_serialized():
    """A Pydantic model response_format must be serialized with _module and _type_name."""

    class MyOutput(BaseModel):
        answer: str

    real_client = _MockRealClient()
    params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=30))
    tac = TemporalAwareChatClient(real_client, chat_client_params=params)
    expected = ChatResponse(messages=[Message(role="assistant", text="serialized")])
    captured = []

    async def mock_execute(fn, input, **kwargs):
        captured.append(input)
        return expected.to_dict()

    with patch("temporalio.contrib.agent_framework._temporal_aware_chat_client.workflow") as mock_wf:
        mock_wf.in_workflow.return_value = True
        mock_wf.execute_activity_method = mock_execute

        await tac.get_response(
            [Message(role="user", text="hi")],
            options={"response_format": MyOutput},
        )

    opts = captured[0].options
    assert opts is not None
    assert "response_format" in opts
    rf = opts["response_format"]
    assert isinstance(rf, dict)
    assert rf["_type_name"] == "MyOutput"
    assert "agent_framework" in rf["_module"] or "test" in rf["_module"]
    assert "schema" in rf


@pytest.mark.asyncio
async def test_in_workflow_streaming_transport_raises():
    """The raw transport raises NotImplementedError for stream=True."""
    from temporalio.contrib.agent_framework._temporal_aware_chat_client import _TemporalRawTransport

    real_client = _MockRealClient()
    transport = _TemporalRawTransport()
    transport._real_client = real_client
    transport._params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=30))
    transport._agent_name = None

    with patch("temporalio.contrib.agent_framework._temporal_aware_chat_client.workflow") as mock_wf:
        mock_wf.in_workflow.return_value = True

        with pytest.raises(NotImplementedError, match="Streaming"):
            await transport.get_response([Message(role="user", text="hi")], stream=True)


# ---------------------------------------------------------------------------
# 7. make_agent_durable
# ---------------------------------------------------------------------------

from temporalio.contrib.agent_framework.workflow import make_agent_durable


def test_make_agent_durable_wraps_client():
    _, agent = _make_agent()
    params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=10))

    result = make_agent_durable(agent, params)

    assert result is agent  # same instance
    assert isinstance(agent.client, TemporalAwareChatClient)
    assert agent.client._is_temporal_wrapper is True


def test_make_agent_durable_is_idempotent():
    """Calling make_agent_durable twice must not double-wrap."""
    _, agent = _make_agent()
    params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=10))

    make_agent_durable(agent, params)
    first_wrapper = agent.client

    make_agent_durable(agent, params)
    assert agent.client is first_wrapper  # no second wrap


def test_make_agent_durable_preserves_real_client():
    real_client, agent = _make_agent()
    params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=10))

    make_agent_durable(agent, params)

    assert agent.client._real_client is real_client


# ---------------------------------------------------------------------------
# 8. TestChatClient
# ---------------------------------------------------------------------------

from temporalio.contrib.agent_framework.testing import TestChatClient


@pytest.mark.asyncio
async def test_test_chat_client_returning_text():
    client = TestChatClient.returning_text(["first", "second", "third"])
    msgs = [Message(role="user", text="hi")]

    r1 = await client.get_response(msgs)
    r2 = await client.get_response(msgs)
    r3 = await client.get_response(msgs)

    assert r1.text == "first"
    assert r2.text == "second"
    assert r3.text == "third"


@pytest.mark.asyncio
async def test_test_chat_client_returning_responses():
    responses = [
        ChatResponse(messages=[Message(role="assistant", text="a")]),
        ChatResponse(messages=[Message(role="assistant", text="b")]),
    ]
    client = TestChatClient.returning_responses(responses)
    msgs = [Message(role="user", text="hi")]

    r1 = await client.get_response(msgs)
    r2 = await client.get_response(msgs)

    assert r1.text == "a"
    assert r2.text == "b"


@pytest.mark.asyncio
async def test_test_chat_client_exhausted_raises():
    """When the canned response list is exhausted the client must raise.

    PEP 479 converts StopIteration raised inside a coroutine into RuntimeError,
    so that is what callers observe at the await site.
    """
    client = TestChatClient.returning_text(["only one"])
    msgs = [Message(role="user", text="hi")]
    await client.get_response(msgs)

    # PEP 479: StopIteration inside async → RuntimeError
    with pytest.raises((StopIteration, RuntimeError)):
        await client.get_response(msgs)


# ---------------------------------------------------------------------------
# 9. AgentEnvironment
# ---------------------------------------------------------------------------

from temporalio.contrib.agent_framework.testing import AgentEnvironment
from temporalio.contrib.agent_framework import AgentFrameworkPlugin


@pytest.mark.asyncio
async def test_agent_environment_enters_cleanly():
    mock_client = TestChatClient.returning_text(["hello"])
    async with AgentEnvironment(chat_client=mock_client) as env:
        assert env.agent_framework_plugin is not None
        assert isinstance(env.agent_framework_plugin, AgentFrameworkPlugin)


@pytest.mark.asyncio
async def test_agent_environment_temporal_chat_client():
    mock_client = TestChatClient.returning_text(["hi"])
    async with AgentEnvironment(chat_client=mock_client) as env:
        tac = env.temporal_chat_client
        assert isinstance(tac, TemporalAwareChatClient)
        assert tac._real_client is mock_client


@pytest.mark.asyncio
async def test_agent_environment_temporal_chat_client_calls_real_client_outside_workflow():
    """Agents created via env.temporal_chat_client work directly outside a workflow."""
    mock_client = TestChatClient.returning_text(["test response"])

    async with AgentEnvironment(chat_client=mock_client) as env:
        tac = env.temporal_chat_client
        response = await tac.get_response([Message(role="user", text="hi")])
        assert response.text == "test response"


def test_agent_environment_raises_before_entering():
    env = AgentEnvironment()
    with pytest.raises(RuntimeError, match="must be entered"):
        _ = env.agent_framework_plugin


def test_agent_environment_temporal_chat_client_raises_without_client():
    async def _run():
        async with AgentEnvironment() as env:  # no chat_client
            _ = env.temporal_chat_client

    with pytest.raises(RuntimeError):
        asyncio.run(_run())


# ---------------------------------------------------------------------------
# 10. AgentFrameworkPlugin
# ---------------------------------------------------------------------------

from temporalio.contrib.agent_framework import AgentFrameworkPlugin


def test_plugin_sets_default_timeout():
    """Plugin should add a default 60s timeout when none is provided."""
    plugin = AgentFrameworkPlugin()
    assert plugin.chat_client_params.start_to_close_timeout == timedelta(seconds=60)


def test_plugin_respects_explicit_timeout():
    params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=120))
    plugin = AgentFrameworkPlugin(chat_client_params=params)
    assert plugin.chat_client_params.start_to_close_timeout == timedelta(seconds=120)


def test_plugin_run_context_sets_global():
    """run_context must inject chat_client_params into the module global."""
    params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=45))
    plugin = AgentFrameworkPlugin(chat_client_params=params)

    async def _run():
        # Emulate what the worker does: enter run_context then check the global
        async with plugin.run_context():
            return _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS

    result = asyncio.run(_run())
    assert result is params


def test_plugin_run_context_resets_global_on_exit():
    """After run_context exits, the module global must be cleared."""
    params = ChatClientActivityParameters(start_to_close_timeout=timedelta(seconds=45))
    plugin = AgentFrameworkPlugin(chat_client_params=params)

    async def _run():
        async with plugin.run_context():
            pass
        return _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS

    result = asyncio.run(_run())
    assert result is None
