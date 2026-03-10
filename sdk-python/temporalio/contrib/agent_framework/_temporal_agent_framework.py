"""Initialize Temporal Microsoft Agent Framework overrides."""

import dataclasses
from collections.abc import AsyncIterator, Callable, Sequence
from contextlib import asynccontextmanager
from datetime import timedelta

from agent_framework import SupportsChatGetResponse

from temporalio.contrib.agent_framework._chat_client_parameters import (
    ChatClientActivityParameters,
)
from temporalio.contrib.agent_framework._invoke_chat_client_activity import (
    ChatClientActivity,
)
import temporalio.contrib.agent_framework._temporal_aware_chat_client as _tac_module
from temporalio.contrib.agent_framework.workflow import AgentFrameworkWorkflowError
from temporalio.contrib.pydantic import (
    PydanticPayloadConverter,
    ToJsonOptions,
)
from temporalio.converter import (
    DataConverter,
    DefaultPayloadConverter,
)
from temporalio.plugin import SimplePlugin
from temporalio.worker import WorkflowRunner
from temporalio.worker.workflow_sandbox import SandboxedWorkflowRunner


class AgentFrameworkPayloadConverter(PydanticPayloadConverter):
    """PayloadConverter for Microsoft Agent Framework types.

    Uses Pydantic-based serialization with exclude_unset to handle the
    Agent Framework's serialization model.
    """

    def __init__(self) -> None:
        """Initialize a payload converter."""
        super().__init__(ToJsonOptions(exclude_unset=True))


def _data_converter(converter: DataConverter | None) -> DataConverter:
    """Ensure we use the AgentFrameworkPayloadConverter."""
    if converter is None:
        return DataConverter(payload_converter_class=AgentFrameworkPayloadConverter)
    elif converter.payload_converter_class is DefaultPayloadConverter:
        return dataclasses.replace(
            converter, payload_converter_class=AgentFrameworkPayloadConverter
        )
    elif not isinstance(converter.payload_converter, AgentFrameworkPayloadConverter):
        raise ValueError(
            "The payload converter must be of type AgentFrameworkPayloadConverter."
        )
    return converter


class AgentFrameworkPlugin(SimplePlugin):
    """Temporal plugin for integrating Microsoft Agent Framework with Temporal workflows.

    .. warning::
        This class is experimental and may change in future versions.
        Use with caution in production environments.

    This plugin provides seamless integration between the Microsoft Agent Framework
    and Temporal workflows. It automatically configures the necessary activities
    and data converters to enable agents to run within Temporal workflows with
    proper model execution through activities.

    The plugin:
    1. Configures the Pydantic data converter for type-safe serialization
    2. Registers chat client invocation activities
    3. Configures the workflow sandbox to pass through agent_framework modules

    Args:
        chat_client_params: Configuration parameters for Temporal activity execution
            of chat client calls. If None, default parameters will be used.
        chat_client: The chat client to use for model invocations in activities.
            Required for workers that will run activities.

    Example:
        >>> from temporalio.client import Client
        >>> from temporalio.worker import Worker
        >>> from temporalio.contrib.agent_framework import AgentFrameworkPlugin, ChatClientActivityParameters
        >>> from agent_framework.openai import OpenAIChatClient
        >>> from datetime import timedelta
        >>>
        >>> # Configure parameters
        >>> params = ChatClientActivityParameters(
        ...     start_to_close_timeout=timedelta(seconds=30),
        ... )
        >>>
        >>> chat_client = OpenAIChatClient()
        >>>
        >>> # Create plugin
        >>> plugin = AgentFrameworkPlugin(
        ...     chat_client_params=params,
        ...     chat_client=chat_client,
        ... )
        >>>
        >>> # Use with client and worker
        >>> client = await Client.connect(
        ...     "localhost:7233",
        ...     plugins=[plugin],
        ... )
        >>> worker = Worker(
        ...     client,
        ...     task_queue="my-task-queue",
        ...     workflows=[MyWorkflow],
        ... )
    """

    def __init__(
        self,
        chat_client_params: ChatClientActivityParameters | None = None,
        chat_client: SupportsChatGetResponse | None = None,
        register_activities: bool = True,
    ) -> None:
        """Initialize the Agent Framework plugin.

        Args:
            chat_client_params: Configuration parameters for Temporal activity execution
                of chat client calls. If None, default parameters will be used.
            chat_client: The chat client to use for model invocations in activities.
                Required on workers that execute activities.
            register_activities: Whether to register activities during worker execution.
                Can be disabled to allow separation of workflows and activities.
        """
        if chat_client_params is None:
            chat_client_params = ChatClientActivityParameters()

        # Ensure we have a timeout
        if (
            chat_client_params.start_to_close_timeout is None
            and chat_client_params.schedule_to_close_timeout is None
        ):
            chat_client_params.start_to_close_timeout = timedelta(seconds=60)

        self._chat_client_params = chat_client_params

        def add_activities(
            activities: Sequence[Callable] | None,
        ) -> Sequence[Callable]:
            if not register_activities:
                return activities or []
            new_activities = [
                ChatClientActivity(chat_client).invoke_chat_client_activity
            ]
            return list(activities or []) + new_activities

        def workflow_runner(runner: WorkflowRunner | None) -> WorkflowRunner:
            if not runner:
                raise ValueError(
                    "No WorkflowRunner provided to the AgentFramework plugin."
                )
            if isinstance(runner, SandboxedWorkflowRunner):
                return dataclasses.replace(
                    runner,
                    restrictions=runner.restrictions.with_passthrough_modules(
                        "agent_framework",
                        "temporalio.contrib.agent_framework",
                    ),
                )
            return runner

        # Propagate chat_client_params into the contextvar read by
        # TemporalAwareChatClient.get_response() so that clients constructed
        # without explicit params automatically work inside this worker.
        # This mirrors how OpenAI Agents integration uses set_default_agent_runner.
        _params_for_context = chat_client_params

        @asynccontextmanager
        async def run_context() -> AsyncIterator[None]:
            previous = _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS
            _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS = _params_for_context
            try:
                yield
            finally:
                _tac_module._TEMPORAL_CHAT_CLIENT_PARAMS = previous

        super().__init__(
            name="AgentFrameworkPlugin",
            data_converter=_data_converter,
            activities=add_activities,
            workflow_runner=workflow_runner,
            workflow_failure_exception_types=[AgentFrameworkWorkflowError],
            run_context=lambda: run_context(),
        )

    @property
    def chat_client_params(self) -> ChatClientActivityParameters:
        """Get the chat client activity parameters."""
        return self._chat_client_params
