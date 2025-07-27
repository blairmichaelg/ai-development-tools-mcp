import asyncio
from fastmcp import Client

async def main():
    sequential_thinking_server_url = "http://127.0.0.1:8002/mcp"
    
    try:
        client = Client(sequential_thinking_server_url)
        async with client as mcp_client:
            print("--- Fifth Brainstorming Thought (Strategies with Role Combinations) ---")
            response = await mcp_client.call_tool(
                "sequentialthinking",
                {
                    "thought": "Developing strategies with role combinations: 'Red-Teaming' (Critique Agent + Solution Generator to find flaws), 'Iterative Refinement' (Solution Generator + Refinement Agent for continuous improvement), 'Problem Decomposition' (Problem Identifier + Solution Generator for breaking down complex problems).",
                    "nextThoughtNeeded": False, # This thought completes the current brainstorming cycle
                    "thoughtNumber": 5,
                    "totalThoughts": 5
                }
            )
            print(response.content)

    except Exception as e:
        print(f"Error during brainstorming: {e}")

if __name__ == "__main__":
    asyncio.run(main())
