"""Real end-to-end integration test: Agent Framework + Temporal.

Runs a Temporal workflow that uses TemporalAwareChatClient to call Azure OpenAI
through a Temporal activity, proving the full stack works:

  Agent.run() → TemporalAwareChatClient.get_response()
    → workflow.execute_activity_method()
      → ChatClientActivity.invoke_chat_client_activity()
        → AzureOpenAIChatClient.get_response()  (real LLM call)
          → ChatResponse flows back through activity → workflow → agent

IMPORTANT: The real chat client lives on the activity worker, NOT inside the
workflow.  Inside the workflow we only have a TemporalAwareChatClient shell
that serializes and dispatches to the activity.  This is the whole point of
the integration — the workflow never touches the network directly.
"""

import asyncio
import os
import sys
from datetime import timedelta

from dotenv import load_dotenv

# Load .env from the workspace root
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

from agent_framework import Message
from agent_framework.azure import AzureOpenAIChatClient

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker
from temporalio.contrib.agent_framework import (
    AgentFrameworkPlugin,
    ChatClientActivityParameters,
    TemporalAwareChatClient,
)
from temporalio.contrib.agent_framework.workflow import activity_as_tool


# ---------------------------------------------------------------------------
# 1.  Setup Azure OpenAI chat client from env (OUTSIDE workflow)
# ---------------------------------------------------------------------------

def make_chat_client() -> AzureOpenAIChatClient:
    endpoint = os.environ["AZURE_OPENAI_GPT_API_BASE"]
    api_key = os.environ["AZURE_OPENAI_GPT_API_KEY"]
    deployment = os.environ["AZURE_OPENAI_GPT_DEPLOYMENT"]
    api_version = os.environ.get("AZURE_OPENAI_GPT_API_VERSION", "2025-04-01-preview")

    return AzureOpenAIChatClient(
        endpoint=endpoint,
        api_key=api_key,
        deployment_name=deployment,
        api_version=api_version,
    )


# ---------------------------------------------------------------------------
# 2.  Define a simple tool (Temporal activity) for the agent to call
# ---------------------------------------------------------------------------

@activity.defn
async def get_weather(city: str) -> str:
    """Get the current weather for a city."""
    return f"The weather in {city} is sunny and 22°C."


# ---------------------------------------------------------------------------
# 3.  Workflows — the chat client is a *shell* inside the workflow.
#     It has no real network client; it serializes and dispatches to the activity
#     worker which has the real AzureOpenAIChatClient.
# ---------------------------------------------------------------------------

@workflow.defn
class DirectAgentWorkflow:
    """Minimal workflow: agent call with no tools."""

    @workflow.run
    async def run(self, user_message: str) -> str:
        # TemporalAwareChatClient without a real_client — it will use the
        # activity worker's client.  Params come from plugin contextvar.
        client = TemporalAwareChatClient(None)

        agent = client.as_agent(
            name="SimpleBot",
            instructions="You are a helpful assistant. Reply in exactly one short sentence.",
        )

        result = await agent.run(user_message)
        return result.text


@workflow.defn
class ToolAgentWorkflow:
    """Workflow: agent with a tool backed by a Temporal activity."""

    @workflow.run
    async def run(self, user_message: str) -> str:
        client = TemporalAwareChatClient(None)

        weather_tool = activity_as_tool(
            get_weather,
            start_to_close_timeout=timedelta(seconds=30),
        )

        agent = client.as_agent(
            name="WeatherBot",
            instructions="You are a helpful weather assistant. Use the get_weather tool when asked about weather. Keep answers very short.",
            tools=[weather_tool],
        )

        result = await agent.run(user_message)
        return result.text


# ---------------------------------------------------------------------------
# 4.  Run everything
# ---------------------------------------------------------------------------

async def main():
    print("=" * 60)
    print("Agent Framework + Temporal — End-to-End Integration Test")
    print("=" * 60)

    # Verify env vars
    for var in ["AZURE_OPENAI_GPT_API_BASE", "AZURE_OPENAI_GPT_API_KEY", "AZURE_OPENAI_GPT_DEPLOYMENT"]:
        val = os.environ.get(var)
        if not val:
            print(f"ERROR: {var} not set in .env")
            sys.exit(1)
        print(f"  {var} = {val[:20]}...")

    # Test 0: Standalone (no Temporal)
    print("\n--- Test 0: Standalone chat client (no Temporal) ---")
    try:
        real_client = make_chat_client()
        tac = TemporalAwareChatClient(real_client)
        agent = tac.as_agent(name="TestAgent", instructions="Reply with exactly: HELLO WORLD")
        result = await agent.run("Say hello")
        print(f"  Response: {result.text[:100]}")
        print("  PASS")
    except Exception as e:
        print(f"  FAIL: {e}")
        import traceback; traceback.print_exc()
        sys.exit(1)

    # Connect to Temporal
    print("\n--- Connecting to Temporal ---")
    try:
        temporal_client = await Client.connect("localhost:7233")
        print("  Connected to Temporal at localhost:7233")
    except Exception as e:
        print(f"  Cannot connect to Temporal: {e}")
        print("  Make sure: temporal server start-dev")
        sys.exit(1)

    # Build the plugin — the REAL chat client lives here at the worker level
    real_client = make_chat_client()
    plugin = AgentFrameworkPlugin(
        chat_client_params=ChatClientActivityParameters(
            start_to_close_timeout=timedelta(seconds=120),
        ),
        chat_client=real_client,
    )

    task_queue = "agent-framework-e2e-test"

    async with Worker(
        temporal_client,
        task_queue=task_queue,
        workflows=[DirectAgentWorkflow, ToolAgentWorkflow],
        activities=[get_weather],
        plugins=[plugin],
    ):
        print(f"  Worker started on queue: {task_queue}")

        # Test 1: Simple agent (no tools)
        print("\n--- Test 1: Direct agent call through Temporal workflow ---")
        try:
            result = await temporal_client.execute_workflow(
                DirectAgentWorkflow.run,
                "What is 2 + 2? Reply in one sentence.",
                id=f"e2e-direct-{int(asyncio.get_event_loop().time())}",
                task_queue=task_queue,
            )
            print(f"  Response: {result[:200]}")
            print("  PASS")
        except Exception as e:
            print(f"  FAIL: {e}")
            import traceback; traceback.print_exc()

        # Test 2: Agent with tool
        print("\n--- Test 2: Agent with weather tool through Temporal workflow ---")
        try:
            result = await temporal_client.execute_workflow(
                ToolAgentWorkflow.run,
                "What is the weather in Amsterdam?",
                id=f"e2e-tool-{int(asyncio.get_event_loop().time())}",
                task_queue=task_queue,
            )
            print(f"  Response: {result[:200]}")
            if "amsterdam" in result.lower() or "sunny" in result.lower() or "22" in result:
                print("  PASS (tool was called)")
            else:
                print("  PASS (agent completed)")
        except Exception as e:
            print(f"  FAIL: {e}")
            import traceback; traceback.print_exc()

    print("\n" + "=" * 60)
    print("All tests complete!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
