"""Check MRO and FunctionInvocationLayer integration."""
from agent_framework._tools import FunctionInvocationLayer, normalize_function_invocation_configuration
from agent_framework.azure import AzureOpenAIChatClient
from agent_framework import BaseChatClient, FunctionInvocationConfiguration

print("AzureOpenAIChatClient MRO:")
for cls in AzureOpenAIChatClient.__mro__:
    print(f"  {cls.__name__}")

print("\nBaseChatClient MRO:")
for cls in BaseChatClient.__mro__:
    print(f"  {cls.__name__}")

print(f"\nIs BaseChatClient a FunctionInvocationLayer? {issubclass(BaseChatClient, FunctionInvocationLayer)}")

defaults = normalize_function_invocation_configuration(None)
print(f"\nDefault FunctionInvocationConfiguration: {dict(defaults)}")

# Check if we can disable function invocation
disabled = normalize_function_invocation_configuration({"enabled": False})
print(f"Disabled FunctionInvocationConfiguration: {dict(disabled)}")

# Check if Agent wraps the client with FunctionInvocationLayer
from agent_framework import Agent
print(f"\nAgent MRO:")
for cls in Agent.__mro__:
    print(f"  {cls.__name__}")

# Check what Agent does with tools during run
import inspect
# Find the base Agent.run (not the telemetry wrapper)
for cls in Agent.__mro__:
    if cls.__name__ == 'BaseAgent' and hasattr(cls, 'run'):
        src = inspect.getsource(cls.run)
        print(f"\nBaseAgent.run ({len(src.splitlines())} lines):")
        for i, line in enumerate(src.splitlines()[:60], 1):
            print(f"  {i:3d}: {line}")
        break

# Check what BaseChatClient does with function_invocation_configuration
print(f"\nBaseChatClient has function_invocation_configuration: {hasattr(BaseChatClient, 'function_invocation_configuration')}")
