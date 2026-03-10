"""Check MAF API surface for compatibility."""
from agent_framework import Agent
import inspect

# Check client vs chat_client attribute
print("=== Agent class attributes with 'client' ===")
for name in sorted(dir(Agent)):
    if "client" in name.lower():
        attr = getattr(Agent, name, None)
        print(f"  {name}: {type(attr).__name__}")

class DummyClient:
    _is_temporal_wrapper = False
    async def get_response(self, messages, **kw):
        pass
    def as_agent(self, **kw):
        return Agent(self, **kw)

dc = DummyClient()
agent = Agent(dc, name="test", instructions="test")

print()
print("agent.client exists:", hasattr(agent, "client"))
print("agent.client type:", type(getattr(agent, "client", None)).__name__)
print("agent.chat_client exists:", hasattr(agent, "chat_client"))

# Can we set agent.client?
class NewClient:
    _is_temporal_wrapper = True
agent.client = NewClient()
print("agent.client after set:", type(agent.client).__name__)

# Try Agent(chat_client=...) kwarg
try:
    agent2 = Agent(chat_client=dc, name="test2", instructions="test2")
    print("Agent(chat_client=...) works:", hasattr(agent2, "client"))
    print("  agent2.client type:", type(agent2.client).__name__)
except Exception as e:
    print(f"Agent(chat_client=...) FAILS: {e}")

# Check if there's a newer version available
print()
print("=== Installed version ===")
import agent_framework
print("version:", getattr(agent_framework, "__version__", "unknown"))

# Check the constructor param names
sig = inspect.signature(Agent.__init__)
print("Agent.__init__ params:", list(sig.parameters.keys()))

# Check get_response signature on SupportsChatGetResponse
from agent_framework import SupportsChatGetResponse
print()
print("=== SupportsChatGetResponse ===")
for name in dir(SupportsChatGetResponse):
    if not name.startswith("_"):
        print(f"  {name}")

# Check if ChatResponse has changed
from agent_framework import ChatResponse
print()
print("=== ChatResponse ===")
print("  has text:", hasattr(ChatResponse, "text"))
print("  has value:", hasattr(ChatResponse, "value"))
print("  has to_dict:", hasattr(ChatResponse, "to_dict"))
print("  has from_dict:", hasattr(ChatResponse, "from_dict"))

# Check AgentResponse
from agent_framework import AgentResponse
print()
print("=== AgentResponse ===")
for name in dir(AgentResponse):
    if not name.startswith("_"):
        print(f"  {name}")

# Check if agent.run() returns AgentResponse
print()
print("=== agent.run return type ===")
run_sig = inspect.signature(Agent.run)
print("  return annotation:", run_sig.return_annotation)
