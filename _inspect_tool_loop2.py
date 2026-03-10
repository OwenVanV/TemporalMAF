"""Inspect the FunctionInvocationLayer get_response to understand the tool loop."""
import inspect

from agent_framework._tools import FunctionInvocationLayer, _auto_invoke_function

# Get the actual get_response implementation
print("=== FunctionInvocationLayer._get_response ===")
try:
    src = inspect.getsource(FunctionInvocationLayer._get_response)
    for i, line in enumerate(src.splitlines()[:120], 1):
        print(f"  {i:3d}: {line}")
except Exception as e:
    print(f"  Error getting _get_response: {e}")
    # Try the non-underscore version
    try:
        src = inspect.getsource(FunctionInvocationLayer.get_response)
        for i, line in enumerate(src.splitlines()[:120], 1):
            print(f"  {i:3d}: {line}")
    except Exception as e2:
        print(f"  Error getting get_response: {e2}")

print("\n" + "=" * 60)

# Check _auto_invoke_function
print("\n=== _auto_invoke_function ===")
try:
    src = inspect.getsource(_auto_invoke_function)
    for i, line in enumerate(src.splitlines()[:40], 1):
        print(f"  {i:3d}: {line}")
except Exception as e:
    print(f"  Error: {e}")

print("\n" + "=" * 60)

# Check Agent.run method
print("\n=== Agent.run source ===")
from agent_framework import Agent
# Find run methods
for name in ['run', '_run', '_run_non_streaming', '_agent_run', '_invoke']:
    if hasattr(Agent, name):
        try:
            src = inspect.getsource(getattr(Agent, name))
            lines = src.splitlines()
            print(f"\n  --- Agent.{name} ({len(lines)} lines) ---")
            for i, line in enumerate(lines[:80], 1):
                print(f"  {i:3d}: {line}")
            if len(lines) > 80:
                print(f"  ... ({len(lines) - 80} more lines)")
        except Exception as e:
            print(f"  Agent.{name}: Error: {e}")

print("\n" + "=" * 60)

# Check FunctionInvocationConfiguration
print("\n=== FunctionInvocationConfiguration ===")
from agent_framework import FunctionInvocationConfiguration
print(f"  Keys: {FunctionInvocationConfiguration.__annotations__}")

# Check tool_mode
print("\n=== ToolMode ===")
try:
    from agent_framework import ToolMode
    print(f"  {ToolMode}")
    if hasattr(ToolMode, '__members__'):
        for k, v in ToolMode.__members__.items():
            print(f"    {k} = {v}")
except Exception as e:
    print(f"  Error: {e}")
