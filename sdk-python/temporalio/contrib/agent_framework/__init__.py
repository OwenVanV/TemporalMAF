"""Support for using the Microsoft Agent Framework as part of Temporal workflows.

This module provides compatibility between the
`Microsoft Agent Framework <https://pypi.org/project/agent-framework/>`_ and Temporal workflows.

.. warning::
    This module is experimental and may change in future versions.
    Use with caution in production environments.
"""

from temporalio.contrib.agent_framework._chat_client_parameters import (
    ChatClientActivityParameters,
    ChatClientSummaryProvider,
)
from temporalio.contrib.agent_framework._temporal_agent_framework import (
    AgentFrameworkPayloadConverter,
    AgentFrameworkPlugin,
)
from temporalio.contrib.agent_framework._temporal_aware_chat_client import (
    TemporalAwareChatClient,
)
from temporalio.contrib.agent_framework.workflow import (
    AgentFrameworkWorkflowError,
    ToolSerializationError,
)

from . import testing, workflow

__all__ = [
    "AgentFrameworkPayloadConverter",
    "AgentFrameworkPlugin",
    "AgentFrameworkWorkflowError",
    "ChatClientActivityParameters",
    "ChatClientSummaryProvider",
    "TemporalAwareChatClient",
    "ToolSerializationError",
    "testing",
    "workflow",
]
