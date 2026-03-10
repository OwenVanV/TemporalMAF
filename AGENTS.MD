## Create and run an agent with Agent Framework
Choose a programming language
This tutorial shows you how to create and run an agent with Agent Framework, based on the Azure OpenAI Chat Completion service.

 Important

Agent Framework supports many different types of agents. This tutorial uses an agent based on a Chat Completion service, but all other agent types are run in the same way. For more information on other agent types and how to construct them, see the Agent Framework user guide.

Prerequisites
Before you begin, ensure you have the following prerequisites:

Python 3.10 or later
Azure OpenAI service endpoint and deployment configured
Azure CLI installed and authenticated (for Azure credential authentication)
User has the Cognitive Services OpenAI User or Cognitive Services OpenAI Contributor roles for the Azure OpenAI resource.
 Important

This tutorial uses Azure OpenAI for the Chat Completion service, but you can use any inference service that is compatible with Agent Framework's chat client protocol.

Install Python packages
To use Microsoft Agent Framework with Azure OpenAI, you need to install the following Python packages:

Bash
pip install agent-framework --pre
Create the agent
First, create a chat client for communicating with Azure OpenAI and use the same login as you used when authenticating with the Azure CLI in the Prerequisites step.
Then, create the agent, providing instructions and a name for the agent.
Python
import asyncio
from agent_framework.azure import AzureOpenAIChatClient
from azure.identity import AzureCliCredential

agent = AzureOpenAIChatClient(credential=AzureCliCredential()).as_agent(
    instructions="You are good at telling jokes.",
    name="Joker"
)
Running the agent
To run the agent, call the run method on the agent instance, providing the user input. The agent will return a response object, and accessing the .text property provides the text result from the agent.

Python
async def main():
    result = await agent.run("Tell me a joke about a pirate.")
    print(result.text)

asyncio.run(main())
Running the agent with streaming
To run the agent with streaming, call the run_stream method on the agent instance, providing the user input. The agent will stream a list of update objects, and accessing the .text property on each update object provides the part of the text result contained in that update.

Python
async def main():
    async for update in agent.run_stream("Tell me a joke about a pirate."):
        if update.text:
            print(update.text, end="", flush=True)
    print()  # New line after streaming is complete

asyncio.run(main())
Running the agent with a Message
Instead of a simple string, you can also provide one or more Message objects to the run and run_stream methods.

Python
from agent_framework import Message, Content, Role

message = Message(
    role=Role.USER,
    contents=[
        Content.from_text(text="Tell me a joke about this image?"),
        Content.from_uri(uri="https://samplesite.org/clown.jpg", media_type="image/jpeg")
    ]
)

async def main():
    result = await agent.run(message)
    print(result.text)

asyncio.run(main())


## Using images with an agent
Choose a programming language
This tutorial shows you how to use images with an agent, allowing the agent to analyze and respond to image content.

Prerequisites
For prerequisites and installing NuGet packages, see the Create and run a simple agent step in this tutorial.

Passing images to the agent
You can send images to an agent by creating a Message that includes both text and image content. The agent can then analyze the image and respond accordingly.

First, create an agent that is able to analyze images.

Python
import asyncio
from agent_framework.azure import AzureOpenAIChatClient
from azure.identity import AzureCliCredential

agent = AzureOpenAIChatClient(credential=AzureCliCredential()).as_agent(
    name="VisionAgent",
    instructions="You are a helpful agent that can analyze images"
)
Next, create a Message that contains both a text prompt and an image URL. Use Content.from_text() for the text and Content.from_uri() for the image.

Python
from agent_framework import Message, Content, Role

message = Message(
    role=Role.USER,
    contents=[
        Content.from_text(text="What do you see in this image?"),
        Content.from_uri(
            uri="https://upload.wikimedia.org/wikipedia/commons/thumb/d/dd/Gfp-wisconsin-madison-the-nature-boardwalk.jpg/2560px-Gfp-wisconsin-madison-the-nature-boardwalk.jpg",
            media_type="image/jpeg"
        )
    ]
)
You can also load an image from your local file system using Content.from_data():

Python
from agent_framework import Message, Content, Role

# Load image from local file
with open("path/to/your/image.jpg", "rb") as f:
    image_bytes = f.read()

message = Message(
    role=Role.USER,
    contents=[
        Content.from_text(text="What do you see in this image?"),
        Content.from_data(
            data=image_bytes,
            media_type="image/jpeg"
        )
    ]
)
Run the agent with the message. You can use streaming to receive the response as it is generated.

Python
async def main():
    result = await agent.run(message)
    print(result.text)

asyncio.run(main())
This will print the agent's analysis of the image to the console.


## Multi-turn conversations with an agent
Choose a programming language
This tutorial step shows you how to have a multi-turn conversation with an agent, where the agent is built on the Azure OpenAI Chat Completion service.

 Important

Agent Framework supports many different types of agents. This tutorial uses an agent based on a Chat Completion service, but all other agent types are run in the same way. For more information on other agent types and how to construct them, see the Agent Framework user guide.

Prerequisites
For prerequisites and creating the agent, see the Create and run a simple agent step in this tutorial.

Running the agent with a multi-turn conversation
Agents are stateless and do not maintain any state internally between calls. To have a multi-turn conversation with an agent, you need to create an object to hold the conversation state and pass this object to the agent when running it.

To create the conversation state object, call the get_new_thread() method on the agent instance.

Python
thread = agent.get_new_thread()
You can then pass this thread object to the run and run_stream methods on the agent instance, along with the user input.

Python
async def main():
    result1 = await agent.run("Tell me a joke about a pirate.", thread=thread)
    print(result1.text)

    result2 = await agent.run("Now add some emojis to the joke and tell it in the voice of a pirate's parrot.", thread=thread)
    print(result2.text)

asyncio.run(main())
This will maintain the conversation state between the calls, and the agent will be able to refer to previous input and response messages in the conversation when responding to new input.

 Important

The type of service that is used by the agent will determine how conversation history is stored. For example, when using a Chat Completion service, like in this example, the conversation history is stored in the AgentThread object and sent to the service on each call. When using the Azure AI Agent service on the other hand, the conversation history is stored in the Azure AI Agent service and only a reference to the conversation is sent to the service on each call.

Single agent with multiple conversations
It is possible to have multiple, independent conversations with the same agent instance, by creating multiple AgentThread objects. These threads can then be used to maintain separate conversation states for each conversation. The conversations will be fully independent of each other, since the agent does not maintain any state internally.

Python
async def main():
    thread1 = agent.get_new_thread()
    thread2 = agent.get_new_thread()

    result1 = await agent.run("Tell me a joke about a pirate.", thread=thread1)
    print(result1.text)

    result2 = await agent.run("Tell me a joke about a robot.", thread=thread2)
    print(result2.text)

    result3 = await agent.run("Now add some emojis to the joke and tell it in the voice of a pirate's parrot.", thread=thread1)
    print(result3.text)

    result4 = await agent.run("Now add some emojis to the joke and tell it in the voice of a robot.", thread=thread2)
    print(result4.text)

asyncio.run(main())


## Using function tools with an agent
Choose a programming language
This tutorial step shows you how to use function tools with an agent, where the agent is built on the Azure OpenAI Chat Completion service.

 Important

Not all agent types support function tools. Some might only support custom built-in tools, without allowing the caller to provide their own functions. This step uses agents created via chat clients, which do support function tools.

Prerequisites
For prerequisites and installing Python packages, see the Create and run a simple agent step in this tutorial.

Create the agent with function tools
Function tools are just custom code that you want the agent to be able to call when needed. You can turn any Python function into a function tool by passing it to the agent's tools parameter when creating the agent.

If you need to provide additional descriptions about the function or its parameters to the agent, so that it can more accurately choose between different functions, you can use Python's type annotations with Annotated and Pydantic's Field to provide descriptions.

Here is an example of a simple function tool that fakes getting the weather for a given location. It uses type annotations to provide additional descriptions about the function and its location parameter to the agent.

Python
from typing import Annotated
from pydantic import Field

def get_weather(
    location: Annotated[str, Field(description="The location to get the weather for.")],
) -> str:
    """Get the weather for a given location."""
    return f"The weather in {location} is cloudy with a high of 15°C."
You can also use the @tool decorator to explicitly specify the function's name and description:

Python
from typing import Annotated
from pydantic import Field
from agent_framework import tool

@tool(name="weather_tool", description="Retrieves weather information for any location")
def get_weather(
    location: Annotated[str, Field(description="The location to get the weather for.")],
) -> str:
    return f"The weather in {location} is cloudy with a high of 15°C."
If you don't specify the name and description parameters in the @tool decorator, the framework will automatically use the function's name and docstring as fallbacks.

When creating the agent, you can now provide the function tool to the agent, by passing it to the tools parameter.

Python
import asyncio
from agent_framework.azure import AzureOpenAIChatClient
from azure.identity import AzureCliCredential

agent = AzureOpenAIChatClient(credential=AzureCliCredential()).as_agent(
    instructions="You are a helpful assistant",
    tools=get_weather
)
Now you can just run the agent as normal, and the agent will be able to call the get_weather function tool when needed.

Python
async def main():
    result = await agent.run("What is the weather like in Amsterdam?")
    print(result.text)

asyncio.run(main())
Create a class with multiple function tools
You can also create a class that contains multiple function tools as methods. This can be useful for organizing related functions together or when you want to pass state between them.

Python

class WeatherTools:
    def __init__(self):
        self.last_location = None

    def get_weather(
        self,
        location: Annotated[str, Field(description="The location to get the weather for.")],
    ) -> str:
        """Get the weather for a given location."""
        return f"The weather in {location} is cloudy with a high of 15°C."

    def get_weather_details(self) -> int:
        """Get the detailed weather for the last requested location."""
        if self.last_location is None:
            return "No location specified yet."
        return f"The detailed weather in {self.last_location} is cloudy with a high of 15°C, low of 7°C, and 60% humidity."

When creating the agent, you can now provide all the methods of the class as functions:

Python
tools = WeatherTools()
agent = AzureOpenAIChatClient(credential=AzureCliCredential()).as_agent(
    instructions="You are a helpful assistant",
    tools=[tools.get_weather, tools.get_weather_details]
)
You can also decorate the functions with the same @tool decorator as before.


## Using function tools with human in the loop approvals
Choose a programming language
This tutorial step shows you how to use function tools that require human approval with an agent.

When agents require any user input, for example to approve a function call, this is referred to as a human-in-the-loop pattern. An agent run that requires user input, will complete with a response that indicates what input is required from the user, instead of completing with a final answer. The caller of the agent is then responsible for getting the required input from the user, and passing it back to the agent as part of a new agent run.

Prerequisites
For prerequisites and installing Python packages, see the Create and run a simple agent step in this tutorial.

Create the agent with function tools requiring approval
When using functions, it's possible to indicate for each function, whether it requires human approval before being executed. This is done by setting the approval_mode parameter to "always_require" when using the @tool decorator.

Here is an example of a simple function tool that fakes getting the weather for a given location.

Python
from typing import Annotated
from agent_framework import tool

@tool
def get_weather(location: Annotated[str, "The city and state, e.g. San Francisco, CA"]) -> str:
    """Get the current weather for a given location."""
    return f"The weather in {location} is cloudy with a high of 15°C."
To create a function that requires approval, you can use the approval_mode parameter:

Python
@tool(approval_mode="always_require")
def get_weather_detail(location: Annotated[str, "The city and state, e.g. San Francisco, CA"]) -> str:
    """Get detailed weather information for a given location."""
    return f"The weather in {location} is cloudy with a high of 15°C, humidity 88%."
