# Microsoft Agent Framework Integration for Temporal

⚠️ **Experimental** - This module is experimental and may change in future versions.

## Introduction

This integration combines [Microsoft Agent Framework](https://pypi.org/project/agent-framework/) with [Temporal's durable execution](https://docs.temporal.io/evaluate/understanding-temporal#durable-execution).
It allows you to build durable agents that never lose their progress and handle long-running, asynchronous, and human-in-the-loop workflows with production-grade reliability.

Temporal provides a crash-proof system foundation, taking care of the distributed systems challenges inherent to production agentic systems.
Microsoft Agent Framework offers a flexible framework for building agents with chat clients, function tools, structured output, and more.

## Hello World Durable Agent

### File 1: Durable Agent (`hello_world.py`)

```python
from temporalio import workflow
from agent_framework.openai import OpenAIChatClient
from temporalio.contrib.agent_framework.workflow import make_agent_durable
from temporalio.contrib.agent_framework import ChatClientActivityParameters

@workflow.defn
class HelloWorldAgent:
    @workflow.run
    async def run(self, prompt: str) -> str:
        agent = OpenAIChatClient().as_agent(
            name="Assistant",
            instructions="You only respond in haikus.",
        )

        # Make the agent durable - routes chat client calls through activities
        make_agent_durable(agent, ChatClientActivityParameters())

        result = await agent.run(prompt)
        return result.text
```

### File 2: Launch Worker (`run_worker.py`)

```python
import asyncio
from datetime import timedelta

from agent_framework.openai import OpenAIChatClient
from temporalio.client import Client
from temporalio.contrib.agent_framework import AgentFrameworkPlugin, ChatClientActivityParameters
from temporalio.worker import Worker

from hello_world import HelloWorldAgent


async def worker_main():
    chat_client = OpenAIChatClient()

    client = await Client.connect(
        "localhost:7233",
        plugins=[
            AgentFrameworkPlugin(
                chat_client_params=ChatClientActivityParameters(
                    start_to_close_timeout=timedelta(seconds=30)
                ),
                chat_client=chat_client,
            ),
        ],
    )

    worker = Worker(
        client,
        task_queue="my-task-queue",
        workflows=[HelloWorldAgent],
    )
    await worker.run()


if __name__ == "__main__":
    asyncio.run(worker_main())
```

### File 3: Client Execution (`run_workflow.py`)

```python
import asyncio

from temporalio.client import Client
from temporalio.common import WorkflowIDReusePolicy
from temporalio.contrib.agent_framework import AgentFrameworkPlugin

async def main():
    client = await Client.connect(
        "localhost:7233",
        plugins=[AgentFrameworkPlugin()],
    )

    result = await client.execute_workflow(
        HelloWorldAgent.run,
        "Tell me about recursion in programming.",
        id="my-workflow-id",
        task_queue="my-task-queue",
    )
    print(f"Result: {result}")

if __name__ == "__main__":
    asyncio.run(main())
```

## Tool Calling

### Temporal Activities as Agent Tools

Convert Temporal activities into agent tools using `activity_as_tool`:

```python
from dataclasses import dataclass
from datetime import timedelta
from temporalio import activity, workflow
from temporalio.contrib.agent_framework import workflow as af_workflow
from temporalio.contrib.agent_framework import ChatClientActivityParameters
from temporalio.contrib.agent_framework.workflow import make_agent_durable
from agent_framework.openai import OpenAIChatClient

@dataclass
class Weather:
    city: str
    temperature_range: str
    conditions: str

@activity.defn
async def get_weather(city: str) -> Weather:
    """Get the weather for a given city."""
    return Weather(city=city, temperature_range="14-20C", conditions="Sunny with wind.")

@workflow.defn
class WeatherAgent:
    @workflow.run
    async def run(self, question: str) -> str:
        agent = OpenAIChatClient().as_agent(
            name="Weather Assistant",
            instructions="You are a helpful weather agent.",
            tools=[
                af_workflow.activity_as_tool(
                    get_weather,
                    start_to_close_timeout=timedelta(seconds=10),
                )
            ],
        )
        make_agent_durable(agent, ChatClientActivityParameters())
        result = await agent.run(question)
        return result.text
```

### Using @tool Decorator for Simple Functions

For simple computations that don't involve external calls, use the standard Agent Framework `@tool` decorator:

```python
from temporalio import workflow
from agent_framework import tool
from agent_framework.openai import OpenAIChatClient
from temporalio.contrib.agent_framework.workflow import make_agent_durable
from temporalio.contrib.agent_framework import ChatClientActivityParameters

@tool
def calculate_circle_area(radius: float) -> float:
    """Calculate the area of a circle given its radius."""
    import math
    return math.pi * radius ** 2

@workflow.defn
class MathAssistantAgent:
    @workflow.run
    async def run(self, message: str) -> str:
        agent = OpenAIChatClient().as_agent(
            name="Math Assistant",
            instructions="You are a helpful math assistant.",
            tools=[calculate_circle_area],
        )
        make_agent_durable(agent, ChatClientActivityParameters())
        result = await agent.run(message)
        return result.text
```

Note: Tools that run in the workflow must respect workflow execution restrictions (no I/O or non-determinism).

## Structured Output

The Agent Framework supports structured output via Pydantic models:

```python
from pydantic import BaseModel
from temporalio import workflow
from agent_framework.openai import OpenAIChatClient
from temporalio.contrib.agent_framework.workflow import make_agent_durable
from temporalio.contrib.agent_framework import ChatClientActivityParameters

class PersonInfo(BaseModel):
    name: str | None = None
    age: int | None = None
    occupation: str | None = None

@workflow.defn
class ExtractPersonInfo:
    @workflow.run
    async def run(self, text: str) -> str:
        agent = OpenAIChatClient().as_agent(
            name="Extractor",
            instructions="Extract person information from text.",
        )
        make_agent_durable(agent, ChatClientActivityParameters())
        response = await agent.run(text, response_format=PersonInfo)
        if response.value:
            return f"Name: {response.value.name}, Age: {response.value.age}"
        return response.text
```

## Testing

Use the testing utilities for mocking chat client responses:

```python
from temporalio.contrib.agent_framework.testing import AgentEnvironment, TestChatClient

mock_client = TestChatClient.returning_text([
    "Hello, world!",
    "How can I help you?",
])

async with AgentEnvironment(chat_client=mock_client) as env:
    client = env.applied_on_client(base_client)
    # Use client for testing workflows
```

## Feature Support

### Chat Client Providers

Any chat client that implements the `SupportsChatGetResponse` protocol is supported:

| Provider | Supported |
| :--- | :---: |
| OpenAIChatClient | Yes |
| OpenAIResponsesClient | Yes |
| AzureOpenAIChatClient | Yes |
| AzureAIAgentClient | Yes |

### Response Format

| Format | Supported |
| :--- | :---: |
| Non-streaming | Yes |
| Streaming | No |

### Tools

| Tool Type | Supported |
| :--- | :---: |
| @tool decorator (in workflow) | Yes |
| FunctionTool | Yes |
| activity_as_tool | Yes |
| MCP Tools (local) | Yes* |

*MCP tools running in-process work within workflow restrictions.

### Agent Features

| Feature | Supported |
| :--- | :---: |
| Function tools | Yes |
| Structured output | Yes |
| Multi-turn conversations | Yes |
| Agent as tool | Yes |
| Human-in-the-loop | Yes |
| Context providers | Yes |
| Streaming | No |
