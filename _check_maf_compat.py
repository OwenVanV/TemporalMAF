"""Check specific MAF code patterns against installed agent_framework rc3."""
import inspect

# 1. ChatAgent - does it exist at all?
print("=== 1. ChatAgent ===")
try:
    from agent_framework import ChatAgent
    print(f"  ChatAgent found: {ChatAgent}")
except ImportError:
    print("  ChatAgent: NOT IN rc3")
    from agent_framework import Agent
    print(f"  Use Agent instead: {Agent}")

# 2. create_agent method on clients
print("\n=== 2. create_agent vs as_agent ===")
from agent_framework.azure import AzureOpenAIChatClient
for method in ['create_agent', 'as_agent']:
    print(f"  AzureOpenAIChatClient.{method}: {hasattr(AzureOpenAIChatClient, method)}")

# Also check BaseChatClient
try:
    from agent_framework import BaseChatClient
    for method in ['create_agent', 'as_agent']:
        print(f"  BaseChatClient.{method}: {hasattr(BaseChatClient, method)}")
except ImportError:
    print("  BaseChatClient: NOT FOUND")

# 3. ai_function
print("\n=== 3. ai_function ===")
try:
    from agent_framework import ai_function
    print(f"  ai_function: {ai_function}")
except ImportError:
    print("  ai_function: NOT IN rc3")
    from agent_framework import tool, FunctionTool
    print(f"  Use @tool decorator or FunctionTool instead")

# 4. AgentRunResponse vs AgentResponse
print("\n=== 4. AgentRunResponse vs AgentResponse ===")
for name in ['AgentRunResponse', 'AgentResponse']:
    try:
        cls = __import__('agent_framework', fromlist=[name])
        obj = getattr(cls, name)
        print(f"  {name}: {obj}")
    except (ImportError, AttributeError):
        print(f"  {name}: NOT IN rc3")

# 5. AgentRunResponseUpdate vs AgentResponseUpdate
print("\n=== 5. AgentRunResponseUpdate vs AgentResponseUpdate ===")
for name in ['AgentRunResponseUpdate', 'AgentResponseUpdate']:
    try:
        cls = __import__('agent_framework', fromlist=[name])
        obj = getattr(cls, name)
        print(f"  {name}: {obj}")
    except (ImportError, AttributeError):
        print(f"  {name}: NOT IN rc3")

# 6. AgentExecutorResponse - agent_run_response vs agent_response
print("\n=== 6. AgentExecutorResponse field names ===")
from agent_framework import AgentExecutorResponse
sig = inspect.signature(AgentExecutorResponse.__init__)
print(f"  __init__ params: {list(sig.parameters.keys())}")
# Check for property/attribute
for attr in ['agent_run_response', 'agent_response']:
    has_attr = hasattr(AgentExecutorResponse, attr) or attr in sig.parameters
    print(f"  has '{attr}': {has_attr}")

# 7. Message constructor - can we pass text as positional? 
print("\n=== 7. Message(role='user', contents=[text]) ===")
from agent_framework import Message, Content, Role
# MAF code uses: Message(role="user", contents=[text])
try:
    m = Message(role="user", contents=["hello"])
    print(f"  Message(role='user', contents=['hello']): OK -> text={m.text}")
except Exception as e:
    print(f"  Message(role='user', contents=['hello']): FAILS ({e})")

# Also the text= shortcut
try:
    m2 = Message(role="user", text="hello")
    print(f"  Message(role='user', text='hello'): OK -> text={m2.text}")
except Exception as e:
    print(f"  Message(role='user', text='hello'): FAILS ({e})")

# 8. agent.run() return type
print("\n=== 8. agent.run() ===")
from agent_framework import Agent
sig = inspect.signature(Agent.run)
print(f"  Agent.run signature: {sig}")
print(f"  Agent.run return: {sig.return_annotation}")

# 9. ChatResponse - does it have .value?
print("\n=== 9. ChatResponse ===")
from agent_framework import ChatResponse
for attr in ['text', 'value', 'messages', 'to_dict', 'from_dict']:
    print(f"  has '{attr}': {hasattr(ChatResponse, attr)}")

# 10. Check if agent.run returns AgentResponse, not ChatResponse
print("\n=== 10. AgentResponse vs ChatResponse ===")
from agent_framework import AgentResponse
for attr in ['text', 'value', 'user_input_requests', 'to_dict']:
    print(f"  AgentResponse.{attr}: {hasattr(AgentResponse, attr)}")