When creating the agent, you can now provide the approval requiring function tool to the agent, by passing a list of tools to the Agent constructor.

Python
from agent_framework import Agent
from agent_framework.openai import OpenAIResponsesClient

async with Agent(
    chat_client=OpenAIResponsesClient(),
    name="WeatherAgent",
    instructions="You are a helpful weather assistant.",
    tools=[get_weather, get_weather_detail],
) as agent:
    # Agent is ready to use
Since you now have a function that requires approval, the agent might respond with a request for approval, instead of executing the function directly and returning the result. You can check the response for any user input requests, which indicates that the agent requires user approval for a function.

Python
result = await agent.run("What is the detailed weather like in Amsterdam?")

if result.user_input_requests:
    for user_input_needed in result.user_input_requests:
        print(f"Function: {user_input_needed.function_call.name}")
        print(f"Arguments: {user_input_needed.function_call.arguments}")
If there are any function approval requests, the detail of the function call including name and arguments can be found in the function_call property on the user input request. This can be shown to the user, so that they can decide whether to approve or reject the function call.

Once the user has provided their input, you can create a response using the create_response method on the user input request. Pass True to approve the function call, or False to reject it.

The response can then be passed to the agent in a new Message, to get the result back from the agent.

Python
from agent_framework import Message, Role

# Get user approval (in a real application, this would be interactive)
user_approval = True  # or False to reject

# Create the approval response
approval_message = Message(
    role=Role.USER, 
    contents=[user_input_needed.create_response(user_approval)]
)

# Continue the conversation with the approval
final_result = await agent.run([
    "What is the detailed weather like in Amsterdam?",
    Message(role=Role.ASSISTANT, contents=[user_input_needed]),
    approval_message
])
print(final_result.text)
Handling approvals in a loop
When working with multiple function calls that require approval, you may need to handle approvals in a loop until all functions are approved or rejected:

Python
async def handle_approvals(query: str, agent) -> str:
    """Handle function call approvals in a loop."""
    current_input = query

    while True:
        result = await agent.run(current_input)

        if not result.user_input_requests:
            # No more approvals needed, return the final result
            return result.text

        # Build new input with all context
        new_inputs = [query]

        for user_input_needed in result.user_input_requests:
            print(f"Approval needed for: {user_input_needed.function_call.name}")
            print(f"Arguments: {user_input_needed.function_call.arguments}")

            # Add the assistant message with the approval request
            new_inputs.append(Message(role=Role.ASSISTANT, contents=[user_input_needed]))

            # Get user approval (in practice, this would be interactive)
            user_approval = True  # Replace with actual user input

            # Add the user's approval response
            new_inputs.append(
                Message(role=Role.USER, contents=[user_input_needed.create_response(user_approval)])
            )

        # Continue with all the context
        current_input = new_inputs

# Usage
result_text = await handle_approvals("Get detailed weather for Seattle and Portland", agent)
print(result_text)
Whenever you are using function tools with human in the loop approvals, remember to check for user input requests in the response, after each agent run, until all function calls have been approved or rejected.


## Producing Structured Output with Agents
Choose a programming language
This tutorial step shows you how to produce structured output with an agent, where the agent is built on the Azure OpenAI Chat Completion service.

 Important

Not all agent types support structured output. The Agent supports structured output when used with compatible chat clients.

Prerequisites
For prerequisites and installing packages, see the Create and run a simple agent step in this tutorial.

Create the agent with structured output
The Agent is built on top of any chat client implementation that supports structured output. The Agent uses the response_format parameter to specify the desired output schema.

When creating or running the agent, you can provide a Pydantic model that defines the structure of the expected output.

Various response formats are supported based on the underlying chat client capabilities.

This example creates an agent that produces structured output in the form of a JSON object that conforms to a Pydantic model schema.

First, define a Pydantic model that represents the structure of the output you want from the agent:

Python
from pydantic import BaseModel

class PersonInfo(BaseModel):
    """Information about a person."""
    name: str | None = None
    age: int | None = None
    occupation: str | None = None
Now you can create an agent using the Azure OpenAI Chat Client:

Python
from agent_framework.azure import AzureOpenAIChatClient
from azure.identity import AzureCliCredential

# Create the agent using Azure OpenAI Chat Client
agent = AzureOpenAIChatClient(credential=AzureCliCredential()).as_agent(
    name="HelpfulAssistant",
    instructions="You are a helpful assistant that extracts person information from text."
)
Now you can run the agent with some textual information and specify the structured output format using the response_format parameter:

Python
response = await agent.run(
    "Please provide information about John Smith, who is a 35-year-old software engineer.",
    response_format=PersonInfo
)
The agent response will contain the structured output in the value property, which can be accessed directly as a Pydantic model instance:

Python
if response.value:
    person_info = response.value
    print(f"Name: {person_info.name}, Age: {person_info.age}, Occupation: {person_info.occupation}")
else:
    print("No structured data found in response")
When streaming, the agent response is streamed as a series of updates. To get the structured output, you must collect all the updates and then access the final response value:

Python
from agent_framework import AgentResponse

# Get structured response from streaming agent using AgentResponse.from_agent_response_generator
# This method collects all streaming updates and combines them into a single AgentResponse
final_response = await AgentResponse.from_agent_response_generator(
    agent.run_stream(query, response_format=PersonInfo),
    output_format_type=PersonInfo,
)

if final_response.value:
    person_info = final_response.value
    print(f"Name: {person_info.name}, Age: {person_info.age}, Occupation: {person_info.occupation}")



## Using an agent as a function tool
Choose a programming language
This tutorial shows you how to use an agent as a function tool, so that one agent can call another agent as a tool.

Prerequisites
For prerequisites and installing packages, see the Create and run a simple agent step in this tutorial.

Create and use an agent as a function tool
You can use a Agent as a function tool by calling .as_tool() on the agent and providing it as a tool to another agent. This allows you to compose agents and build more advanced workflows.

First, create a function tool that will be used by your agent that's exposed as a function.

Python
from typing import Annotated
from pydantic import Field

def get_weather(
    location: Annotated[str, Field(description="The location to get the weather for.")],
) -> str:
    """Get the weather for a given location."""
    return f"The weather in {location} is cloudy with a high of 15°C."
Create a Agent that uses the function tool.

Python
from agent_framework.azure import AzureOpenAIChatClient
from azure.identity import AzureCliCredential

weather_agent = AzureOpenAIChatClient(credential=AzureCliCredential()).as_agent(
    name="WeatherAgent",
    description="An agent that answers questions about the weather.",
    instructions="You answer questions about the weather.",
    tools=get_weather
)
Now, create a main agent and provide the weather_agent as a function tool by calling .as_tool() to convert weather_agent to a function tool.

Python
main_agent = AzureOpenAIChatClient(credential=AzureCliCredential()).as_agent(
    instructions="You are a helpful assistant who responds in French.",
    tools=weather_agent.as_tool()
)
Invoke the main agent as normal. It can now call the weather agent as a tool, and should respond in French.

Python
result = await main_agent.run("What is the weather like in Amsterdam?")
print(result.text)
You can also customize the tool name, description, and argument name when converting an agent to a tool:

Python
# Convert agent to tool with custom parameters
weather_tool = weather_agent.as_tool(
    name="WeatherLookup",
    description="Look up weather information for any location",
    arg_name="query",
    arg_description="The weather query or location"
)

main_agent = AzureOpenAIChatClient(credential=AzureCliCredential()).as_agent(
    instructions="You are a helpful assistant who responds in French.",
    tools=weather_tool
)


## Expose an agent as an MCP tool
Choose a programming language
This tutorial shows you how to expose an agent as a tool over the Model Context Protocol (MCP), so it can be used by other systems that support MCP tools.

Prerequisites
For prerequisites and installing Python packages, see the Create and run a simple agent step in this tutorial.

Expose an agent as an MCP server
You can expose an agent as an MCP server by using the as_mcp_server() method. This allows the agent to be invoked as a tool by any MCP-compatible client.

First, create an agent that you'll expose as an MCP server. You can also add tools to the agent:

Python
from typing import Annotated
from agent_framework.openai import OpenAIResponsesClient

def get_specials() -> Annotated[str, "Returns the specials from the menu."]:
    return """
        Special Soup: Clam Chowder
        Special Salad: Cobb Salad
        Special Drink: Chai Tea
        """

def get_item_price(
    menu_item: Annotated[str, "The name of the menu item."],
) -> Annotated[str, "Returns the price of the menu item."]:
    return "$9.99"

# Create an agent with tools
agent = OpenAIResponsesClient().as_agent(
    name="RestaurantAgent",
    description="Answer questions about the menu.",
    tools=[get_specials, get_item_price],
)
Turn the agent into an MCP server. The agent name and description will be used as the MCP server metadata:

Python
# Expose the agent as an MCP server
server = agent.as_mcp_server()
Setup the MCP server to listen for incoming requests over standard input/output:

Python
import anyio
from mcp.server.stdio import stdio_server

async def run():
    async def handle_stdin():
        async with stdio_server() as (read_stream, write_stream):
            await server.run(read_stream, write_stream, server.create_initialization_options())

    await handle_stdin()

if __name__ == "__main__":
    anyio.run(run)
This will start an MCP server that exposes the agent over the MCP protocol, allowing it to be used by MCP-compatible clients like VS Code GitHub Copilot Agents.


## Enabling observability for Agents
Choose a programming language
This tutorial shows how to quickly enable OpenTelemetry on an agent so that interactions with the agent are automatically logged and exported.

For comprehensive documentation on observability including all configuration options, environment variables, and advanced scenarios, see the Observability user guide.

Prerequisites
For prerequisites, see the Create and run a simple agent step in this tutorial.

Install packages
To use Agent Framework with OpenTelemetry, install the framework:

Bash
pip install agent-framework --pre
For console output during development, no additional packages are needed. For other exporters, see the Dependencies section in the user guide.

Enable OpenTelemetry in your app
The simplest way to enable observability is using configure_otel_providers():

Python
from agent_framework.observability import configure_otel_providers

# Enable console output for local development
configure_otel_providers(enable_console_exporters=True)
Or use environment variables for more flexibility:

Bash
export ENABLE_INSTRUMENTATION=true
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
Python
from agent_framework.observability import configure_otel_providers

# Reads OTEL_EXPORTER_OTLP_* environment variables automatically
configure_otel_providers()
Create and run the agent
Create an agent using Agent Framework. Observability is automatically enabled once configure_otel_providers() has been called.

Python
from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient

# Create the agent - telemetry is automatically enabled
agent = Agent(
    chat_client=OpenAIChatClient(),
    name="Joker",
    instructions="You are good at telling jokes."
)

# Run the agent
result = await agent.run("Tell me a joke about a pirate.")
print(result.text)
The console exporter will show trace data similar to:

text
{
    "name": "invoke_agent Joker",
    "context": {
        "trace_id": "0xf2258b51421fe9cf4c0bd428c87b1ae4",
        "span_id": "0x2cad6fc139dcf01d"
    },
    "attributes": {
        "gen_ai.operation.name": "invoke_agent",
        "gen_ai.agent.name": "Joker",
        "gen_ai.usage.input_tokens": 26,
        "gen_ai.usage.output_tokens": 29
    }
}
Microsoft Foundry integration
If you're using Microsoft Foundry, there's a convenient method that automatically configures Azure Monitor with Application Insights. First ensure your Foundry project has Azure Monitor configured (see Monitor applications).

Bash
pip install azure-monitor-opentelemetry
Python
from agent_framework.azure import AzureAIClient
from azure.ai.projects.aio import AIProjectClient
from azure.identity.aio import AzureCliCredential

