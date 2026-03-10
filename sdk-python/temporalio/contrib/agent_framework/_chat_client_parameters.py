"""Parameters for configuring Temporal activity execution for chat client calls."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from agent_framework import Agent, Message

from temporalio.common import Priority, RetryPolicy
from temporalio.workflow import ActivityCancellationType, VersioningIntent


class ChatClientSummaryProvider(ABC):
    """Abstract base class for providing chat client activity summaries.

    Implement this to produce custom summaries for model invocation activities
    based on the agent and input messages.
    """

    @abstractmethod
    def provide(
        self,
        agent: Agent[Any] | None,
        instructions: str | None,
        messages: list[dict[str, Any]],
    ) -> str:
        """Given the provided information, produce a summary for the chat client invocation activity."""
        pass


@dataclass
class ChatClientActivityParameters:
    """Parameters for configuring Temporal activity execution for chat client calls.

    This class encapsulates all the parameters that can be used to configure how Temporal
    activities are executed when making chat client calls through the Microsoft Agent Framework
    integration.
    """

    task_queue: str | None = None
    """Specific task queue to use for chat client activities."""

    schedule_to_close_timeout: timedelta | None = None
    """Maximum time from scheduling to completion."""

    schedule_to_start_timeout: timedelta | None = None
    """Maximum time from scheduling to starting."""

    start_to_close_timeout: timedelta | None = timedelta(seconds=60)
    """Maximum time for the activity to complete."""

    heartbeat_timeout: timedelta | None = None
    """Maximum time between heartbeats."""

    retry_policy: RetryPolicy | None = None
    """Policy for retrying failed activities."""

    cancellation_type: ActivityCancellationType = ActivityCancellationType.TRY_CANCEL
    """How the activity handles cancellation."""

    versioning_intent: VersioningIntent | None = None
    """Versioning intent for the activity."""

    summary_override: None | (str | ChatClientSummaryProvider) = None
    """Summary for the activity execution."""

    priority: Priority = Priority.default
    """Priority for the activity execution."""

    use_local_activity: bool = False
    """Whether to use a local activity. If changed during a workflow execution, that would break determinism."""
