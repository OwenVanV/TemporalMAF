"""Quick standalone test of agent with tool."""
import asyncio
import os
from dotenv import load_dotenv
load_dotenv(".env")

from agent_framework.azure import AzureOpenAIChatClient
from temporalio.contrib.agent_framework import TemporalAwareChatClient

real_client = AzureOpenAIChatClient(
    endpoint=os.environ["AZURE_OPENAI_GPT_API_BASE"],
    api_key=os.environ["AZURE_OPENAI_GPT_API_KEY"],
    deployment_name=os.environ["AZURE_OPENAI_GPT_DEPLOYMENT"],
    api_version=os.environ.get("AZURE_OPENAI_GPT_API_VERSION", "2025-04-01-preview"),
)

async def main():
    def get_weather(city: str) -> str:
        """Get the current weather for a city."""
        return f"The weather in {city} is sunny and 22C."

    tac = TemporalAwareChatClient(real_client)
    agent = tac.as_agent(
        name="WeatherBot",
        instructions="Use the get_weather tool when asked about weather. Keep answers short.",
        tools=[get_weather],
    )
    result = await agent.run("What is the weather in Amsterdam?")
    print(f"Text: [{result.text}]")

asyncio.run(main())