async with (
    AzureCliCredential() as credential,
    AIProjectClient(endpoint="https://<your-project>.foundry.azure.com", credential=credential) as project_client,
    AzureAIClient(project_client=project_client) as client,
):
    # Automatically configures Azure Monitor with connection string from project
    await client.configure_azure_monitor(enable_live_metrics=True)
Custom agents with Foundry observability
For custom agents not created through Foundry, you can register them in the Foundry portal and use the same OpenTelemetry agent ID. See Register custom agent for setup instructions.

Python
from azure.monitor.opentelemetry import configure_azure_monitor
from agent_framework import Agent
from agent_framework.observability import create_resource, enable_instrumentation
from agent_framework.openai import OpenAIChatClient

# Configure Azure Monitor
configure_azure_monitor(
    connection_string="InstrumentationKey=...",
    resource=create_resource(),
    enable_live_metrics=True,
)
# Optional if ENABLE_INSTRUMENTATION is already set in env vars
enable_instrumentation()

# Create your agent with the same OpenTelemetry agent ID as registered in Foundry
agent = Agent(
    chat_client=OpenAIChatClient(),
    name="My Agent",
    instructions="You are a helpful assistant.",
    id="<OpenTelemetry agent ID>"  # Must match the ID registered in Foundry
)
Use the agent as normal


## Persisting and Resuming Agent Conversations
Choose a programming language
This tutorial shows how to persist an agent conversation (AgentThread) to storage and reload it later.

When hosting an agent in a service or even in a client application, you often want to maintain conversation state across multiple requests or sessions. By persisting the AgentThread, you can save the conversation context and reload it later.

Prerequisites
For prerequisites and installing Python packages, see the Create and run a simple agent step in this tutorial.

Persisting and resuming the conversation
Create an agent and obtain a new thread that will hold the conversation state.

Python
from azure.identity import AzureCliCredential
from agent_framework import Agent
from agent_framework.azure import AzureOpenAIChatClient

agent = Agent(
    chat_client=AzureOpenAIChatClient(
        endpoint="https://<myresource>.openai.azure.com",
        credential=AzureCliCredential(),
        ai_model_id="gpt-4o-mini"
    ),
    name="Assistant",
    instructions="You are a helpful assistant."
)

thread = agent.get_new_thread()
Run the agent, passing in the thread, so that the AgentThread includes this exchange.

Python
# Run the agent and append the exchange to the thread
response = await agent.run("Tell me a short pirate joke.", thread=thread)
print(response.text)
Call the serialize method on the thread to serialize it to a dictionary. It can then be converted to JSON for storage and saved to a database, blob storage, or file.

Python
import json
import tempfile
import os

# Serialize the thread state
serialized_thread = await thread.serialize()
serialized_json = json.dumps(serialized_thread)

# Example: save to a local file (replace with DB or blob storage in production)
temp_dir = tempfile.gettempdir()
file_path = os.path.join(temp_dir, "agent_thread.json")
with open(file_path, "w") as f:
    f.write(serialized_json)
Load the persisted JSON from storage and recreate the AgentThread instance from it. The thread must be deserialized using an agent instance. This should be the same agent type that was used to create the original thread. This is because agents might have their own thread types and might construct threads with additional functionality that is specific to that agent type.

Python
# Read persisted JSON
with open(file_path, "r") as f:
    loaded_json = f.read()

reloaded_data = json.loads(loaded_json)

# Deserialize the thread into an AgentThread tied to the same agent type
resumed_thread = await agent.deserialize_thread(reloaded_data)
Use the resumed thread to continue the conversation.

Python
# Continue the conversation with resumed thread
response = await agent.run("Now tell that joke in the voice of a pirate.", thread=resumed_thread)
print(response.text)


## Adding Memory to an Agent
Choose a programming language
This tutorial shows how to add memory to an agent by implementing a ContextProvider and attaching it to the agent.

 Important

Not all agent types support ContextProvider. This step uses a Agent, which does support ContextProvider.

Prerequisites
For prerequisites and installing packages, see the Create and run a simple agent step in this tutorial.

Create a ContextProvider
ContextProvider is an abstract class that you can inherit from, and which can be associated with an AgentThread for a Agent. It allows you to:

Run custom logic before and after the agent invokes the underlying inference service.
Provide additional context to the agent before it invokes the underlying inference service.
Inspect all messages provided to and produced by the agent.
Pre and post invocation events
The ContextProvider class has two methods that you can override to run custom logic before and after the agent invokes the underlying inference service:

invoking - called before the agent invokes the underlying inference service. You can provide additional context to the agent by returning a Context object. This context will be merged with the agent's existing context before invoking the underlying service. It is possible to provide instructions, tools, and messages to add to the request.
invoked - called after the agent has received a response from the underlying inference service. You can inspect the request and response messages, and update the state of the context provider.
Serialization
ContextProvider instances are created and attached to an AgentThread when the thread is created, and when a thread is resumed from a serialized state.

The ContextProvider instance might have its own state that needs to be persisted between invocations of the agent. For example, a memory component that remembers information about the user might have memories as part of its state.

To allow persisting threads, you need to implement serialization for the ContextProvider class. You also need to provide a constructor that can restore state from serialized data when resuming a thread.

Sample ContextProvider implementation
The following example of a custom memory component remembers a user's name and age and provides it to the agent before each invocation.

First, create a model class to hold the memories.

Python
from pydantic import BaseModel

class UserInfo(BaseModel):
    name: str | None = None
    age: int | None = None
Then you can implement the ContextProvider to manage the memories. The UserInfoMemory class below contains the following behavior:

It uses a chat client to look for the user's name and age in user messages when new messages are added to the thread at the end of each run.
It provides any current memories to the agent before each invocation.
If no memories are available, it instructs the agent to ask the user for the missing information, and not to answer any questions until the information is provided.
It also implements serialization to allow persisting the memories as part of the thread state.
Python

from collections.abc import MutableSequence, Sequence
from typing import Any

from agent_framework import ContextProvider, Context, Agent, SupportsChatGetResponse, Message, ChatOptions


class UserInfoMemory(ContextProvider):
    def __init__(self, chat_client: SupportsChatGetResponse, user_info: UserInfo | None = None, **kwargs: Any):
        """Create the memory.

        If you pass in kwargs, they will be attempted to be used to create a UserInfo object.
        """
        self._chat_client = chat_client
        if user_info:
            self.user_info = user_info
        elif kwargs:
            self.user_info = UserInfo.model_validate(kwargs)
        else:
            self.user_info = UserInfo()

    async def invoked(
        self,
        request_messages: Message | Sequence[Message],
        response_messages: Message | Sequence[Message] | None = None,
        invoke_exception: Exception | None = None,
        **kwargs: Any,
    ) -> None:
        """Extract user information from messages after each agent call."""
        # Ensure request_messages is a list
        messages_list = [request_messages] if isinstance(request_messages, Message) else list(request_messages)

        # Check if we need to extract user info from user messages
        user_messages = [msg for msg in messages_list if msg.role.value == "user"]

        if (self.user_info.name is None or self.user_info.age is None) and user_messages:
            try:
                # Use the chat client to extract structured information
                result = await self._chat_client.get_response(
                    messages=messages_list,
                    chat_options=ChatOptions(
                        instructions=(
                            "Extract the user's name and age from the message if present. "
                            "If not present return nulls."
                        ),
                        response_format=UserInfo,
                    ),
                )

                # Update user info with extracted data
                if result.value and isinstance(result.value, UserInfo):
                    if self.user_info.name is None and result.value.name:
                        self.user_info.name = result.value.name
                    if self.user_info.age is None and result.value.age:
                        self.user_info.age = result.value.age

            except Exception:
                pass  # Failed to extract, continue without updating

    async def invoking(self, messages: Message | MutableSequence[Message], **kwargs: Any) -> Context:
        """Provide user information context before each agent call."""
        instructions: list[str] = []

        if self.user_info.name is None:
            instructions.append(
                "Ask the user for their name and politely decline to answer any questions until they provide it."
            )
        else:
            instructions.append(f"The user's name is {self.user_info.name}.")

        if self.user_info.age is None:
            instructions.append(
                "Ask the user for their age and politely decline to answer any questions until they provide it."
            )
        else:
            instructions.append(f"The user's age is {self.user_info.age}.")

        # Return context with additional instructions
        return Context(instructions=" ".join(instructions))

    def serialize(self) -> str:
        """Serialize the user info for thread persistence."""
        return self.user_info.model_dump_json()
Using the ContextProvider with an agent
To use the custom ContextProvider, you need to provide the instantiated ContextProvider when creating the agent.

When creating a Agent you can provide the context_provider parameter to attach the memory component to the agent.

Python
import asyncio
from agent_framework import Agent
from agent_framework.azure import AzureAIAgentClient
from azure.identity.aio import AzureCliCredential

async def main():
    async with AzureCliCredential() as credential:
        chat_client = AzureAIAgentClient(credential=credential)

        # Create the memory provider
        memory_provider = UserInfoMemory(chat_client)

        # Create the agent with memory
        async with Agent(
            chat_client=chat_client,
            instructions="You are a friendly assistant. Always address the user by their name.",
            context_provider=memory_provider,
        ) as agent:
            # Create a new thread for the conversation
            thread = agent.get_new_thread()

            print(await agent.run("Hello, what is the square root of 9?", thread=thread))
            print(await agent.run("My name is Ruaidhrí", thread=thread))
            print(await agent.run("I am 20 years old", thread=thread))

            # Access the memory component via the thread's context_providers attribute and inspect the memories
            if thread.context_provider:
                user_info_memory = thread.context_provider.providers[0]
                if isinstance(user_info_memory, UserInfoMemory):
                    print()
                    print(f"MEMORY - User Name: {user_info_memory.user_info.name}")
                    print(f"MEMORY - User Age: {user_info_memory.user_info.age}")


if __name__ == "__main__":
    asyncio.run(main())


## Create a Simple Sequential Workflow
Choose a programming language
This tutorial demonstrates how to create a simple sequential workflow using Agent Framework Workflows.

Sequential workflows are the foundation of building complex AI agent systems. This tutorial shows how to create a simple two-step workflow where each step processes data and passes it to the next step.

Overview
In this tutorial, you'll create a workflow with two executors:

Upper Case Executor - Converts input text to uppercase
Reverse Text Executor - Reverses the text and outputs the final result
The workflow demonstrates core concepts like:

Two ways to define a unit of work (an executor node):
A custom class that subclasses Executor with an async method marked by @handler
A standalone async function decorated with @executor
Connecting executors with WorkflowBuilder
Passing data between steps with ctx.send_message()
Yielding final output with ctx.yield_output()
Streaming events for real-time observability
Concepts Covered
Executors
Direct Edges
Workflow Builder
Events
Prerequisites
Python 3.10 or later
Agent Framework Core Python package installed: pip install agent-framework-core --pre
No external AI services required for this basic example
Step-by-Step Implementation
The following sections show how to build the sequential workflow step by step.

Step 1: Import Required Modules
First, import the necessary modules from Agent Framework:

Python
import asyncio
from typing_extensions import Never
from agent_framework import WorkflowBuilder, WorkflowContext, executor
Step 2: Create the First Executor
Create an executor that converts text to uppercase by implementing an executor with a handler method:

Python
class UpperCase(Executor):
    def __init__(self, id: str):
        super().__init__(id=id)

    @handler
    async def to_upper_case(self, text: str, ctx: WorkflowContext[str]) -> None:
        """Convert the input to uppercase and forward it to the next node.

        Note: The WorkflowContext is parameterized with the type this handler will
        emit. Here WorkflowContext[str] means downstream nodes should expect str.
        """
        result = text.upper()

        # Send the result to the next executor in the workflow.
        await ctx.send_message(result)
