import argparse
import json
import subprocess
import os
import asyncio

def load_mcp_settings(settings_path):
    """Loads the MCP server settings from a JSON file."""
    with open(settings_path, 'r') as f:
        return json.load(f)

async def main():
    parser = argparse.ArgumentParser(description="Cline Tool Foundry MCP Client")
    parser.add_argument("server_name", help="Name of the MCP server to connect to (e.g., critique-refine-server)")
    parser.add_argument("command", help="Command to send to the MCP server (e.g., run_critique_refine_loop)")
    parser.add_argument("--args", nargs=argparse.REMAINDER, default=[],
                        help="Arguments for the command in key=value format (e.g., file=test.py)")

    args = parser.parse_args()

    settings_path = os.path.join(os.path.dirname(__file__), "cline_mcp_settings.json")
    mcp_settings = load_mcp_settings(settings_path)

    server_config = mcp_settings["mcpServers"].get(args.server_name)

    if not server_config:
        print(f"Error: Server '{args.server_name}' not found in settings.")
        return

    print(f"Parsed arguments: {args}")
    print(f"Loaded server configuration for {args.server_name}: {server_config}")

    print(f"Connecting to {args.server_name}...")

    # Construct the command to run the server
    command_parts = [server_config["command"]] + server_config["args"]

    # Set up environment variables
    env = os.environ.copy()
    if "env" in server_config:
        env.update(server_config["env"])
    if "GEMINI_API_KEY" in os.environ:
        env["GEMINI_API_KEY"] = os.environ["GEMINI_API_KEY"]

    # Set the current working directory for the subprocess
    cwd = server_config.get("cwd", os.path.dirname(__file__))

    process = None # Initialize process to None
    try:
        # Start the MCP server as a subprocess
        # Use asyncio.create_subprocess_exec for asynchronous communication
        process = await asyncio.create_subprocess_exec(
            *command_parts,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=cwd,
            env=env
        )

        if not process or not process.stdin or not process.stdout:
            print("Error: Failed to create subprocess.")
            return
        
        # 1. Send Initialize Request
        initialize_request = {
            "jsonrpc": "2.0",
            "method": "initialize",
            "params": {
                "protocolVersion": "1.0",
                "clientInfo": {"name": "Cline Tool Foundry Client", "version": "0.1.0"},
                "capabilities": {}
            },
            "id": 0
        }
        print(f"Sending initialize request: {json.dumps(initialize_request)}")
        process.stdin.write((json.dumps(initialize_request) + '\n').encode())
        await process.stdin.drain()

        # 2. Read Initialize Response
        while True:
            response_line = await process.stdout.readline()
            if not response_line:
                print("Server closed stdout before sending initialize response.")
                break
            try:
                response = json.loads(response_line.decode())
                if response.get("id") == 0:
                    print(f"Received initialize response: {response_line.decode().strip()}")
                    break
            except json.JSONDecodeError:
                print(f"Non-JSON output from server: {response_line.decode().strip()}")

        # 3. Send Initialized Notification
        initialized_notification = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
            "params": {}
        }
        print(f"Sending initialized notification: {json.dumps(initialized_notification)}")
        process.stdin.write((json.dumps(initialized_notification) + '\n').encode())
        await process.stdin.drain()

        # 4. Send Tools/Call Request
        tool_call_request = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": args.command,
                "arguments": {
                    "content_to_improve": "This is some dummy content to improve.",
                    "strategy_name": "default",
                    "custom_roles": []
                }
            },
            "id": 1
        }
        print(f"Sending tool call request: {json.dumps(tool_call_request)}")
        process.stdin.write((json.dumps(tool_call_request) + '\n').encode())
        await process.stdin.drain()

        # 5. Read Tool Response
        while True:
            response_line = await process.stdout.readline()
            if not response_line:
                print("Server closed stdout before sending tool response.")
                break
            try:
                response = json.loads(response_line.decode())
                if response.get("id") == 1:
                    print(f"Received tool response: {response_line.decode().strip()}")
                    break
            except json.JSONDecodeError:
                print(f"Non-JSON output from server: {response_line.decode().strip()}")

    except FileNotFoundError:
        print(f"Error: Command '{command_parts[0]}' not found. Ensure Python and fastmcp are in your PATH or specified correctly.")
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        if process and process.returncode is None: # Check if process is still running
            process.terminate()
            await process.wait() # Await process termination

if __name__ == "__main__":
    asyncio.run(main())
