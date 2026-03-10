"""Check whether MAF-folder API names exist in the installed agent_framework."""
import agent_framework

# 1. ChatAgent vs Agent
print("=== ChatAgent vs Agent ===")
try:
    from agent_framework import ChatAgent
    print(f"ChatAgent: EXISTS -> {ChatAgent}")
except ImportError as e:
    print(f"ChatAgent: NOT FOUND ({e})")

from agent_framework import Agent
print(f"Agent: EXISTS -> {Agent}")
print(f"ChatAgent is Agent? {ChatAgent is Agent if 'ChatAgent' in dir() else 'N/A'}")

# 2. create_agent vs as_agent on AzureOpenAIChatClient
print("\n=== create_agent vs as_agent ===")
from agent_framework.azure import AzureOpenAIChatClient
print(f"AzureOpenAIChatClient has 'create_agent': {hasattr(AzureOpenAIChatClient, 'create_agent')}")
print(f"AzureOpenAIChatClient has 'as_agent': {hasattr(AzureOpenAIChatClient, 'as_agent')}")

# 3. ai_function
print("\n=== ai_function ===")
try:
    from agent_framework import ai_function
    print(f"ai_function: EXISTS -> {ai_function}")
except ImportError as e:
    print(f"ai_function: NOT FOUND ({e})")

# 4. AgentRunResponse vs AgentResponse
print("\n=== AgentRunResponse vs AgentResponse ===")
try:
    from agent_framework import AgentRunResponse
    print(f"AgentRunResponse: EXISTS -> {AgentRunResponse}")
except ImportError as e:
    print(f"AgentRunResponse: NOT FOUND ({e})")

try:
    from agent_framework import AgentResponse
    print(f"AgentResponse: EXISTS -> {AgentResponse}")
except ImportError as e:
    print(f"AgentResponse: NOT FOUND ({e})")

# 5. AgentRunResponseUpdate vs AgentResponseUpdate
print("\n=== AgentRunResponseUpdate vs AgentResponseUpdate ===")
try:
    from agent_framework import AgentRunResponseUpdate
    print(f"AgentRunResponseUpdate: EXISTS -> {AgentRunResponseUpdate}")
except ImportError as e:
    print(f"AgentRunResponseUpdate: NOT FOUND ({e})")

try:
    from agent_framework import AgentResponseUpdate
    print(f"AgentResponseUpdate: EXISTS -> {AgentResponseUpdate}")
except ImportError as e:
    print(f"AgentResponseUpdate: NOT FOUND ({e})")

# 6. Workflow class
print("\n=== Workflow ===")
try:
    from agent_framework import Workflow
    print(f"Workflow: EXISTS -> {Workflow}")
except ImportError as e:
    print(f"Workflow: NOT FOUND ({e})")

# 7. Check agent.run() return type - is there agent_run_response attr?
print("\n=== AgentExecutorResponse attributes ===")
try:
    from agent_framework import AgentExecutorResponse
    import inspect
    print(f"AgentExecutorResponse fields:")
    sig = inspect.signature(AgentExecutorResponse.__init__)
    print(f"  __init__ params: {list(sig.parameters.keys())}")
    for name in dir(AgentExecutorResponse):
        if not name.startswith('_') and not callable(getattr(AgentExecutorResponse, name, None)):
            print(f"  {name}")
except Exception as e:
    print(f"Error: {e}")

# 8. Check SupportsChatGetResponse protocol methods
print("\n=== SupportsChatGetResponse protocol ===")
from agent_framework import SupportsChatGetResponse
import inspect
for name, method in inspect.getmembers(SupportsChatGetResponse, predicate=inspect.isfunction):
    if not name.startswith('_'):
        print(f"  {name}: {inspect.signature(method)}")

# 9. Tool decorator
print("\n=== @tool decorator ===")
try:
    from agent_framework import tool
    print(f"tool: EXISTS -> {tool}")
    print(f"  type: {type(tool)}")
except ImportError as e:
    print(f"tool: NOT FOUND ({e})")

# 10. Check if ChatResponse constructor changed
print("\n=== ChatResponse constructor ===")
from agent_framework import ChatResponse
sig = inspect.signature(ChatResponse.__init__)
print(f"  params: {list(sig.parameters.keys())}")

# 11. Check Message constructor
print("\n=== Message constructor ===")
from agent_framework import Message
sig = inspect.signature(Message.__init__)
print(f"  params: {list(sig.parameters.keys())}")