Key Points:

Subclassing Executor lets you define a named node with lifecycle hooks if needed
The @handler decorator marks the async method that does the work
The handler signature follows a contract:
First parameter is the typed input to this node (here: text: str)
Second parameter is a WorkflowContext[T_Out], where T_Out is the type of data this node will emit via ctx.send_message() (here: str)
Within a handler you typically compute a result and forward it to downstream nodes using ctx.send_message(result)
Step 3: Create the Second Executor
For simple steps you can skip subclassing and define an async function with the same signature pattern (typed input + WorkflowContext) and decorate it with @executor. This creates a fully functional node that can be wired into a flow:

Python
@executor(id="reverse_text_executor")
async def reverse_text(text: str, ctx: WorkflowContext[Never, str]) -> None:
    """Reverse the input and yield the workflow output."""
    result = text[::-1]

    # Yield the final output for this workflow run
    await ctx.yield_output(result)
Key Points:

The @executor decorator transforms a standalone async function into a workflow node
The WorkflowContext is parameterized with two types:
T_Out = Never: this node does not send messages to downstream nodes
T_W_Out = str: this node yields workflow output of type str
Terminal nodes yield outputs using ctx.yield_output() to provide workflow results
The workflow completes when it becomes idle (no more work to do)
Step 4: Build the Workflow
Connect the executors using WorkflowBuilder:

Python
upper_case = UpperCase(id="upper_case_executor")

workflow = (
    WorkflowBuilder(start_executor=upper_case)
    .add_edge(upper_case, reverse_text)
    .build()
)
Key Points:

start_executor in the constructor defines the entry point
add_edge() creates directed connections between executors
build() finalizes the workflow
Step 5: Run the Workflow with Streaming
Execute the workflow and observe events in real-time:

Python
async def main():
    # Run the workflow and stream events
    async for event in workflow.run_stream("hello world"):
        print(f"Event: {event}")
        if event.type == "output":
            print(f"Workflow completed with result: {event.data}")

if __name__ == "__main__":
    asyncio.run(main())
Step 6: Understanding the Output
When you run the workflow, you'll see events like:

text
Event: WorkflowEvent(type='executor_invoked', executor_id='upper_case_executor')
Event: WorkflowEvent(type='executor_completed', executor_id='upper_case_executor')
Event: WorkflowEvent(type='executor_invoked', executor_id='reverse_text_executor')
Event: WorkflowEvent(type='executor_completed', executor_id='reverse_text_executor')
Event: WorkflowEvent(type='output', executor_id='reverse_text_executor', data='DLROW OLLEH')
Workflow completed with result: DLROW OLLEH
Key Concepts Explained
Two Ways to Define Executors
Custom class (subclassing Executor): Best when you need lifecycle hooks or complex state. Define an async method with the @handler decorator.
Function-based (@executor decorator): Best for simple steps. Define a standalone async function with the same signature pattern.
Both approaches use the same handler signature:

First parameter: the typed input to this node
Second parameter: a WorkflowContext[T_Out, T_W_Out]
Workflow Context Types
The WorkflowContext generic type defines what data flows between executors:

WorkflowContext[T_Out] - Used for nodes that send messages of type T_Out to downstream nodes via ctx.send_message()
WorkflowContext[T_Out, T_W_Out] - Used for nodes that also yield workflow output of type T_W_Out via ctx.yield_output()
WorkflowContext without type parameters is equivalent to WorkflowContext[Never, Never], meaning this node neither sends messages to downstream nodes nor yields workflow output
Event Types
During streaming execution, you'll observe these event types:

ExecutorInvokedEvent - When an executor starts processing
ExecutorCompletedEvent - When an executor finishes processing
WorkflowOutputEvent - Contains the final workflow result
Python Workflow Builder Pattern
The WorkflowBuilder provides a fluent API for constructing workflows:

add_edge(): Creates directed connections between executors
set_start_executor(): Defines the workflow entry point
build(): Finalizes and returns an immutable workflow object
Complete Example
For the complete, ready-to-run implementation, see the sample in the Agent Framework repository.

This sample includes:

Full implementation with all imports and documentation
Additional comments explaining the workflow concepts
Sample output showing the expected results


## Create a Simple Concurrent Workflow
Choose a programming language
This tutorial demonstrates how to create a concurrent workflow using Agent Framework. You'll learn to implement fan-out and fan-in patterns that enable parallel processing, allowing multiple executors or agents to work simultaneously and then aggregate their results.

In the Python implementation, you'll build a concurrent workflow that processes data through multiple parallel executors and aggregates results of different types. This example demonstrates how the framework handles mixed result types from concurrent processing.

What You'll Build
You'll create a workflow that:

Takes a list of numbers as input
Distributes the list to two parallel executors (one calculating average, one calculating sum)
Aggregates the different result types (float and int) into a final output
Demonstrates how the framework handles different result types from concurrent executors
Concepts Covered
Executors
Fan-out Edges
Fan-in Edges
Workflow Builder
Events
Prerequisites
Python 3.10 or later
Agent Framework Core installed: pip install agent-framework-core --pre
Step 1: Import Required Dependencies
Start by importing the necessary components from Agent Framework:

Python
import asyncio
import random

from agent_framework import Executor, WorkflowBuilder, WorkflowContext, handler
from typing_extensions import Never
Step 2: Create the Dispatcher Executor
The dispatcher is responsible for distributing the initial input to multiple parallel executors:

Python
class Dispatcher(Executor):
    """
    The sole purpose of this executor is to dispatch the input of the workflow to
    other executors.
    """

    @handler
    async def handle(self, numbers: list[int], ctx: WorkflowContext[list[int]]):
        if not numbers:
            raise RuntimeError("Input must be a valid list of integers.")

        await ctx.send_message(numbers)
Step 3: Create Parallel Processing Executors
Create two executors that will process the data concurrently:

Python
class Average(Executor):
    """Calculate the average of a list of integers."""

    @handler
    async def handle(self, numbers: list[int], ctx: WorkflowContext[float]):
        average: float = sum(numbers) / len(numbers)
        await ctx.send_message(average)


class Sum(Executor):
    """Calculate the sum of a list of integers."""

    @handler
    async def handle(self, numbers: list[int], ctx: WorkflowContext[int]):
        total: int = sum(numbers)
        await ctx.send_message(total)
Step 4: Create the Aggregator Executor
The aggregator collects results from the parallel executors and yields the final output:

Python
class Aggregator(Executor):
    """Aggregate the results from the different tasks and yield the final output."""

    @handler
    async def handle(self, results: list[int | float], ctx: WorkflowContext[Never, list[int | float]]):
        """Receive the results from the source executors.

        The framework will automatically collect messages from the source executors
        and deliver them as a list.

        Args:
            results (list[int | float]): execution results from upstream executors.
                The type annotation must be a list of union types that the upstream
                executors will produce.
            ctx (WorkflowContext[Never, list[int | float]]): A workflow context that can yield the final output.
        """
        await ctx.yield_output(results)
Step 5: Build the Workflow
Connect the executors using fan-out and fan-in edge patterns:

Python
async def main() -> None:
    # 1) Create the executors
    dispatcher = Dispatcher(id="dispatcher")
    average = Average(id="average")
    summation = Sum(id="summation")
    aggregator = Aggregator(id="aggregator")

    # 2) Build a simple fan out and fan in workflow
    workflow = (
        WorkflowBuilder(start_executor=dispatcher)
        .add_fan_out_edges(dispatcher, [average, summation])
        .add_fan_in_edges([average, summation], aggregator)
        .build()
    )
Step 6: Run the Workflow
Execute the workflow with sample data and capture the output:

Python
    # 3) Run the workflow
    output: list[int | float] | None = None
    async for event in workflow.run_stream([random.randint(1, 100) for _ in range(10)]):
        if event.type == "output":
            output = event.data

    if output is not None:
        print(output)

if __name__ == "__main__":
    asyncio.run(main())
How It Works
Fan-Out: The Dispatcher receives the input list and sends it to both the Average and Sum executors simultaneously
Parallel Processing: Both executors process the same input concurrently, producing different result types:
Average executor produces a float result
Sum executor produces an int result
Fan-In: The Aggregator receives results from both executors as a list containing both types
Type Handling: The framework automatically handles the different result types using union types (int | float)
Key Concepts
Fan-Out Edges: Use add_fan_out_edges() to send the same input to multiple executors
Fan-In Edges: Use add_fan_in_edges() to collect results from multiple source executors
Union Types: Handle different result types using type annotations like list[int | float]
Concurrent Execution: Multiple executors process data simultaneously, improving performance
Complete Implementation
For the complete working implementation of this concurrent workflow, see the aggregate_results_of_different_types.py sample in the Agent Framework repository.


## Agents in Workflows
Choose a programming language
This tutorial demonstrates how to integrate AI agents into workflows using Agent Framework. You'll learn to create workflows that leverage the power of specialized AI agents for content creation, review, and other collaborative tasks.

What You'll Build
You'll create a workflow that:

Uses Azure AI Agent Service to create intelligent agents
Implements a Writer agent that creates content based on prompts
Implements a Reviewer agent that provides feedback on the content
Connects agents in a sequential workflow pipeline
Streams real-time updates as agents process requests
Demonstrates proper async context management for Azure AI clients
Concepts Covered
Agents in Workflows
Direct Edges
Workflow Builder
Prerequisites
Python 3.10 or later
Agent Framework installed: pip install agent-framework-azure-ai --pre
Azure AI Agent Service configured with proper environment variables
Azure CLI authentication: az login
Step 1: Import Required Dependencies
Start by importing the necessary components for Azure AI agents and workflows:

Python
import asyncio
from collections.abc import Awaitable, Callable
from contextlib import AsyncExitStack
from typing import Any

from agent_framework import AgentResponseUpdate, WorkflowBuilder
from agent_framework.azure import AzureAIAgentClient
from azure.identity.aio import AzureCliCredential
Step 2: Create Azure AI Agent Factory
Create a helper function to manage Azure AI agent creation with proper async context handling:

Python
async def create_azure_ai_agent() -> tuple[Callable[..., Awaitable[Any]], Callable[[], Awaitable[None]]]:
    """Helper method to create an Azure AI agent factory and a close function.

    This makes sure the async context managers are properly handled.
    """
    stack = AsyncExitStack()
    cred = await stack.enter_async_context(AzureCliCredential())

    client = await stack.enter_async_context(AzureAIAgentClient(async_credential=cred))

    async def agent(**kwargs: Any) -> Any:
        return await stack.enter_async_context(client.as_agent(**kwargs))

    async def close() -> None:
        await stack.aclose()

    return agent, close
Step 3: Create Specialized Azure AI Agents
Create two specialized agents for content creation and review:

Python
async def main() -> None:
    agent, close = await create_azure_ai_agent()
    try:
        # Create a Writer agent that generates content
        writer = await agent(
            name="Writer",
            instructions=(
                "You are an excellent content writer. You create new content and edit contents based on the feedback."
            ),
        )

        # Create a Reviewer agent that provides feedback
        reviewer = await agent(
            name="Reviewer",
            instructions=(
                "You are an excellent content reviewer. "
                "Provide actionable feedback to the writer about the provided content. "
                "Provide the feedback in the most concise manner possible."
            ),
        )
Step 4: Build the Workflow
Connect the agents in a sequential workflow using the builder:

Python
        # Build the workflow with agents as executors
        workflow = WorkflowBuilder(start_executor=writer).add_edge(writer, reviewer).build()
Step 5: Execute with Streaming
Run the workflow with streaming to observe real-time updates from both agents:

