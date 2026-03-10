"""A Temporal activity that invokes a Microsoft Agent Framework chat client.

Implements the mapping of Agent Framework data structures to serialization-friendly types
for use in Temporal activities.
"""

import importlib
import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from agent_framework import (
    ChatResponse,
    FunctionTool,
    Message,
    SupportsChatGetResponse,
)

logger = logging.getLogger(__name__)

from temporalio import activity
from temporalio.contrib.agent_framework._heartbeat_decorator import _auto_heartbeater
from temporalio.exceptions import ApplicationError


@dataclass
class ActivityChatClientInput:
    """Input for the invoke_chat_client_activity activity."""

    messages: list[dict[str, Any]]
    """Serialized message dicts (via Message.to_dict())."""

    options: dict[str, Any] | None = None
    """Serialized ChatOptions dict. response_format and tools are handled separately."""

    tools: list[dict[str, Any]] | None = None
    """Serialized FunctionTool dicts (via FunctionTool.to_dict()). These are
    declaration-only representations used to inform the model about available tools."""


class ChatClientActivity:
    """Class wrapper for chat client invocation activities to allow client customization.

    By default, the chat client should be configured with retries disabled so that
    activity retries define the retry behavior.
    """

    def __init__(self, chat_client: SupportsChatGetResponse | None = None):
        """Initialize the activity with a chat client.

        Args:
            chat_client: The chat client to use for model invocations. If None,
                must be set before the activity is invoked.
        """
        self._chat_client = chat_client

    @activity.defn
    @_auto_heartbeater
    async def invoke_chat_client_activity(
        self, input: ActivityChatClientInput
    ) -> dict[str, Any]:
        """Activity that invokes a chat client with the given input.

        Returns the ChatResponse serialized as a dict.
        """
        if self._chat_client is None:
            raise ApplicationError(
                "Chat client not configured on ChatClientActivity",
                non_retryable=True,
            )

        # Deserialize messages
        messages = [Message.from_dict(m) for m in input.messages]

        # Rebuild tools as declaration-only FunctionTool instances
        tools: list[FunctionTool] = []
        if input.tools:
            for tool_dict in input.tools:
                ft = FunctionTool.from_dict(tool_dict)
                tools.append(ft)

        # Build options
        options: dict[str, Any] = dict(input.options) if input.options else {}
        if tools:
            options["tools"] = tools

        # When called from TemporalAwareChatClient inside a workflow, tool
        # execution is handled by the FunctionInvocationLayer in the workflow.
        # The activity must make exactly ONE LLM call and return the raw response
        # (including any tool_calls) WITHOUT executing tools or looping.
        # Setting max_iterations=1 ensures the FIL makes one LLM call and returns.
        disable_fi = options.pop("_disable_function_invocation", False)
        if disable_fi and hasattr(self._chat_client, "function_invocation_configuration"):
            # Temporarily limit to 1 iteration so tools are NOT auto-invoked
            original_config = self._chat_client.function_invocation_configuration
            self._chat_client.function_invocation_configuration = {
                **original_config,
                "max_iterations": 1,
            }

        # Reconstruct response_format: the workflow wrapper serialized it to a JSON-schema
        # dict (because live Python types can't cross the activity boundary).  We restore it
        # here by importing the original class so that the real chat client receives the
        # type it expects.  The model class must be importable on the activity worker — the
        # same requirement as any other type-annotated activity argument.
        response_format_info = options.pop("response_format", None)
        if isinstance(response_format_info, dict) and "_module" in response_format_info:
            type_name = response_format_info.get("_type_name", "")
            module_name = response_format_info.get("_module", "")
            try:
                mod = importlib.import_module(module_name)
                options["response_format"] = getattr(mod, type_name)
            except (ImportError, AttributeError) as exc:
                logger.warning(
                    "Could not reconstruct response_format type %s.%s — dropping it: %s",
                    module_name,
                    type_name,
                    exc,
                )
        elif response_format_info is not None:
            options["response_format"] = response_format_info

        # Invoke the chat client
        try:
            response: ChatResponse = await self._chat_client.get_response(  # type: ignore[assignment]
                messages=messages,
                stream=False,
                options=options,
            )
        except Exception as e:
            # Check for HTTP-like errors with status codes
            status_code = getattr(e, "status_code", None) or getattr(
                getattr(e, "response", None), "status_code", None
            )
            if status_code is not None:
                retry_after = None
                response_obj = getattr(e, "response", None)
                if response_obj is not None:
                    headers = getattr(response_obj, "headers", {})
                    retry_after_ms = headers.get("retry-after-ms")
                    if retry_after_ms is not None:
                        retry_after = timedelta(milliseconds=float(retry_after_ms))
                    elif headers.get("retry-after") is not None:
                        retry_after = timedelta(
                            seconds=float(headers.get("retry-after"))
                        )

                    should_retry = headers.get("x-should-retry")
                    if should_retry == "true":
                        raise e
                    if should_retry == "false":
                        raise ApplicationError(
                            "Non retryable chat client error",
                            non_retryable=True,
                            next_retry_delay=retry_after,
                        ) from e

                if status_code in [408, 409, 429] or status_code >= 500:
                    raise ApplicationError(
                        f"Retryable chat client status code: {status_code}",
                        non_retryable=False,
                        next_retry_delay=retry_after,
                    ) from e

                raise ApplicationError(
                    f"Non retryable chat client status code: {status_code}",
                    non_retryable=True,
                    next_retry_delay=retry_after,
                ) from e
            raise
        finally:
            # Restore original function invocation config if we disabled it
            if disable_fi and hasattr(self._chat_client, "function_invocation_configuration"):
                self._chat_client.function_invocation_configuration = original_config  # type: ignore[possibly-undefined]

        return response.to_dict()
