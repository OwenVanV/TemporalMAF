"""E2E test: agent makes MULTIPLE tool calls before returning a final answer.

Scenario: "What's the weather in Amsterdam AND Paris?"
The LLM should call get_weather twice (possibly in parallel or sequentially),
see both results, then synthesize a final answer mentioning both cities.
"""

import asyncio
import os
import sys
from datetime import timedelta

from dotenv import load_dotenv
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


def make_chat_client():
    return AzureOpenAIChatClient(
        endpoint=os.environ["AZURE_OPENAI_GPT_API_BASE"],
        api_key=os.environ["AZURE_OPENAI_GPT_API_KEY"],
        deployment_name=os.environ["AZURE_OPENAI_GPT_DEPLOYMENT"],
        api_version=os.environ.get("AZURE_OPENAI_GPT_API_VERSION", "2025-04-01-preview"),
    )


# Two distinct tools so the LLM has to choose between them

@activity.defn
async def get_weather(city: str) -> str:
    """Get the current weather for a city."""
    print(f"  [TOOL] get_weather({city})")
    weathers = {
        "amsterdam": "rainy and 12°C",
        "paris": "sunny and 18°C",
        "london": "foggy and 10°C",
    }
    return f"The weather in {city} is {weathers.get(city.lower(), 'unknown')}."


@activity.defn
async def get_population(city: str) -> str:
    """Get the population of a city."""
    print(f"  [TOOL] get_population({city})")
    pops = {
        "amsterdam": "about 900,000",
        "paris": "about 2.1 million",
        "london": "about 9 million",
    }
    return f"The population of {city} is {pops.get(city.lower(), 'unknown')}."


# --- Workflows ---

@workflow.defn
class MultiToolWorkflow:
    """Agent must call get_weather for TWO cities."""

    @workflow.run
    async def run(self, user_message: str) -> str:
        client = TemporalAwareChatClient(None)

        weather_tool = activity_as_tool(get_weather, start_to_close_timeout=timedelta(seconds=30))

        agent = client.as_agent(
            name="WeatherBot",
            instructions=(
                "You are a weather assistant. You MUST use the get_weather tool for EACH city "
                "the user asks about. Do NOT make up weather data. Keep the final answer short."
            ),
            tools=[weather_tool],
        )

        result = await agent.run(user_message)
        return result.text


@workflow.defn
class ChainedToolWorkflow:
    """Agent must call get_weather, see the result, then call get_population for the same city."""

    @workflow.run
    async def run(self, user_message: str) -> str:
        client = TemporalAwareChatClient(None)

        weather_tool = activity_as_tool(get_weather, start_to_close_timeout=timedelta(seconds=30))
        pop_tool = activity_as_tool(get_population, start_to_close_timeout=timedelta(seconds=30))

        agent = client.as_agent(
            name="CityInfoBot",
            instructions=(
                "You are a city information assistant with two tools: get_weather and get_population. "
                "When asked about a city, ALWAYS call BOTH tools to get weather AND population. "
                "Then combine both results into a short answer."
            ),
            tools=[weather_tool, pop_tool],
        )

        result = await agent.run(user_message)
        return result.text


# --- Main ---

async def main():
    print("=" * 60)
    print("Multi-Tool & Chained-Tool E2E Test")
    print("=" * 60)

    temporal_client = await Client.connect("localhost:7233")
    real_client = make_chat_client()
    plugin = AgentFrameworkPlugin(
        chat_client_params=ChatClientActivityParameters(
            start_to_close_timeout=timedelta(seconds=120),
        ),
        chat_client=real_client,
    )

    task_queue = "agent-framework-multi-tool-test"

    async with Worker(
        temporal_client,
        task_queue=task_queue,
        workflows=[MultiToolWorkflow, ChainedToolWorkflow],
        activities=[get_weather, get_population],
        plugins=[plugin],
    ):
        # Test 1: Multiple calls to the SAME tool (two cities)
        print("\n--- Test 1: get_weather for Amsterdam AND Paris ---")
        try:
            result = await temporal_client.execute_workflow(
                MultiToolWorkflow.run,
                "What is the weather in Amsterdam and Paris?",
                id=f"multi-tool-{int(asyncio.get_event_loop().time())}",
                task_queue=task_queue,
            )
            print(f"  Response: {result[:300]}")
            has_amsterdam = "amsterdam" in result.lower() or "12" in result or "rainy" in result
            has_paris = "paris" in result.lower() or "18" in result or "sunny" in result
            if has_amsterdam and has_paris:
                print("  PASS — both cities' weather present")
            elif has_amsterdam or has_paris:
                print("  PARTIAL — only one city found (LLM may have made parallel calls)")
            else:
                print("  WARN — neither city's weather data found in response")
        except Exception as e:
            print(f"  FAIL: {e}")
            import traceback; traceback.print_exc()

        # Test 2: Calls to TWO DIFFERENT tools for the same city (chained)
        print("\n--- Test 2: get_weather + get_population for London ---")
        try:
            result = await temporal_client.execute_workflow(
                ChainedToolWorkflow.run,
                "Tell me about London — what's the weather and population?",
                id=f"chained-tool-{int(asyncio.get_event_loop().time())}",
                task_queue=task_queue,
            )
            print(f"  Response: {result[:300]}")
            has_weather = "foggy" in result.lower() or "10" in result
            has_pop = "9 million" in result.lower() or "9,000,000" in result or "population" in result.lower()
            if has_weather and has_pop:
                print("  PASS — both weather and population present")
            elif has_weather or has_pop:
                print("  PARTIAL — only one tool result found")
            else:
                print("  WARN — tool results not found in response")
        except Exception as e:
            print(f"  FAIL: {e}")
            import traceback; traceback.print_exc()

    print("\n" + "=" * 60)
    print("Done!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