Python
        last_executor_id: str | None = None

        events = workflow.run_stream("Create a slogan for a new electric SUV that is affordable and fun to drive.")
        async for event in events:
            if event.type == "output" and isinstance(event.data, AgentResponseUpdate):
                # Handle streaming updates from agents
                eid = event.executor_id
                if eid != last_executor_id:
                    if last_executor_id is not None:
                        print()
                    print(f"{eid}:", end=" ", flush=True)
                    last_executor_id = eid
                print(event.data, end="", flush=True)
            elif event.type == "output":
                print("\n===== Final output =====")
                print(event.data)
    finally:
        await close()
Step 6: Complete Main Function
Wrap everything in the main function with proper async execution:

Python
if __name__ == "__main__":
    asyncio.run(main())
How It Works
Azure AI Client Setup: Uses AzureAIAgentClient with Azure CLI credentials for authentication
Agent Factory Pattern: Creates a factory function that manages async context lifecycle for multiple agents
Sequential Processing: Writer agent generates content first, then passes it to the Reviewer agent
Streaming Updates: Output events (type="output") with AgentResponseUpdate data provide real-time token updates as agents generate responses
Context Management: Proper cleanup of Azure AI resources using AsyncExitStack
Key Concepts
Azure AI Agent Service: Cloud-based AI agents with advanced reasoning capabilities
WorkflowEvent: Output events (type="output") contain agent output data (AgentResponseUpdate for streaming, AgentResponse for non-streaming)
AsyncExitStack: Proper async context management for multiple resources
Agent Factory Pattern: Reusable agent creation with shared client configuration
Sequential Workflow: Agents connected in a pipeline where output flows from one to the next


## Create a Workflow with Branching Logic
Choose a programming language
In this tutorial, you will learn how to create a workflow with branching logic using Agent Framework. Branching logic allows your workflow to make decisions based on certain conditions, enabling more complex and dynamic behavior.

Conditional Edges
Conditional edges allow your workflow to make routing decisions based on the content or properties of messages flowing through the workflow. This enables dynamic branching where different execution paths are taken based on runtime conditions.

What You'll Build
You'll create an email processing workflow that demonstrates conditional routing:

A spam detection agent that analyzes incoming emails
Conditional edges that route emails to different handlers based on classification
A legitimate email handler that drafts professional responses
A spam handler that marks suspicious emails
Concepts Covered
Conditional Edges
Prerequisites
Python 3.10 or later
Agent Framework installed: pip install agent-framework-core --pre
Azure OpenAI service configured with proper environment variables
Azure CLI authentication: az login
Step 1: Import Required Dependencies
Start by importing the necessary components for conditional workflows:

Python
import asyncio
import os
from dataclasses import dataclass
from typing import Any, Literal
from uuid import uuid4

from typing_extensions import Never

from agent_framework import (
    AgentExecutor,
    AgentExecutorRequest,
    AgentExecutorResponse,
    Message,
    Role,
    WorkflowBuilder,
    WorkflowContext,
    executor,
    Case,
    Default,
)
from agent_framework.azure import AzureOpenAIChatClient
from azure.identity import AzureCliCredential
from pydantic import BaseModel
Step 2: Define Data Models
Create Pydantic models for structured data exchange between workflow components:

Python
class DetectionResult(BaseModel):
    """Represents the result of spam detection."""
    # is_spam drives the routing decision taken by edge conditions
    is_spam: bool
    # Human readable rationale from the detector
    reason: str
    # The agent must include the original email so downstream agents can operate without reloading content
    email_content: str


class EmailResponse(BaseModel):
    """Represents the response from the email assistant."""
    # The drafted reply that a user could copy or send
    response: str
Step 3: Create Condition Functions
Define condition functions that will determine routing decisions:

Python
def get_condition(expected_result: bool):
    """Create a condition callable that routes based on DetectionResult.is_spam."""

    # The returned function will be used as an edge predicate.
    # It receives whatever the upstream executor produced.
    def condition(message: Any) -> bool:
        # Defensive guard. If a non AgentExecutorResponse appears, let the edge pass to avoid dead ends.
        if not isinstance(message, AgentExecutorResponse):
            return True

        try:
            # Prefer parsing a structured DetectionResult from the agent JSON text.
            # Using model_validate_json ensures type safety and raises if the shape is wrong.
            detection = DetectionResult.model_validate_json(message.agent_run_response.text)
            # Route only when the spam flag matches the expected path.
            return detection.is_spam == expected_result
        except Exception:
            # Fail closed on parse errors so we do not accidentally route to the wrong path.
            # Returning False prevents this edge from activating.
            return False

    return condition
Step 4: Create Handler Executors
Define executors to handle different routing outcomes:

Python
@executor(id="send_email")
async def handle_email_response(response: AgentExecutorResponse, ctx: WorkflowContext[Never, str]) -> None:
    """Handle legitimate emails by drafting a professional response."""
    # Downstream of the email assistant. Parse a validated EmailResponse and yield the workflow output.
    email_response = EmailResponse.model_validate_json(response.agent_run_response.text)
    await ctx.yield_output(f"Email sent:\n{email_response.response}")


@executor(id="handle_spam")
async def handle_spam_classifier_response(response: AgentExecutorResponse, ctx: WorkflowContext[Never, str]) -> None:
    """Handle spam emails by marking them appropriately."""
    # Spam path. Confirm the DetectionResult and yield the workflow output. Guard against accidental non spam input.
    detection = DetectionResult.model_validate_json(response.agent_run_response.text)
    if detection.is_spam:
        await ctx.yield_output(f"Email marked as spam: {detection.reason}")
    else:
        # This indicates the routing predicate and executor contract are out of sync.
        raise RuntimeError("This executor should only handle spam messages.")


@executor(id="to_email_assistant_request")
async def to_email_assistant_request(
    response: AgentExecutorResponse, ctx: WorkflowContext[AgentExecutorRequest]
) -> None:
    """Transform spam detection response into a request for the email assistant."""
    # Parse the detection result and extract the email content for the assistant
    detection = DetectionResult.model_validate_json(response.agent_run_response.text)

    # Create a new request for the email assistant with the original email content
    request = AgentExecutorRequest(
        messages=[Message(Role.USER, text=detection.email_content)],
        should_respond=True
    )
    await ctx.send_message(request)
Step 5: Create AI Agents
Set up the Azure OpenAI agents with structured output formatting:

Python
async def main() -> None:
    # Create agents
    # AzureCliCredential uses your current az login. This avoids embedding secrets in code.
    chat_client = AzureOpenAIChatClient(credential=AzureCliCredential())

    # Agent 1. Classifies spam and returns a DetectionResult object.
    # response_format enforces that the LLM returns parsable JSON for the Pydantic model.
    spam_detection_agent = AgentExecutor(
        chat_client.as_agent(
            instructions=(
                "You are a spam detection assistant that identifies spam emails. "
                "Always return JSON with fields is_spam (bool), reason (string), and email_content (string). "
                "Include the original email content in email_content."
            ),
            response_format=DetectionResult,
        ),
        id="spam_detection_agent",
    )

    # Agent 2. Drafts a professional reply. Also uses structured JSON output for reliability.
    email_assistant_agent = AgentExecutor(
        chat_client.as_agent(
            instructions=(
                "You are an email assistant that helps users draft professional responses to emails. "
                "Your input might be a JSON object that includes 'email_content'; base your reply on that content. "
                "Return JSON with a single field 'response' containing the drafted reply."
            ),
            response_format=EmailResponse,
        ),
        id="email_assistant_agent",
    )
Step 6: Build the Conditional Workflow
Create a workflow with conditional edges that route based on spam detection results:

Python
    # Build the workflow graph.
    # Start at the spam detector.
    # If not spam, hop to a transformer that creates a new AgentExecutorRequest,
    # then call the email assistant, then finalize.
    # If spam, go directly to the spam handler and finalize.
    workflow = (
        WorkflowBuilder(start_executor=spam_detection_agent)
        # Not spam path: transform response -> request for assistant -> assistant -> send email
        .add_edge(spam_detection_agent, to_email_assistant_request, condition=get_condition(False))
        .add_edge(to_email_assistant_request, email_assistant_agent)
        .add_edge(email_assistant_agent, handle_email_response)
        # Spam path: send to spam handler
        .add_edge(spam_detection_agent, handle_spam_classifier_response, condition=get_condition(True))
        .build()
    )
Step 7: Execute the Workflow
Run the workflow with sample email content:

Python
    # Read Email content from the sample resource file.
    # This keeps the sample deterministic since the model sees the same email every run.
    email_path = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "resources", "email.txt")

    with open(email_path) as email_file:  # noqa: ASYNC230
        email = email_file.read()

    # Execute the workflow. Since the start is an AgentExecutor, pass an AgentExecutorRequest.
    # The workflow completes when it becomes idle (no more work to do).
    request = AgentExecutorRequest(messages=[Message(Role.USER, text=email)], should_respond=True)
    events = await workflow.run(request)
    outputs = events.get_outputs()
    if outputs:
        print(f"Workflow output: {outputs[0]}")


if __name__ == "__main__":
    asyncio.run(main())
How Conditional Edges Work
Condition Functions: The get_condition() function creates a predicate that examines the message content and returns True or False to determine if the edge should be traversed.

Message Inspection: Conditions can inspect any aspect of the message, including structured data from agent responses parsed with Pydantic models.

Defensive Programming: The condition function includes error handling to prevent routing failures when parsing structured data.

Dynamic Routing: Based on the spam detection result, emails are automatically routed to either the email assistant (for legitimate emails) or the spam handler (for suspicious emails).

Key Concepts
Edge Conditions: Boolean predicates that determine whether an edge should be traversed
Structured Outputs: Using Pydantic models with response_format ensures reliable data parsing
Defensive Routing: Condition functions handle edge cases to prevent workflow dead-ends
Message Transformation: Executors can transform message types between workflow steps
Complete Implementation
For the complete working implementation, see the edge_condition.py sample in the Agent Framework repository.

Switch-Case Edges
Building on Conditional Edges
The previous conditional edges example demonstrated two-way routing (spam vs. legitimate emails). However, many real-world scenarios require more sophisticated decision trees. Switch-case edges provide a cleaner, more maintainable solution when you need to route to multiple destinations based on different conditions.

What You'll Build Next
You'll extend the email processing workflow to handle three decision paths:

NotSpam → Email Assistant → Send Email
Spam → Mark as Spam
Uncertain → Flag for Manual Review (default case)
The key improvement is using a single switch-case edge group instead of multiple individual conditional edges, making the workflow easier to understand and maintain as decision complexity grows.

Concepts Covered
Switch-Case Edges
Enhanced Data Models
Update your data models to support the three-way classification:

Python
from typing import Literal

class DetectionResultAgent(BaseModel):
    """Structured output returned by the spam detection agent."""

    # The agent classifies the email into one of three categories
    spam_decision: Literal["NotSpam", "Spam", "Uncertain"]
    reason: str

class EmailResponse(BaseModel):
    """Structured output returned by the email assistant agent."""

    response: str

@dataclass
class DetectionResult:
    """Internal typed payload used for routing and downstream handling."""

    spam_decision: str
    reason: str
    email_id: str

@dataclass
class Email:
    """In memory record of the email content stored in shared state."""

    email_id: str
    email_content: str
Switch-Case Condition Factory
Create a reusable condition factory that generates predicates for each spam decision:

Python
def get_case(expected_decision: str):
    """Factory that returns a predicate matching a specific spam_decision value."""

    def condition(message: Any) -> bool:
        # Only match when the upstream payload is a DetectionResult with the expected decision
        return isinstance(message, DetectionResult) and message.spam_decision == expected_decision

    return condition
