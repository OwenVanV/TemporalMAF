"""Verify MRO is correct."""
from temporalio.contrib.agent_framework._temporal_aware_chat_client import TemporalAwareChatClient
from agent_framework._tools import FunctionInvocationLayer

print("MRO:", [c.__name__ for c in TemporalAwareChatClient.__mro__])
print("Is FIL:", issubclass(TemporalAwareChatClient, FunctionInvocationLayer))

t = TemporalAwareChatClient()
print("Instance has config:", hasattr(t, "function_invocation_configuration"))
print("Instance config:", t.function_invocation_configuration)
