"""Agent conversion utilities for making agents durable in Temporal workflows.

Provides the mechanism to convert Agent Framework agents so that their chat client
calls are routed through Temporal activities.
"""

from __future__ import annotations

from typing import Any

from agent_framework import Agent

from temporalio.contrib.agent_framework._chat_client_parameters import (
    ChatClientActivityParameters,
)
from temporalio.contrib.agent_framework._temporal_aware_chat_client import (
    TemporalAwareChatClient,
)


def _convert_agent(
    chat_client_params: ChatClientActivityParameters | None,
    agent: Agent[Any],
) -> Agent[Any]:
    """Convert an agent to use TemporalAwareChatClient if not already wrapped.

    This wraps the agent's existing chat client in a TemporalAwareChatClient so
    that get_response calls are routed through Temporal activities when running
    inside a workflow, and fall back to the real client outside of workflows.

    Unlike the previous design, the real client is preserved inside the wrapper,
    so the agent continues to work in tests and standalone scripts without any
    Temporal infrastructure.

    If the agent's client is already a TemporalAwareChatClient, this is a no-op.

    Args:
        chat_client_params: Parameters for the Temporal activity.  When None the
            parameters set by AgentFrameworkPlugin via the contextvar are used.
        agent: The agent to convert.

    Returns:
        The same agent instance with its client wrapped.
    """
    # Skip if already wrapped — idempotent.
    if getattr(agent.client, "_is_temporal_wrapper", False):
        return agent

    agent_name = getattr(agent, "name", None) or getattr(agent, "id", None)

    agent.client = TemporalAwareChatClient(  # type: ignore[assignment]
        agent.client,
        chat_client_params=chat_client_params,
        agent_name=agent_name,
    )

    return agent