This factory approach:

Reduces Code Duplication: One function generates all condition predicates
Ensures Consistency: All conditions follow the same pattern
Simplifies Maintenance: Changes to condition logic happen in one place
Workflow Executors with Shared State
Implement executors that use shared state to avoid passing large email content through every workflow step:

Python
EMAIL_STATE_PREFIX = "email:"
CURRENT_EMAIL_ID_KEY = "current_email_id"

@executor(id="store_email")
async def store_email(email_text: str, ctx: WorkflowContext[AgentExecutorRequest]) -> None:
    """Store email content once and pass around a lightweight ID reference."""

    # Persist the raw email content in shared state
    new_email = Email(email_id=str(uuid4()), email_content=email_text)
    ctx.set_state(f"{EMAIL_STATE_PREFIX}{new_email.email_id}", new_email)
    ctx.set_state(CURRENT_EMAIL_ID_KEY, new_email.email_id)

    # Forward email to spam detection agent
    await ctx.send_message(
        AgentExecutorRequest(messages=[Message(Role.USER, text=new_email.email_content)], should_respond=True)
    )

@executor(id="to_detection_result")
async def to_detection_result(response: AgentExecutorResponse, ctx: WorkflowContext[DetectionResult]) -> None:
    """Transform agent response into a typed DetectionResult with email ID."""

    # Parse the agent's structured JSON output
    parsed = DetectionResultAgent.model_validate_json(response.agent_run_response.text)
    email_id: str = ctx.get_state(CURRENT_EMAIL_ID_KEY)

    # Create typed message for switch-case routing
    await ctx.send_message(DetectionResult(
        spam_decision=parsed.spam_decision,
        reason=parsed.reason,
        email_id=email_id
    ))

@executor(id="submit_to_email_assistant")
async def submit_to_email_assistant(detection: DetectionResult, ctx: WorkflowContext[AgentExecutorRequest]) -> None:
    """Handle NotSpam emails by forwarding to the email assistant."""

    # Guard against misrouting
    if detection.spam_decision != "NotSpam":
        raise RuntimeError("This executor should only handle NotSpam messages.")

    # Retrieve original email content from shared state
    email: Email = ctx.get_state(f"{EMAIL_STATE_PREFIX}{detection.email_id}")
    await ctx.send_message(
        AgentExecutorRequest(messages=[Message(Role.USER, text=email.email_content)], should_respond=True)
    )

@executor(id="finalize_and_send")
async def finalize_and_send(response: AgentExecutorResponse, ctx: WorkflowContext[Never, str]) -> None:
    """Parse email assistant response and yield final output."""

    parsed = EmailResponse.model_validate_json(response.agent_run_response.text)
    await ctx.yield_output(f"Email sent: {parsed.response}")

@executor(id="handle_spam")
async def handle_spam(detection: DetectionResult, ctx: WorkflowContext[Never, str]) -> None:
    """Handle confirmed spam emails."""

    if detection.spam_decision == "Spam":
        await ctx.yield_output(f"Email marked as spam: {detection.reason}")
    else:
        raise RuntimeError("This executor should only handle Spam messages.")

@executor(id="handle_uncertain")
async def handle_uncertain(detection: DetectionResult, ctx: WorkflowContext[Never, str]) -> None:
    """Handle uncertain classifications that need manual review."""

    if detection.spam_decision == "Uncertain":
        # Include original content for human review
        email: Email | None = ctx.get_state(f"{EMAIL_STATE_PREFIX}{detection.email_id}")
        await ctx.yield_output(
            f"Email marked as uncertain: {detection.reason}. Email content: {getattr(email, 'email_content', '')}"
        )
    else:
        raise RuntimeError("This executor should only handle Uncertain messages.")
Create Enhanced AI Agent
Update the spam detection agent to be less confident and return three-way classifications:

Python
async def main():
    chat_client = AzureOpenAIChatClient(credential=AzureCliCredential())

    # Enhanced spam detection agent with three-way classification
    spam_detection_agent = AgentExecutor(
        chat_client.as_agent(
            instructions=(
                "You are a spam detection assistant that identifies spam emails. "
                "Be less confident in your assessments. "
                "Always return JSON with fields 'spam_decision' (one of NotSpam, Spam, Uncertain) "
                "and 'reason' (string)."
            ),
            response_format=DetectionResultAgent,
        ),
        id="spam_detection_agent",
    )

    # Email assistant remains the same
    email_assistant_agent = AgentExecutor(
        chat_client.as_agent(
            instructions=(
                "You are an email assistant that helps users draft responses to emails with professionalism."
            ),
            response_format=EmailResponse,
        ),
        id="email_assistant_agent",
    )
Build Workflow with Switch-Case Edge Group
Replace multiple conditional edges with a single switch-case group:

Python
    # Build workflow using switch-case for cleaner three-way routing
    workflow = (
        WorkflowBuilder(start_executor=store_email)
        .add_edge(store_email, spam_detection_agent)
        .add_edge(spam_detection_agent, to_detection_result)
        .add_switch_case_edge_group(
            to_detection_result,
            [
                # Explicit cases for specific decisions
                Case(condition=get_case("NotSpam"), target=submit_to_email_assistant),
                Case(condition=get_case("Spam"), target=handle_spam),
                # Default case catches anything that doesn't match above
                Default(target=handle_uncertain),
            ],
        )
        .add_edge(submit_to_email_assistant, email_assistant_agent)
        .add_edge(email_assistant_agent, finalize_and_send)
        .build()
    )
Execute and Test
Run the workflow with ambiguous email content that demonstrates the three-way routing:

Python
    # Use ambiguous email content that might trigger uncertain classification
    email = (
        "Hey there, I noticed you might be interested in our latest offer—no pressure, but it expires soon. "
        "Let me know if you'd like more details."
    )

    # Execute and display results
    events = await workflow.run(email)
    outputs = events.get_outputs()
    if outputs:
        for output in outputs:
            print(f"Workflow output: {output}")
Key Advantages of Switch-Case Edges
Cleaner Syntax: One edge group instead of multiple conditional edges
Ordered Evaluation: Cases are evaluated sequentially, stopping at the first match
Guaranteed Routing: The default case ensures messages never get stuck
Better Maintainability: Adding new cases requires minimal changes
Type Safety: Each executor validates its input to catch routing errors
Comparison: Conditional vs. Switch-Case
Before (Conditional Edges):

Python
.add_edge(detector, handler_a, condition=lambda x: x.result == "A")
.add_edge(detector, handler_b, condition=lambda x: x.result == "B")
.add_edge(detector, handler_c, condition=lambda x: x.result == "C")
After (Switch-Case):

Python
.add_switch_case_edge_group(
    detector,
    [
        Case(condition=lambda x: x.result == "A", target=handler_a),
        Case(condition=lambda x: x.result == "B", target=handler_b),
        Default(target=handler_c),  # Catches everything else
    ],
)
The switch-case pattern scales much better as the number of routing decisions grows, and the default case provides a safety net for unexpected values.

Switch-Case Sample Code
For the complete working implementation, see the switch_case_edge_group.py sample in the Agent Framework repository.

Multi-Selection Edges
Beyond Switch-Case: Multi-Selection Routing
While switch-case edges route messages to exactly one destination, real-world workflows often need to trigger multiple parallel operations based on data characteristics. Partitioned edges (implemented as multi-selection edge groups) enable sophisticated fan-out patterns where a single message can activate multiple downstream executors simultaneously.

Advanced Email Processing Workflow
Building on the switch-case example, you'll create an enhanced email processing system that demonstrates sophisticated routing logic:

Spam emails → Single spam handler (like switch-case)
Legitimate emails → Always trigger email assistant + Conditionally trigger summarizer for long emails
Uncertain emails → Single uncertain handler (like switch-case)
Database persistence → Triggered for both short emails and summarized long emails
This pattern enables parallel processing pipelines that adapt to content characteristics.

Concepts Covered
Fan-Out Edges
Enhanced Data Models for Multi-Selection
Extend the data models to support email length analysis and summarization:

Python
class AnalysisResultAgent(BaseModel):
    """Enhanced structured output from email analysis agent."""

    spam_decision: Literal["NotSpam", "Spam", "Uncertain"]
    reason: str

class EmailResponse(BaseModel):
    """Response from email assistant."""

    response: str

class EmailSummaryModel(BaseModel):
    """Summary generated by email summary agent."""

    summary: str

@dataclass
class AnalysisResult:
    """Internal analysis result with email metadata for routing decisions."""

    spam_decision: str
    reason: str
    email_length: int  # Used for conditional routing
    email_summary: str  # Populated by summary agent
    email_id: str

@dataclass
class Email:
    """Email content stored in shared state."""

    email_id: str
    email_content: str

# Custom event data for database operations
class DatabaseEvent:
    """Custom event data for tracking database operations."""
    def __init__(self, message: str):
        self.message = message

    def __repr__(self) -> str:
        return f"DatabaseEvent({self.message})"
Selection Function: The Heart of Multi-Selection
The selection function determines which executors should receive each message:

Python
LONG_EMAIL_THRESHOLD = 100

def select_targets(analysis: AnalysisResult, target_ids: list[str]) -> list[str]:
    """Intelligent routing based on spam decision and email characteristics."""

    # Target order: [handle_spam, submit_to_email_assistant, summarize_email, handle_uncertain]
    handle_spam_id, submit_to_email_assistant_id, summarize_email_id, handle_uncertain_id = target_ids

    if analysis.spam_decision == "Spam":
        # Route only to spam handler
        return [handle_spam_id]

    elif analysis.spam_decision == "NotSpam":
        # Always route to email assistant
        targets = [submit_to_email_assistant_id]

        # Conditionally add summarizer for long emails
        if analysis.email_length > LONG_EMAIL_THRESHOLD:
            targets.append(summarize_email_id)

        return targets

    else:  # Uncertain
        # Route only to uncertain handler
        return [handle_uncertain_id]
Key Features of Selection Functions
Dynamic Target Selection: Returns a list of executor IDs to activate
Content-Aware Routing: Makes decisions based on message properties
Parallel Processing: Multiple targets can execute simultaneously
Conditional Logic: Complex branching based on multiple criteria
Multi-Selection Workflow Executors
Implement executors that handle the enhanced analysis and routing:

Python
EMAIL_STATE_PREFIX = "email:"
CURRENT_EMAIL_ID_KEY = "current_email_id"

@executor(id="store_email")
async def store_email(email_text: str, ctx: WorkflowContext[AgentExecutorRequest]) -> None:
    """Store email and initiate analysis."""

    new_email = Email(email_id=str(uuid4()), email_content=email_text)
    ctx.set_state(f"{EMAIL_STATE_PREFIX}{new_email.email_id}", new_email)
    ctx.set_state(CURRENT_EMAIL_ID_KEY, new_email.email_id)

    await ctx.send_message(
        AgentExecutorRequest(messages=[Message(Role.USER, text=new_email.email_content)], should_respond=True)
    )

@executor(id="to_analysis_result")
async def to_analysis_result(response: AgentExecutorResponse, ctx: WorkflowContext[AnalysisResult]) -> None:
    """Transform agent response into enriched analysis result."""

    parsed = AnalysisResultAgent.model_validate_json(response.agent_run_response.text)
    email_id: str = ctx.get_state(CURRENT_EMAIL_ID_KEY)
    email: Email = ctx.get_state(f"{EMAIL_STATE_PREFIX}{email_id}")

    # Create enriched analysis result with email length for routing decisions
    await ctx.send_message(
        AnalysisResult(
            spam_decision=parsed.spam_decision,
            reason=parsed.reason,
            email_length=len(email.email_content),  # Key for conditional routing
            email_summary="",
            email_id=email_id,
        )
    )

