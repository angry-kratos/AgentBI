import agentbi
import openai
import json
import time

# Configure OpenAI client to hit the local Ollama instance
# Assuming Ollama is running on the default port 11434 and supports the OpenAI compatible API
client = openai.OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama" 
)

MODEL = "qwen3.5:4b"

@agentbi.tool(name="get_weather")
def get_weather_tool(location: str):
    """A mock tool that returns the weather."""
    print(f"[TOOL EXECUTION] get_weather_tool called for: {location}")
    time.sleep(0.5)
    return {"temperature": 22, "condition": "Sunny", "location": location}

@agentbi.tool(name="calculator")
def calculator_tool(expression: str):
    """A mock tool that evaluates a math expression."""
    print(f"[TOOL EXECUTION] calculator_tool called for: {expression}")
    time.sleep(0.5)
    try:
        # DO NOT DO THIS IN PRODUCTION - eval is dangerous
        result = eval(expression)
        return {"result": result, "expression": expression}
    except Exception as e:
        return {"error": str(e)}

TOOLS = {
    "get_weather": get_weather_tool,
    "calculator": calculator_tool
}

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the current weather for a specific location",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "The city and state, e.g. San Francisco, CA",
                    }
                },
                "required": ["location"],
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Evaluates a mathematical expression and returns the result.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "The math expression, e.g. '2 + 2 * 4'",
                    }
                },
                "required": ["expression"],
            },
        }
    }
]


@agentbi.workflow(name="ToolUsingAgentWorkflow")
def run_agent(user_query: str):
    print(f"--- Starting Agent Run for query: '{user_query}' ---")
    messages = [
        {"role": "system", "content": "You are a helpful assistant with access to tools. Use tools if necessary."},
        {"role": "user", "content": user_query}
    ]
    
    # Simple agent loop (max 5 iterations to prevent infinite loops)
    for step in range(5):
        print(f"\n[AGENT STEP {step+1}] Calling LLM...")
        
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto"
        )
        
        response_msg = response.choices[0].message
        
        if response_msg.tool_calls:
            messages.append(response_msg)
            
            for tool_call in response_msg.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)
                print(f"[AGENT] Received Tool Call request: {func_name}({func_args})")
                
                # Execute tool
                if func_name in TOOLS:
                    result = TOOLS[func_name](**func_args)
                else:
                    result = {"error": "Tool not found"}
                
                # Add tool response to messages
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": func_name,
                    "content": json.dumps(result)
                })
        else:
            print(f"[AGENT FINAL RESPONSE] {response_msg.content}")
            return response_msg.content
            
    print("[AGENT ERROR] Reached max loop iterations without final answer.")
    return "Error: Max iterations reached."

if __name__ == "__main__":
    agentbi.init(project_name="test-agent", register=False, auto_instrument=True)
    try:
        run_agent("What is the weather in Paris, and what is 123 * 45?")
    finally:
        agentbi.shutdown()
