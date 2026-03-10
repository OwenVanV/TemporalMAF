"""Testing utilities for Microsoft Agent Framework with Temporal."""

from collections.abc import Callable, Sequence
from typing import Any

from agent_framework import (
    Agent,
    ChatOptions,
    ChatResponse,
    FunctionTool,
    Message,
    SupportsChatGetResponse,
)

from temporalio.client import Client
from temporalio.contrib.agent_framework._chat_client_parameters import (
    ChatClientActivityParameters,
)
from temporalio.contrib.agent_framework._temporal_agent_framework import (
    AgentFrameworkPlugin,
)
from temporalio.contrib.agent_framework._temporal_aware_chat_client import (
    TemporalAwareChatClient,
)

__all__ = [
    "AgentEnvironment",
    "TestChatClient",
]


class TestChatClient:
    """Test chat client for mocking model responses.

    .. warning::
        This API is experimental and may change in the future.
    """

    __test__ = False

    def __init__(
        self, fn: Callable[[Sequence[Message], Any], ChatResponse]
    ) -> None:
        """Initialize a test chat client with a callable.

        Args:
            fn: A callable that takes (messages, options) and returns a ChatResponse.
        """
        self.fn = fn

    async def get_response(
        self,
        messages: Sequence[Message],
        *,
        stream: bool = False,
        options: Any | None = None,
        **kwargs: Any,
    ) -> ChatResponse:
        """Get a response from the mocked chat client."""
        return self.fn(messages, options)

    @staticmethod
    def returning_responses(responses: list[ChatResponse]) -> "TestChatClient":
        """Create a mock chat client that sequentially returns responses from a list.

        .. warning::
           This API is experimental and may change in the future.
        """
        i = iter(responses)
        return TestChatClient(lambda msgs, opts: next(i))

    @staticmethod
    def returning_text(texts: list[str]) -> "TestChatClient":
        """Create a mock chat client that returns simple text responses.

        .. warning::
           This API is experimental and may change in the future.
        """
        i = iter(texts)

        def make_response(msgs: Sequence[Message], opts: Any) -> ChatResponse:
            text = next(i)
            return ChatResponse(
                messages=[Message(role="assistant", text=text)],
            )

        return TestChatClient(make_response)


class AgentEnvironment:
    """Testing environment for Microsoft Agent Framework with Temporal integration.

    This async context manager provides a convenient way to set up testing environments
    for agents with mocked chat client calls and Temporal integration.

    .. warning::
        This API is experimental and may change in the future.

    Example::

        mock_client = TestChatClient.returning_text(["Hello!", "How can I help?"])

        async with AgentEnvironment(chat_client=mock_client) as env:
            # Apply the plugin to your Temporal client
            temporal_client = env.applied_on_client(temporal_client)

            # Create durable agents via the wrapped client — works in test workflows too
            agent = env.temporal_chat_client.as_agent(
                name="Assistant",
                instructions="You are a helpful assistant.",
            )
    """

    __test__ = False

    def __init__(
        self,
        chat_client_params: ChatClientActivityParameters | None = None,
        chat_client: SupportsChatGetResponse | None = None,
        register_activities: bool = True,
    ) -> None:
        """Initialize the AgentEnvironment.

        Args:
            chat_client_params: Configuration parameters for Temporal activity execution
                of chat client calls. If None, default parameters will be used.
            chat_client: The chat client to use for model invocations.
                Use TestChatClient for mocking.
            register_activities: Whether to register activities during worker execution.

        .. warning::
           This API is experimental and may change in the future.
        """
        self._chat_client_params = chat_client_params
        self._chat_client = chat_client
        self._register_activities = register_activities
        self._plugin: AgentFrameworkPlugin | None = None
        self._temporal_chat_client: TemporalAwareChatClient | None = None

    async def __aenter__(self) -> "AgentEnvironment":
        """Enter the async context manager."""
        self._plugin = AgentFrameworkPlugin(
            chat_client_params=self._chat_client_params,
            chat_client=self._chat_client,
            register_activities=self._register_activities,
        )
        # Build a TemporalAwareChatClient wrapping the test client so that
        # test workflows can create durable agents the same way production code does.
        if self._chat_client is not None:
            self._temporal_chat_client = TemporalAwareChatClient(
                self._chat_client,
                chat_client_params=self._plugin.chat_client_params,
            )
        return self

    async def __aexit__(self, *args: Any) -> None:
        """Exit the async context manager."""

    @property
    def temporal_chat_client(self) -> TemporalAwareChatClient:
        """A :class:`TemporalAwareChatClient` wrapping the test chat client.

        Use this to create agents inside test workflows exactly as production
        code does — ``env.temporal_chat_client.as_agent(...)`` — so the same
        workflow code works in both prod and test without branching.

        .. warning::
            This API is experimental and may change in the future.
        """
        if not hasattr(self, "_temporal_chat_client") or self._temporal_chat_client is None:
            raise RuntimeError(
                "AgentEnvironment must be entered and chat_client must be set "
                "before accessing temporal_chat_client"
            )
        return self._temporal_chat_client

    def applied_on_client(self, client: Client) -> Client:
        """Apply the agent environment's plugin to a client and return a new client instance.

        Args:
            client: The base Temporal client to apply the plugin to.

        Returns:
            A new Client instance with the Agent Framework plugin applied.

        .. warning::
           This API is experimental and may change in the future.
        """
        if self._plugin is None:
            raise RuntimeError(
                "AgentEnvironment must be entered before applying to client"
            )

        new_config = client.config()
        existing_plugins = new_config.get("plugins", [])
        new_config["plugins"] = list(existing_plugins) + [self._plugin]
        return Client(**new_config)

    @property
    def agent_framework_plugin(self) -> AgentFrameworkPlugin:
        """Get the underlying Agent Framework plugin.

        .. warning::
           This API is experimental and may change in the future.
        """
        if self._plugin is None:
            raise RuntimeError(
                "AgentEnvironment must be entered before accessing plugin"
            )
        return self._plugin