@executor(id="submit_to_email_assistant")
async def submit_to_email_assistant(analysis: AnalysisResult, ctx: WorkflowContext[AgentExecutorRequest]) -> None:
    """Handle legitimate emails by forwarding to email assistant."""

    if analysis.spam_decision != "NotSpam":
        raise RuntimeError("This executor should only handle NotSpam messages.")

    email: Email = ctx.get_state(f"{EMAIL_STATE_PREFIX}{analysis.email_id}")
    await ctx.send_message(
        AgentExecutorRequest(messages=[Message(Role.USER, text=email.email_content)], should_respond=True)
    )

@executor(id="finalize_and_send")
async def finalize_and_send(response: AgentExecutorResponse, ctx: WorkflowContext[Never, str]) -> None:
    """Final step for email assistant branch."""

    parsed = EmailResponse.model_validate_json(response.agent_run_response.text)
    await ctx.yield_output(f"Email sent: {parsed.response}")

@executor(id="summarize_email")
async def summarize_email(analysis: AnalysisResult, ctx: WorkflowContext[AgentExecutorRequest]) -> None:
    """Generate summary for long emails (parallel branch)."""

    # Only called for long NotSpam emails by selection function
    email: Email = ctx.get_state(f"{EMAIL_STATE_PREFIX}{analysis.email_id}")
    await ctx.send_message(
        AgentExecutorRequest(messages=[Message(Role.USER, text=email.email_content)], should_respond=True)
    )

@executor(id="merge_summary")
async def merge_summary(response: AgentExecutorResponse, ctx: WorkflowContext[AnalysisResult]) -> None:
    """Merge summary back into analysis result for database persistence."""

    summary = EmailSummaryModel.model_validate_json(response.agent_run_response.text)
    email_id: str = ctx.get_state(CURRENT_EMAIL_ID_KEY)
    email: Email = ctx.get_state(f"{EMAIL_STATE_PREFIX}{email_id}")

    # Create analysis result with summary for database storage
    await ctx.send_message(
        AnalysisResult(
            spam_decision="NotSpam",
            reason="",
            email_length=len(email.email_content),
            email_summary=summary.summary,  # Now includes summary
            email_id=email_id,
        )
    )

@executor(id="handle_spam")
async def handle_spam(analysis: AnalysisResult, ctx: WorkflowContext[Never, str]) -> None:
    """Handle spam emails (single target like switch-case)."""

    if analysis.spam_decision == "Spam":
        await ctx.yield_output(f"Email marked as spam: {analysis.reason}")
    else:
        raise RuntimeError("This executor should only handle Spam messages.")

@executor(id="handle_uncertain")
async def handle_uncertain(analysis: AnalysisResult, ctx: WorkflowContext[Never, str]) -> None:
    """Handle uncertain emails (single target like switch-case)."""

    if analysis.spam_decision == "Uncertain":
        email: Email | None = ctx.get_state(f"{EMAIL_STATE_PREFIX}{analysis.email_id}")
        await ctx.yield_output(
            f"Email marked as uncertain: {analysis.reason}. Email content: {getattr(email, 'email_content', '')}"
        )
    else:
        raise RuntimeError("This executor should only handle Uncertain messages.")

@executor(id="database_access")
async def database_access(analysis: AnalysisResult, ctx: WorkflowContext[Never, str]) -> None:
    """Simulate database persistence with custom events."""

    await asyncio.sleep(0.05)  # Simulate DB operation
    await ctx.add_event(WorkflowEvent("data", data=DatabaseEvent(f"Email {analysis.email_id} saved to database.")))
Enhanced AI Agents
Create agents for analysis, assistance, and summarization:

Python
async def main() -> None:
    chat_client = AzureOpenAIChatClient(credential=AzureCliCredential())

    # Enhanced analysis agent
    email_analysis_agent = AgentExecutor(
        chat_client.as_agent(
            instructions=(
                "You are a spam detection assistant that identifies spam emails. "
                "Always return JSON with fields 'spam_decision' (one of NotSpam, Spam, Uncertain) "
                "and 'reason' (string)."
            ),
            response_format=AnalysisResultAgent,
        ),
        id="email_analysis_agent",
    )

    # Email assistant (same as before)
    email_assistant_agent = AgentExecutor(
        chat_client.as_agent(
            instructions=(
                "You are an email assistant that helps users draft responses to emails with professionalism."
            ),
            response_format=EmailResponse,
        ),
        id="email_assistant_agent",
    )

    # New: Email summary agent for long emails
    email_summary_agent = AgentExecutor(
        chat_client.as_agent(
            instructions="You are an assistant that helps users summarize emails.",
            response_format=EmailSummaryModel,
        ),
        id="email_summary_agent",
    )
Build Multi-Selection Workflow
Construct the workflow with sophisticated routing and parallel processing:

Python
    workflow = (
        WorkflowBuilder(start_executor=store_email)
        .add_edge(store_email, email_analysis_agent)
        .add_edge(email_analysis_agent, to_analysis_result)

        # Multi-selection edge group: intelligent fan-out based on content
        .add_multi_selection_edge_group(
            to_analysis_result,
            [handle_spam, submit_to_email_assistant, summarize_email, handle_uncertain],
            selection_func=select_targets,
        )

        # Email assistant branch (always for NotSpam)
        .add_edge(submit_to_email_assistant, email_assistant_agent)
        .add_edge(email_assistant_agent, finalize_and_send)

        # Summary branch (only for long NotSpam emails)
        .add_edge(summarize_email, email_summary_agent)
        .add_edge(email_summary_agent, merge_summary)

        # Database persistence: conditional routing
        .add_edge(to_analysis_result, database_access,
                 condition=lambda r: r.email_length <= LONG_EMAIL_THRESHOLD)  # Short emails
        .add_edge(merge_summary, database_access)  # Long emails with summary

        .build()
    )
Execution with Event Streaming
Run the workflow and observe parallel execution through custom events:

Python
    # Use a moderately long email to trigger both assistant and summarizer
    email = """
    Hello team, here are the updates for this week:

    1. Project Alpha is on track and we should have the first milestone completed by Friday.
    2. The client presentation has been scheduled for next Tuesday at 2 PM.
    3. Please review the Q4 budget allocation and provide feedback by Wednesday.

    Let me know if you have any questions or concerns.

    Best regards,
    Alex
    """

    # Stream events to see parallel execution
    async for event in workflow.run_stream(email):
        if isinstance(event.data, DatabaseEvent):
            print(f"Database: {event}")
        elif event.type == "output":
            print(f"Output: {event.data}")
Multi-Selection vs. Switch-Case Comparison
Switch-Case Pattern (Previous):

Python
# One input → exactly one output
.add_switch_case_edge_group(
    source,
    [
        Case(condition=lambda x: x.result == "A", target=handler_a),
        Case(condition=lambda x: x.result == "B", target=handler_b),
        Default(target=handler_c),
    ],
)
Multi-Selection Pattern:

Python
# One input → one or more outputs (dynamic fan-out)
.add_multi_selection_edge_group(
    source,
    [handler_a, handler_b, handler_c, handler_d],
    selection_func=intelligent_router,  # Returns list of target IDs
)
C# Multi-Selection Benefits
Parallel Processing: Multiple branches can execute simultaneously
Conditional Fan-out: Number of targets varies based on content
Content-Aware Routing: Decisions based on message properties, not just type
Efficient Resource Usage: Only necessary branches are activated
Complex Business Logic: Supports sophisticated routing scenarios
C# Real-World Applications
Email Systems: Route to reply assistant + archive + analytics (conditionally)
Content Processing: Trigger transcription + translation + analysis (based on content type)
Order Processing: Route to fulfillment + billing + notifications (based on order properties)
Data Pipelines: Trigger different analytics flows based on data characteristics



## Handle Requests and Responses in Workflows
Choose a programming language
This tutorial demonstrates how to handle requests and responses in workflows using Agent Framework Workflows. You'll learn how to create interactive workflows that can pause execution to request input from external sources (like humans or other systems) and then resume once a response is provided.

Concepts Covered
Requests and Responses
What You'll Build
You'll create an interactive number guessing game workflow that demonstrates request-response patterns:

An AI agent that makes intelligent guesses
Executors that can directly send requests using the request_info API
A turn manager that coordinates between the agent and human interactions using @response_handler
Interactive console input/output for real-time feedback
Prerequisites
Python 3.10 or later
Azure OpenAI deployment configured
Azure CLI authentication configured (az login)
Basic understanding of Python async programming
Key Concepts
Requests-and-Responses Capabilities
Executors have built-in requests-and-responses capabilities that enable human-in-the-loop interactions:

Call ctx.request_info(request_data=request_data, response_type=response_type) to send requests
Use the @response_handler decorator to handle responses
Define custom request/response types without inheritance requirements
Request-Response Flow
Executors can send requests directly using ctx.request_info() and handle responses using the @response_handler decorator:

Executor calls ctx.request_info(request_data=request_data, response_type=response_type)
Workflow emits a WorkflowEvent with type="request_info" containing the request data
External system (human, API, etc.) processes the request
Response is sent back via send_responses_streaming()
Workflow resumes and delivers the response to the executor's @response_handler method
Setting Up the Environment
First, install the required packages:

Bash
pip install agent-framework-core --pre
pip install azure-identity
Define Request and Response Models
Start by defining the data structures for request-response communication:

Python
import asyncio
from dataclasses import dataclass
from pydantic import BaseModel

from agent_framework import (
    AgentExecutor,
    AgentExecutorRequest,
    AgentExecutorResponse,
    Message,
    Executor,
    Role,
    WorkflowBuilder,
    WorkflowContext,
    WorkflowRunState,
    handler,
    response_handler,
)
from agent_framework.azure import AzureOpenAIChatClient
from azure.identity import AzureCliCredential

@dataclass
class HumanFeedbackRequest:
    """Request message for human feedback in the guessing game."""
    prompt: str = ""
    guess: int | None = None

class GuessOutput(BaseModel):
    """Structured output from the AI agent with response_format enforcement."""
    guess: int
The HumanFeedbackRequest is a simple dataclass for structured request payloads:

Strong typing for request payloads
Forward-compatible validation
Clear correlation semantics with responses
Contextual fields (like the previous guess) for rich UI prompts
Create the Turn Manager
The turn manager coordinates the flow between the AI agent and human:

Python
class TurnManager(Executor):
    """Coordinates turns between the AI agent and human player.

    Responsibilities:
    - Start the game by requesting the agent's first guess
    - Process agent responses and request human feedback
    - Handle human feedback and continue the game or finish
    """

    def __init__(self, id: str | None = None):
        super().__init__(id=id or "turn_manager")

    @handler
    async def start(self, _: str, ctx: WorkflowContext[AgentExecutorRequest]) -> None:
        """Start the game by asking the agent for an initial guess."""
        user = Message(Role.USER, text="Start by making your first guess.")
        await ctx.send_message(AgentExecutorRequest(messages=[user], should_respond=True))

    @handler
    async def on_agent_response(
        self,
        result: AgentExecutorResponse,
        ctx: WorkflowContext,
    ) -> None:
        """Handle the agent's guess and request human guidance."""
        # Parse structured model output (defensive default if agent didn't reply)
        text = result.agent_run_response.text or ""
        last_guess = GuessOutput.model_validate_json(text).guess if text else None

        # Craft a clear human prompt that defines higher/lower relative to agent's guess
        prompt = (
            f"The agent guessed: {last_guess if last_guess is not None else text}. "
            "Type one of: higher (your number is higher than this guess), "
            "lower (your number is lower than this guess), correct, or exit."
        )
        # Send a request using the request_info API
        await ctx.request_info(
            request_data=HumanFeedbackRequest(prompt=prompt, guess=last_guess),
            response_type=str
        )

    @response_handler
    async def on_human_feedback(
        self,
        original_request: HumanFeedbackRequest,
        feedback: str,
        ctx: WorkflowContext[AgentExecutorRequest, str],
    ) -> None:
        """Continue the game or finish based on human feedback."""
        reply = feedback.strip().lower()
        # Use the correlated request's guess to avoid extra state reads
        last_guess = original_request.guess

        if reply == "correct":
            await ctx.yield_output(f"Guessed correctly: {last_guess}")
            return

        # Provide feedback to the agent for the next guess
        user_msg = Message(
            Role.USER,
            text=f'Feedback: {reply}. Return ONLY a JSON object matching the schema {{"guess": <int 1..10>}}.',
        )
        await ctx.send_message(AgentExecutorRequest(messages=[user_msg], should_respond=True))
