"""A workflow-aware chat client that automatically routes calls through Temporal activities.

This is the primary integration point between Microsoft Agent Framework and Temporal.

``TemporalAwareChatClient`` wraps any Agent Framework chat client and transparently:

- Routes ``get_response`` calls through Temporal activities when running inside a workflow
  (making every LLM call a durable, retryable activity).
- Falls back to calling the underlying client directly when outside a workflow
  (tests, scripts, standalone usage all just work).

Usage is designed to mirror the OpenAI Agents integration: install the plugin, wrap your
client once, create all agents through it, and they are automatically durable with no
per-agent boilerplate.

.. code-block:: python

    client = TemporalAwareChatClient(AzureOpenAIChatClient(credential=...))
    agent = client.as_agent(name="MyAgent", instructions="You are a helpful assistant.")

    # Inside a Temporal workflow — durable, routed through an activity:
    result = await agent.run("What is the weather in Amsterdam?")

    # Outside a workflow (tests, scripts) — calls the real client directly:
    result = await agent.run("What is the weather in Amsterdam?")
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

from agent_framework import (
    ChatResponse,
    FunctionTool,
    Message,
    SupportsChatGetResponse,
)
from agent_framework._tools import FunctionInvocationLayer

from temporalio import workflow
from temporalio.contrib.agent_framework._chat_client_parameters import (
    ChatClientActivityParameters,
)
from temporalio.contrib.agent_framework._invoke_chat_client_activity import (
    ActivityChatClientInput,
    ChatClientActivity,
)

logger = logging.getLogger(__name__)

# Module-level global set by AgentFrameworkPlugin's run_context so that
# TemporalAwareChatClient instances created without explicit chat_client_params
# automatically receive them while the worker is running.
#
# This is a plain global (not a ContextVar) because the Temporal workflow
# sandbox runs in an isolated context where ContextVars set in the worker's
# main context are not visible.  Module globals *are* visible because
# ``temporalio.contrib.agent_framework`` is added to the sandbox's
# passthrough modules.
#
# Mirrors the pattern used by ``set_default_agent_runner`` in the OpenAI
# Agents integration.
_TEMPORAL_CHAT_CLIENT_PARAMS: ChatClientActivityParameters | None = None


class _TemporalRawTransport:
    """Base class providing the raw LLM call — either activity dispatch or direct.

    ``FunctionInvocationLayer.get_response()`` calls ``super().get_response()``
    for each individual LLM request in its tool loop.  Thanks to the MRO::

        TemporalAwareChatClient → FunctionInvocationLayer → _TemporalRawTransport

    that ``super()`` resolves to this class's ``get_response()``, which dispatches
    a single raw LLM call as a Temporal activity (inside workflows) or delegates
    to the real client directly (outside workflows).
    """

    # These are set by TemporalAwareChatClient.__init__
    _real_client: SupportsChatGetResponse | None
    _params: ChatClientActivityParameters | None
    _agent_name: str | None

    def _get_params(self) -> ChatClientActivityParameters:
        """Resolve activity params from constructor arg or the plugin module global."""
        params = self._params or _TEMPORAL_CHAT_CLIENT_PARAMS
        if params is None:
            raise RuntimeError(
                "No ChatClientActivityParameters available.  Either pass "
                "chat_client_params= to TemporalAwareChatClient(), or install "
                "AgentFrameworkPlugin which sets them automatically via run_context."
            )
        return params

    async def get_response(
        self,
        messages: Sequence[Message],
        *,
        stream: bool = False,
        options: Any | None = None,
        **kwargs: Any,
    ) -> ChatResponse:
        """Single raw LLM call — activity inside workflows, direct call outside."""
        if not workflow.in_workflow():
            return await self._real_client.get_response(  # type: ignore[union-attr]
                messages,
                stream=stream,
                options=options,
                **kwargs,
            )

        if stream:
            raise NotImplementedError(
                "Streaming chat responses are not supported inside Temporal workflows. "
                "Use stream=False (the default for agent.run())."
            )

        params = self._get_params()

        # Serialize messages
        serialized_messages = [m.to_dict() for m in messages]

        # Extract and serialize tools as declarations only
        opts_dict: dict[str, Any] = dict(options) if options else {}
        tools_list = opts_dict.pop("tools", None)

        serialized_tools: list[dict[str, Any]] | None = None
        if tools_list:
            serialized_tools = []
            for t in tools_list:
                if isinstance(t, FunctionTool):
                    serialized_tools.append(t.to_dict())
                elif isinstance(t, dict):
                    serialized_tools.append(t)
                elif hasattr(t, "to_dict"):
                    serialized_tools.append(t.to_dict())
                else:
                    logger.warning(
                        "Unsupported tool type %s — skipping serialization", type(t)
                    )

        # Serialize response_format
        response_format = opts_dict.pop("response_format", None)
        if response_format is not None:
            if isinstance(response_format, type):
                try:
                    from pydantic import TypeAdapter

                    opts_dict["response_format"] = {
                        "_type_name": response_format.__name__,
                        "_module": response_format.__module__,
                        "schema": TypeAdapter(response_format).json_schema(),
                    }
                except Exception:
                    logger.warning(
                        "Could not serialize response_format %s — dropping it",
                        response_format,
                    )
            elif isinstance(response_format, dict):
                opts_dict["response_format"] = response_format

        # Disable tool auto-invocation on the activity worker — tool execution
        # happens here in the workflow via FunctionInvocationLayer.
        opts_dict["_disable_function_invocation"] = True

        activity_input = ActivityChatClientInput(
            messages=serialized_messages,
            options=opts_dict if opts_dict else None,
            tools=serialized_tools,
        )

        # Build activity summary
        summary: str | None = None
        if params.summary_override:
            if isinstance(params.summary_override, str):
                summary = params.summary_override
            else:
                summary = params.summary_override.provide(
                    None,
                    opts_dict.get("instructions"),
                    serialized_messages,
                )
        elif self._agent_name:
            summary = self._agent_name

        if params.use_local_activity:
            result = await workflow.execute_local_activity_method(
                ChatClientActivity.invoke_chat_client_activity,
                activity_input,
                summary=summary,
                schedule_to_close_timeout=params.schedule_to_close_timeout,
                schedule_to_start_timeout=params.schedule_to_start_timeout,
                start_to_close_timeout=params.start_to_close_timeout,
                retry_policy=params.retry_policy,
                cancellation_type=params.cancellation_type,
            )
        else:
            result = await workflow.execute_activity_method(
                ChatClientActivity.invoke_chat_client_activity,
                activity_input,
                summary=summary,
                task_queue=params.task_queue,
                schedule_to_close_timeout=params.schedule_to_close_timeout,
                schedule_to_start_timeout=params.schedule_to_start_timeout,
                start_to_close_timeout=params.start_to_close_timeout,
                heartbeat_timeout=params.heartbeat_timeout,
                retry_policy=params.retry_policy,
                cancellation_type=params.cancellation_type,
                versioning_intent=params.versioning_intent,
                priority=params.priority,
            )

        return ChatResponse.from_dict(result)


class TemporalAwareChatClient(FunctionInvocationLayer, _TemporalRawTransport):
    """A drop-in chat client wrapper that makes agents automatically durable in Temporal.

    Inherits from ``FunctionInvocationLayer`` so that the Agent Framework's tool
    execution loop runs **inside the Temporal workflow**.  Each raw LLM call in
    the loop is dispatched as a durable Temporal activity via ``_TemporalRawTransport``.
    Tool functions (including ``activity_as_tool`` wrappers) execute in the workflow
    context where ``workflow.execute_activity()`` is available.

    The MRO is::

        TemporalAwareChatClient → FunctionInvocationLayer → _TemporalRawTransport

    So ``FunctionInvocationLayer.get_response()`` handles tool calls and delegates
    each raw LLM call to ``_TemporalRawTransport.get_response()`` via ``super()``.

    .. warning::
        This class is experimental and may change in future versions.

    Wrap any Agent Framework chat client once.  All agents created via ``as_agent()``
    will automatically be durable when called inside a Temporal workflow, and will
    use the real client directly everywhere else — no ``make_agent_durable()`` calls,
    no per-workflow boilerplate.

    When ``AgentFrameworkPlugin`` is installed, ``ChatClientActivityParameters`` are
    propagated automatically via a contextvar, so you do not need to pass them at
    construction time.

    Args:
        chat_client: The underlying client used outside of workflows and by the activity
            worker.  Typically an ``AzureOpenAIChatClient``, ``OpenAIChatClient``, etc.
        chat_client_params: Optional activity parameters (timeouts, retry policy, …).
            When ``None``, the parameters configured on ``AgentFrameworkPlugin`` are
            used automatically.
        agent_name: Optional name used in Temporal activity summaries.  Set automatically
            by ``as_agent()`` from the agent's ``name`` kwarg.

    Example::

        # 1. Wrap your real chat client once
        client = TemporalAwareChatClient(
            AzureOpenAIChatClient(credential=AzureCliCredential()),
            # chat_client_params optional when AgentFrameworkPlugin is installed
        )

        # 2. Create all agents through the wrapper — they are automatically durable
        agent = client.as_agent(name="WeatherAgent", instructions="...")
        other = client.as_agent(name="SummaryAgent", instructions="...")

        # 3. Run anywhere.  No code changes between workflow and non-workflow contexts.
        result = await agent.run("What is the weather in Seattle?")
    """

    # Marker checked by _convert_agent / make_agent_durable to avoid double-wrapping.
    _is_temporal_wrapper: bool = True

    def __init__(
        self,
        chat_client: SupportsChatGetResponse | None = None,
        chat_client_params: ChatClientActivityParameters | None = None,
        *,
        agent_name: str | None = None,
    ) -> None:
        # Initialize FunctionInvocationLayer — enables the tool execution loop.
        # FIL.get_response() handles tool calls and delegates raw LLM calls to
        # super().get_response(), which is our _raw_get_response() below.
        super().__init__()
        self._real_client = chat_client
        self._params = chat_client_params
        self._agent_name = agent_name

    # ------------------------------------------------------------------
    # as_agent convenience — the key to zero-boilerplate durable agents
    # ------------------------------------------------------------------

    def as_agent(self, **kwargs: Any) -> Any:
        """Create a durable agent without any extra steps.

        Delegates to the underlying client's ``as_agent()`` to build the agent,
        then replaces the agent's ``client`` attribute with a named
        ``TemporalAwareChatClient`` that carries the agent name for Temporal UI
        summaries.  The returned agent is immediately usable inside and outside
        of Temporal workflows.

        When ``_real_client`` is ``None`` (i.e. inside a Temporal workflow where
        the real client cannot be constructed), the Agent is created directly
        with this wrapper as its client.  All LLM calls will be dispatched as
        Temporal activities to the worker that has the real client.

        Args:
            **kwargs: Forwarded verbatim to the underlying client's ``as_agent()``.
                Common kwargs: ``name``, ``instructions``, ``tools``,
                ``response_format``, ``description``.

        Returns:
            An Agent whose LLM calls are automatically durable inside workflows.

        Example::

            client = TemporalAwareChatClient(AzureOpenAIChatClient(...))

            # Both agents are durable — no make_agent_durable() calls needed.
            writer = client.as_agent(name="Writer", instructions="Write content.")
            reviewer = client.as_agent(name="Reviewer", instructions="Review content.")

            # Inside a workflow (no real client available):
            client = TemporalAwareChatClient(None)
            agent = client.as_agent(name="Bot", instructions="Help the user.")
        """
        from agent_framework import Agent

        # Determine the agent name for activity summary labelling.
        agent_name = kwargs.get("name") or self._agent_name

        if self._real_client is not None:
            # Outside workflow — delegate to real client's as_agent(), then swap in wrapper
            agent = self._real_client.as_agent(**kwargs)  # type: ignore[union-attr]
            agent_name = agent_name or getattr(agent, "name", None)

            named_wrapper = TemporalAwareChatClient(
                self._real_client,
                chat_client_params=self._params,
                agent_name=agent_name,
            )
            agent.client = named_wrapper
        else:
            # Inside workflow — no real client, build Agent directly with this wrapper
            named_wrapper = TemporalAwareChatClient(
                None,
                chat_client_params=self._params,
                agent_name=agent_name,
            )
            agent = Agent(named_wrapper, **kwargs)

        return agent

    # ------------------------------------------------------------------
    # Transparent attribute forwarding
    # ------------------------------------------------------------------

    def __getattr__(self, name: str) -> Any:
        """Forward any unknown attribute to the underlying chat client.

        This allows TemporalAwareChatClient to be used wherever the concrete
        client class would be used (capability flags, custom methods, etc.).

        The guard on ``_real_client`` prevents infinite recursion if the object
        is deep-copied or unpickled before ``__init__`` has run (Python calls
        ``__getattr__`` when an attribute is missing from ``__dict__``, and
        without the guard accessing ``self._real_client`` inside ``__getattr__``
        would loop indefinitely).
        """
        if name == "_real_client":
            raise AttributeError(
                f"'{type(self).__name__}' object has no attribute '_real_client' "
                "(was __init__ called?)"
            )
        if self._real_client is None:
            raise AttributeError(
                f"'{type(self).__name__}' has no real client and no attribute '{name}'. "
                "When used inside a workflow, only get_response() and as_agent() are available."
            )
        return getattr(self._real_client, name)
