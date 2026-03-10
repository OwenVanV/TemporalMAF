"""Debug e2e test with detailed logging."""
import asyncio
import logging
import os
import sys
from datetime import timedelta

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

# Enable debug logging for our integration
logging.basicConfig(level=logging.DEBUG, format='%(name)s: %(message)s')
for name in ['temporalio.contrib.agent_framework', 'agent_framework._tools']:
    logging.getLogger(name).setLevel(logging.DEBUG)

from agent_framework import Message
from agent_framework.azure import AzureOpenAIChatClient
from agent_framework._tools import FunctionInvocationLayer

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker
from temporalio.contrib.agent_framework import (
    AgentFrameworkPlugin,
    ChatClientActivityParameters,
    TemporalAwareChatClient,
)
from temporalio.contrib.agent_framework.workflow import activity_as_tool


def make_chat_client():
    return AzureOpenAIChatClient(
        endpoint=os.environ["AZURE_OPENAI_GPT_API_BASE"],
        api_key=os.environ["AZURE_OPENAI_GPT_API_KEY"],
        deployment_name=os.environ["AZURE_OPENAI_GPT_DEPLOYMENT"],
        api_version=os.environ.get("AZURE_OPENAI_GPT_API_VERSION", "2025-04-01-preview"),
    )


@activity.defn
async def get_weather(city: str) -> str:
    """Get the current weather for a city."""
    print(f"  [ACTIVITY] get_weather called with city={city}")
    return f"The weather in {city} is sunny and 22°C."


@workflow.defn
class ToolAgentWorkflow:
    @workflow.run
    async def run(self, user_message: str) -> str:
        client = TemporalAwareChatClient(None)

        # Debug: check MRO
        print(f"  [WF] client type: {type(client).__name__}")
        print(f"  [WF] client MRO: {[c.__name__ for c in type(client).__mro__]}")
        print(f"  [WF] is FunctionInvocationLayer: {isinstance(client, FunctionInvocationLayer)}")
        print(f"  [WF] has function_invocation_configuration: {hasattr(client, 'function_invocation_configuration')}")
        if hasattr(client, 'function_invocation_configuration'):
            print(f"  [WF] function_invocation_configuration: {client.function_invocation_configuration}")

        weather_tool = activity_as_tool(
            get_weather,
            start_to_close_timeout=timedelta(seconds=30),
        )

        agent = client.as_agent(
            name="WeatherBot",
            instructions="You are a helpful weather assistant. Use the get_weather tool when asked about weather. Keep answers very short.",
            tools=[weather_tool],
        )

        print(f"  [WF] agent.client type: {type(agent.client).__name__}")
        print(f"  [WF] agent.client is FIL: {isinstance(agent.client, FunctionInvocationLayer)}")

        result = await agent.run(user_message)
        print(f"  [WF] result.text: [{result.text}]")
        return result.text


async def main():
    print("=== Debug E2E Test ===")

    temporal_client = await Client.connect("localhost:7233")
    real_client = make_chat_client()
    plugin = AgentFrameworkPlugin(
        chat_client_params=ChatClientActivityParameters(
            start_to_close_timeout=timedelta(seconds=120),
        ),
        chat_client=real_client,
    )

    task_queue = "agent-framework-debug-test"

    async with Worker(
        temporal_client,
        task_queue=task_queue,
        workflows=[ToolAgentWorkflow],
        activities=[get_weather],
        plugins=[plugin],
    ):
        print("Worker started")

        try:
            result = await temporal_client.execute_workflow(
                ToolAgentWorkflow.run,
                "What is the weather in Amsterdam?",
                id=f"debug-tool-{int(asyncio.get_event_loop().time())}",
                task_queue=task_queue,
            )
            print(f"\nFinal result: [{result}]")
        except Exception as e:
            print(f"\nFAILED: {e}")
            import traceback; traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