Build the Workflow
Create the main workflow that connects all components:

Python
async def main() -> None:
    # Create the chat agent with structured output enforcement
    chat_client = AzureOpenAIChatClient(credential=AzureCliCredential())
    agent = chat_client.as_agent(
        instructions=(
            "You guess a number between 1 and 10. "
            "If the user says 'higher' or 'lower', adjust your next guess. "
            'You MUST return ONLY a JSON object exactly matching this schema: {"guess": <integer 1..10>}. '
            "No explanations or additional text."
        ),
        response_format=GuessOutput,
    )

    # Create workflow components
    turn_manager = TurnManager(id="turn_manager")
    agent_exec = AgentExecutor(agent=agent, id="agent")

    # Build the workflow graph
    workflow = (
        WorkflowBuilder(start_executor=turn_manager)
        .add_edge(turn_manager, agent_exec)  # Ask agent to make/adjust a guess
        .add_edge(agent_exec, turn_manager)  # Agent's response goes back to coordinator
        .build()
    )

    # Execute the interactive workflow
    await run_interactive_workflow(workflow)

async def run_interactive_workflow(workflow):
    """Run the workflow with human-in-the-loop interaction."""
    pending_responses: dict[str, str] | None = None
    completed = False
    workflow_output: str | None = None

    print("🎯 Number Guessing Game")
    print("Think of a number between 1 and 10, and I'll try to guess it!")
    print("-" * 50)

    while not completed:
        # First iteration uses run_stream("start")
        # Subsequent iterations use send_responses_streaming with pending responses
        stream = (
            workflow.send_responses_streaming(pending_responses)
            if pending_responses
            else workflow.run_stream("start")
        )

        # Collect events for this turn
        events = [event async for event in stream]
        pending_responses = None

        # Process events to collect requests and detect completion
        requests: list[tuple[str, str]] = []  # (request_id, prompt)
        for event in events:
            if event.type == "request_info" and isinstance(event.data, HumanFeedbackRequest):
                # request_info event for our HumanFeedbackRequest
                requests.append((event.request_id, event.data.prompt))
            elif event.type == "output":
                # Capture workflow output when yielded
                workflow_output = str(event.data)
                completed = True

        # Check workflow status
        pending_status = any(
            e.type == "status" and e.state == WorkflowRunState.IN_PROGRESS_PENDING_REQUESTS
            for e in events
        )
        idle_with_requests = any(
            e.type == "status" and e.state == WorkflowRunState.IDLE_WITH_PENDING_REQUESTS
            for e in events
        )

        if pending_status:
            print("🔄 State: IN_PROGRESS_PENDING_REQUESTS (requests outstanding)")
        if idle_with_requests:
            print("⏸️  State: IDLE_WITH_PENDING_REQUESTS (awaiting human input)")

        # Handle human requests if any
        if requests and not completed:
            responses: dict[str, str] = {}
            for req_id, prompt in requests:
                print(f"\n🤖 {prompt}")
                answer = input("👤 Enter higher/lower/correct/exit: ").lower()

                if answer == "exit":
                    print("👋 Exiting...")
                    return
                responses[req_id] = answer
            pending_responses = responses

    # Show final result
    print(f"\n🎉 {workflow_output}")


## Checkpointing and Resuming Workflows
Choose a programming language
Checkpointing allows workflows to save their state at specific points and resume execution later, even after process restarts. This is crucial for long-running workflows, error recovery, and human-in-the-loop scenarios.

Concepts Covered
Checkpoints
Key Components
FileCheckpointStorage
The FileCheckpointStorage class provides persistent checkpoint storage using JSON files:

Python
from agent_framework import FileCheckpointStorage
from pathlib import Path

# Initialize checkpoint storage
checkpoint_storage = FileCheckpointStorage(storage_path="./checkpoints")
Enabling Checkpointing
Enable checkpointing when building your workflow:

Python
from agent_framework import WorkflowBuilder

workflow = (
    WorkflowBuilder(max_iterations=5, start_executor=executor1, checkpoint_storage=checkpoint_storage)
    .add_edge(executor1, executor2)
    .build()
)
State Persistence
Executor State
Executors can persist local state that survives checkpoints:

Python
from agent_framework import Executor, WorkflowContext, handler

class WorkerExecutor(Executor):
    """Processes numbers to compute their factor pairs and manages executor state for checkpointing."""

    def __init__(self, id: str) -> None:
        super().__init__(id=id)
        self._composite_number_pairs: dict[int, list[tuple[int, int]]] = {}

    @handler
    async def compute(
        self,
        task: ComputeTask,
        ctx: WorkflowContext[ComputeTask, dict[int, list[tuple[int, int]]]],
    ) -> None:
        """Process the next number in the task, computing its factor pairs."""
        next_number = task.remaining_numbers.pop(0)

        print(f"WorkerExecutor: Computing factor pairs for {next_number}")
        pairs: list[tuple[int, int]] = []
        for i in range(1, next_number):
            if next_number % i == 0:
                pairs.append((i, next_number // i))
        self._composite_number_pairs[next_number] = pairs

        if not task.remaining_numbers:
            # All numbers processed - output the results
            await ctx.yield_output(self._composite_number_pairs)
        else:
            # More numbers to process - continue with remaining task
            await ctx.send_message(task)

    @override
    async def on_checkpoint_save(self) -> dict[str, Any]:
        """Save the executor's internal state for checkpointing."""
        return {"composite_number_pairs": self._composite_number_pairs}

    @override
    async def on_checkpoint_restore(self, state: dict[str, Any]) -> None:
        """Restore the executor's internal state from a checkpoint."""
        self._composite_number_pairs = state.get("composite_number_pairs", {})
Working with Checkpoints
Listing Checkpoints
Retrieve and inspect available checkpoints:

Python
# List all checkpoints
all_checkpoints = await checkpoint_storage.list_checkpoints()

# List checkpoints for a specific workflow
workflow_checkpoints = await checkpoint_storage.list_checkpoints(workflow_id="my-workflow")

# Sort by creation time
sorted_checkpoints = sorted(all_checkpoints, key=lambda cp: cp.timestamp)
Resuming from Checkpoints
Streaming Resume
Resume execution and stream events in real-time:

Python
# Resume from a specific checkpoint
async for event in workflow.run_stream(
    checkpoint_id="checkpoint-id",
    checkpoint_storage=checkpoint_storage
):
    print(f"Resumed Event: {event}")

    if event.type == "output":
        print(f"Final Result: {event.data}")
        break
Non-Streaming Resume
Resume and get all results at once:

Python
# Resume and wait for completion
result = await workflow.run(
    checkpoint_id="checkpoint-id",
    checkpoint_storage=checkpoint_storage
)

# Access final outputs
outputs = result.get_outputs()
print(f"Final outputs: {outputs}")
Resume with Pending Requests
When resuming from a checkpoint that contains pending requests, the workflow will re-emit those request events, allowing you to capture and respond to them:

Python
request_info_events = []
# Resume from checkpoint - pending requests will be re-emitted
async for event in workflow.run_stream(
    checkpoint_id="checkpoint-id",
    checkpoint_storage=checkpoint_storage
):
    if event.type == "request_info":
        # Capture re-emitted pending requests
        print(f"Pending request re-emitted: {event.request_id}")
        request_info_events.append(event)

# Handle the request and provide response
# If responses are already provided, no need to handle them again
responses = {}
for event in request_info_events:
    response = handle_request(event.data)
    responses[event.request_id] = response

# Send response back to workflow
async for event in workflow.send_responses_streaming(responses):
    if event.type == "output":
        print(f"Workflow completed: {event.data}")
If resuming from a checkpoint with pending requests that have already been responded to, you still need to call run_stream() to continue the workflow followed by send_responses_streaming() with the pre-supplied responses.

Interactive Checkpoint Selection
Build user-friendly checkpoint selection:

Python
async def select_and_resume_checkpoint(workflow, storage):
    # Get available checkpoints
    checkpoints = await storage.list_checkpoints()
    if not checkpoints:
        print("No checkpoints available")
        return

    # Sort and display options
    sorted_cps = sorted(checkpoints, key=lambda cp: cp.timestamp)
    print("Available checkpoints:")
    for i, cp in enumerate(sorted_cps):
        summary = get_checkpoint_summary(cp)
        print(f"[{i}] {summary.checkpoint_id[:8]}... iter={summary.iteration_count}")

    # Get user selection
    try:
        idx = int(input("Enter checkpoint index: "))
        selected = sorted_cps[idx]

        # Resume from selected checkpoint
        print(f"Resuming from checkpoint: {selected.checkpoint_id}")
        async for event in workflow.run_stream(
            selected.checkpoint_id,
            checkpoint_storage=storage
        ):
            print(f"Event: {event}")

    except (ValueError, IndexError):
        print("Invalid selection")
Complete Example Pattern
Here's a typical checkpointing workflow pattern:

Python
import asyncio
from pathlib import Path

from agent_framework import (
    FileCheckpointStorage,
    WorkflowBuilder,
    get_checkpoint_summary,
)

async def main():
    # Setup checkpoint storage
    checkpoint_dir = Path("./checkpoints")
    checkpoint_dir.mkdir(exist_ok=True)
    storage = FileCheckpointStorage(checkpoint_dir)

    # Build workflow with checkpointing
    workflow = (
        WorkflowBuilder(start_executor=executor1, checkpoint_storage=storage)
        .add_edge(executor1, executor2)
        .build()
    )

    # Initial run
    print("Running workflow...")
    async for event in workflow.run_stream("input data"):
        print(f"Event: {event}")

    # List and inspect checkpoints
    checkpoints = await storage.list_checkpoints()
    for cp in sorted(checkpoints, key=lambda c: c.timestamp):
        summary = get_checkpoint_summary(cp)
        print(f"Checkpoint: {summary.checkpoint_id[:8]}... iter={summary.iteration_count}")

    # Resume from a checkpoint
    if checkpoints:
        latest = max(checkpoints, key=lambda cp: cp.timestamp)
        print(f"Resuming from: {latest.checkpoint_id}")

        async for event in workflow.run_stream(latest.checkpoint_id):
            print(f"Resumed: {event}")

if __name__ == "__main__":
    asyncio.run(main())
Key Benefits
Fault Tolerance: Workflows can recover from failures by resuming from the last checkpoint
Long-Running Processes: Break long workflows into manageable segments with checkpoint boundaries
Human-in-the-Loop: Pause for human input and resume later - pending requests are re-emitted upon resume
Debugging: Inspect workflow state at specific points and resume execution for testing
Resource Management: Stop and restart workflows based on resource availability