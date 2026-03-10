"""Workflow-specific primitives for working with the Microsoft Agent Framework in a workflow context."""

import functools
import inspect
from collections.abc import Callable
from datetime import timedelta
from typing import Any

from agent_framework import (
    Agent,
    FunctionTool,
)

from temporalio import activity
from temporalio import workflow as temporal_workflow
from temporalio.common import Priority, RetryPolicy
from temporalio.exceptions import ApplicationError, TemporalError
from temporalio.workflow import (
    ActivityCancellationType,
    VersioningIntent,
)

from temporalio.contrib.agent_framework._agent_converter import _convert_agent
from temporalio.contrib.agent_framework._chat_client_parameters import (
    ChatClientActivityParameters,
)
from temporalio.contrib.agent_framework._temporal_aware_chat_client import (
    TemporalAwareChatClient,
)


def activity_as_tool(
    fn: Callable,
    *,
    task_queue: str | None = None,
    schedule_to_close_timeout: timedelta | None = None,
    schedule_to_start_timeout: timedelta | None = None,
    start_to_close_timeout: timedelta | None = None,
    heartbeat_timeout: timedelta | None = None,
    retry_policy: RetryPolicy | None = None,
    cancellation_type: ActivityCancellationType = ActivityCancellationType.TRY_CANCEL,
    activity_id: str | None = None,
    versioning_intent: VersioningIntent | None = None,
    summary: str | None = None,
    priority: Priority = Priority.default,
) -> FunctionTool:
    """Convert a single Temporal activity function to a Microsoft Agent Framework tool.

    .. warning::
        This API is experimental and may change in future versions.
        Use with caution in production environments.

    This function takes a Temporal activity function and converts it into a
    FunctionTool that can be used by an agent to execute the activity
    during workflow execution.

    Args:
        fn: A Temporal activity function to convert to a tool.

    Returns:
        A FunctionTool that wraps the provided activity.

    Raises:
        ApplicationError: If the function is not properly decorated as a Temporal activity.

    Example:
        >>> @activity.defn
        >>> async def get_weather(city: str) -> str:
        ...     \"\"\"Get the weather for a given city.\"\"\"
        ...     return f"Weather in {city}: sunny"
        >>>
        >>> tool = activity_as_tool(
        ...     get_weather,
        ...     start_to_close_timeout=timedelta(seconds=10),
        ... )
    """
    ret = activity._Definition.from_callable(fn)
    if not ret:
        raise ApplicationError(
            "Bare function without activity decorator is not supported. "
            "Use @activity.defn on the function first.",
            "invalid_tool",
        )
    if ret.name is None:
        raise ApplicationError(
            "Input activity must have a name to be made into a tool",
            "invalid_tool",
        )

    # Require at least one timeout so the activity doesn't hang indefinitely.
    if start_to_close_timeout is None and schedule_to_close_timeout is None:
        raise ValueError(
            "activity_as_tool requires start_to_close_timeout or "
            "schedule_to_close_timeout to be set."
        )

    # If the function is a bound method (first param is 'self'), partially apply
    # it so inspect sees the real parameters.
    params = list(inspect.signature(fn).parameters.keys())
    actual_fn = fn
    if params and params[0] == "self":
        partial = functools.partial(fn, None)
        setattr(partial, "__name__", fn.__name__)
        partial.__annotations__ = getattr(fn, "__annotations__", {})
        setattr(
            partial,
            "__temporal_activity_definition",
            getattr(fn, "__temporal_activity_definition", None),
        )
        partial.__doc__ = fn.__doc__
        actual_fn = partial

    tool_name = ret.name
    tool_description = fn.__doc__ or ""

    sig = inspect.signature(actual_fn)
    hints: dict[str, Any] = dict(inspect.get_annotations(actual_fn))
    hints.pop("return", None)
    hints.pop("self", None)

    async def run_activity_tool(**kwargs: Any) -> str:
        """Execute the Temporal activity as a tool call."""
        args = []
        for param_name, param in sig.parameters.items():
            if param_name == "self":
                continue
            if param_name in kwargs:
                args.append(kwargs[param_name])
            elif param.default is inspect.Parameter.empty:
                raise ApplicationError(
                    f"Required argument '{param_name}' missing in tool call "
                    f"for '{tool_name}'",
                    non_retryable=True,
                )

        result = await temporal_workflow.execute_activity(
            ret.name,  # type: ignore
            args=args,
            task_queue=task_queue,
            schedule_to_close_timeout=schedule_to_close_timeout,
            schedule_to_start_timeout=schedule_to_start_timeout,
            start_to_close_timeout=start_to_close_timeout,
            heartbeat_timeout=heartbeat_timeout,
            retry_policy=retry_policy,
            cancellation_type=cancellation_type,
            activity_id=activity_id,
            versioning_intent=versioning_intent,
            summary=summary or tool_description,
            priority=priority,
        )
        try:
            return str(result)
        except Exception as e:
            raise ToolSerializationError(
                "You must return a string representation of the tool output, "
                "or something we can call str() on"
            ) from e

    # Inject the activity's typed parameter signature onto the tool function.
    # Agent Framework introspects __signature__ to build the Pydantic parameter
    # model that generates the tool's JSON schema sent to the LLM.  Without this
    # injection the schema would be derived from **kwargs: Any and be empty.
    typed_params = [
        inspect.Parameter(
            name,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            default=param.default,
            annotation=hints.get(name, inspect.Parameter.empty),
        )
        for name, param in sig.parameters.items()
        if name != "self"
    ]
    run_activity_tool.__signature__ = inspect.Signature(  # type: ignore[attr-defined]
        typed_params, return_annotation=str
    )
    run_activity_tool.__annotations__ = {**hints, "return": str}
    run_activity_tool.__name__ = tool_name

    return FunctionTool(
        name=tool_name,
        description=tool_description,
        func=run_activity_tool,
    )


def make_agent_durable(
    agent: Agent[Any],
    chat_client_params: ChatClientActivityParameters | None = None,
) -> Agent[Any]:
    """Make an existing agent durable by wrapping its chat client in TemporalAwareChatClient.

    .. warning::
        This API is experimental and may change in future versions.

    This is the escape hatch for agents that were created via the underlying chat
    client's ``as_agent()`` directly rather than through
    :class:`TemporalAwareChatClient`.  The preferred approach is to create all agents
    via :class:`TemporalAwareChatClient` so they are durable from the start::

        client = TemporalAwareChatClient(AzureOpenAIChatClient(...))
        agent = client.as_agent(name="MyAgent", instructions="...")
        # agent is already durable — no call to make_agent_durable() needed.

    When called this function wraps ``agent.client`` in a
    :class:`TemporalAwareChatClient` preserving the original client for non-workflow
    contexts.  Idempotent: if the client is already wrapped, it is a no-op.

    Args:
        agent: The agent to make durable.
        chat_client_params: Optional Temporal activity parameters.  When ``None``,
            the parameters set by ``AgentFrameworkPlugin`` via the contextvar are used.

    Returns:
        The same agent instance with its client wrapped.
    """
    return _convert_agent(chat_client_params, agent)


class ToolSerializationError(TemporalError):
    """Error that occurs when a tool output could not be serialized.

    .. warning::
        This exception is experimental and may change in future versions.

    This exception is raised when a tool (created from an activity)
    returns a value that cannot be properly serialized for use by the agent.
    All tool outputs must be convertible to strings for the agent to process them.
    """


class AgentFrameworkWorkflowError(TemporalError):
    """Error that occurs when the Agent Framework raises an error which should terminate the calling workflow.

    .. warning::
        This exception is experimental and may change in future versions.
    """
