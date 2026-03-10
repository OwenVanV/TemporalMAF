"""Deep inspection of how Agent Framework handles tool calls."""
import inspect
import textwrap

# 1. Where does the tool loop live? In Agent.run or in get_response?
from agent_framework._agents import Agent

# Check Agent._run_non_streaming
print("=== Agent._run_non_streaming source ===")
try:
    src = inspect.getsource(Agent._run_non_streaming)
    # Print first 120 lines
    for i, line in enumerate(src.splitlines()[:120], 1):
        print(f"  {i:3d}: {line}")
except Exception as e:
    print(f"  Cannot get source: {e}")

print("\n" + "=" * 60)

# 2. Check if there's a FunctionInvocationLayer or middleware
print("\n=== FunctionInvocationLayer ===")
try:
    from agent_framework import FunctionInvocationLayer
    print(f"  exists: {FunctionInvocationLayer}")
    src = inspect.getsource(FunctionInvocationLayer)
    for i, line in enumerate(src.splitlines()[:40], 1):
        print(f"  {i:3d}: {line}")
except ImportError:
    print("  NOT FOUND")
except Exception as e:
    print(f"  Error: {e}")

print("\n" + "=" * 60)

# 3. Check _tools.py for tool handling
print("\n=== Tool handling in _tools.py ===")
try:
    import agent_framework._tools as tools_mod
    # Find functions related to tool invocation
    for name in dir(tools_mod):
        if 'invoc' in name.lower() or 'function' in name.lower() or 'tool' in name.lower():
            obj = getattr(tools_mod, name)
            if callable(obj) or isinstance(obj, type):
                print(f"  {name}: {type(obj).__name__}")
except Exception as e:
    print(f"  Error: {e}")

print("\n" + "=" * 60)

# 4. Check what happens when FunctionTool has no func
print("\n=== FunctionTool with no func ===")
from agent_framework import FunctionTool
ft = FunctionTool(name="test", description="test")
print(f"  func: {ft.func}")
print(f"  func is None: {ft.func is None}")

# Try to call it
try:
    import asyncio
    asyncio.run(ft.func("test"))
except Exception as e:
    print(f"  Calling func: {type(e).__name__}: {e}")

print("\n" + "=" * 60)

# 5. Check ChatOptions for tool_mode or auto_invoke settings
print("\n=== ChatOptions ===")
from agent_framework import ChatOptions
sig = inspect.signature(ChatOptions.__init__)
print(f"  Params: {list(sig.parameters.keys())}")
try:
    src = inspect.getsource(ChatOptions)
    for i, line in enumerate(src.splitlines()[:50], 1):
        print(f"  {i:3d}: {line}")
except Exception as e:
    print(f"  Error: {e}")
