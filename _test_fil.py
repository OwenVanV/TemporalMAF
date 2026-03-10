"""Verify FunctionInvocationLayer inheritance pattern will work."""
import asyncio
from agent_framework._tools import FunctionInvocationLayer
from agent_framework import FunctionTool, Message, ChatResponse

# Create a minimal test: FunctionInvocationLayer wraps a class that provides get_response.
# It calls super().get_response() for the raw LLM call and handles tools in a loop.

class MockRawClient:
    """Simulates the raw LLM call (what our activity dispatch will be)."""
    
    call_count = 0
    
    async def get_response(self, messages, *, stream=False, options=None, **kwargs):
        self.call_count += 1
        print(f"  Raw LLM call #{self.call_count}: {len(messages)} messages, tools={bool(options and options.get('tools'))}")
        
        # First call: return a tool call
        if self.call_count == 1:
            from agent_framework import Content
            tool_call_msg = Message(
                role="assistant",
                contents=[
                    Content.from_function_call(name="get_weather", arguments='{"city": "Amsterdam"}', call_id="call_1")
                ]
            )
            return ChatResponse(messages=[tool_call_msg])
        else:
            # Second call: return final response (after tool result was added)
            return ChatResponse(messages=[Message(role="assistant", text="It's sunny and 22C in Amsterdam!")])

class TestClient(FunctionInvocationLayer, MockRawClient):
    """FunctionInvocationLayer wrapping the raw client."""
    pass

async def main():
    # Create a tool
    def get_weather(city: str) -> str:
        """Get the weather for a city."""
        print(f"  [TOOL CALLED] get_weather(city='{city}')")
        return f"Sunny, 22C in {city}"
    
    tool = FunctionTool(name="get_weather", description="Get weather", func=get_weather)
    
    client = TestClient()
    
    # Call get_response with tools — the FunctionInvocationLayer should:
    # 1. Call super().get_response() (raw LLM call)
    # 2. See tool_calls in response
    # 3. Execute the tool function
    # 4. Call super().get_response() again with tool result
    # 5. Return final response
    messages = [Message(role="user", text="What's the weather in Amsterdam?")]
    options = {"tools": [tool]}
    
    print("Calling FunctionInvocationLayer.get_response()...")
    response = await client.get_response(messages, options=options)
    print(f"\nFinal response: {response.text}")
    print(f"Raw LLM calls made: {client.call_count}")

asyncio.run(main())
