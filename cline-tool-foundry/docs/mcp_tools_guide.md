# Model Context Protocol (MCP) Tools Guide

This document provides a comprehensive guide to Model Context Protocol (MCP) Tools, their definition, usage, and best practices, based on the official MCP specification and FastMCP documentation.

## Overview of Tools

Tools are a core primitive in MCP that enable servers to expose executable functionality to clients. Through tools, Large Language Models (LLMs) can interact with external systems, perform computations, and take actions in the real world.

Key aspects of tools:
*   **Discovery**: Clients can obtain a list of available tools by sending a `tools/list` request.
*   **Invocation**: Tools are called using the `tools/call` request, where servers perform the requested operation and return results.
*   **Flexibility**: Tools can range from simple calculations to complex API interactions.

Tools are designed to be **model-controlled**, meaning that tools are exposed from servers to clients with the intention of the AI model being able to automatically invoke them (with a human in the loop to grant approval).

## Tool Definition Structure

Each tool is defined with the following structure (from `docs/mcp_specification.md` and `docs/fastmcp_guide.md`):

```typescript
{
  name: string;          // Unique identifier for the tool
  description?: string;  // Human-readable description
  inputSchema: {         // JSON Schema for the tool's parameters
    type: "object",
    properties: { ... }  // Tool-specific parameters
  },
  annotations?: {        // Optional hints about tool behavior
    title?: string;      // Human-readable title for the tool
    readOnlyHint?: boolean;    // If true, the tool does not modify its environment
    destructiveHint?: boolean; // If true, the tool may perform destructive updates
    idempotentHint?: boolean;  // If true, repeated calls with same args have no additional effect
    openWorldHint?: boolean;   // If true, tool interacts with external entities
  }
}
```

In Python, using FastMCP, tools are typically defined by decorating a function:

```python
from fastmcp import FastMCP
mcp = FastMCP("My MCP Server")

@mcp.tool
def greet(name: str) -> str:
    """Greet a user by name."""
    return f"Hello, {name}!"

# Example with annotations
@mcp.tool(
    annotations={
        "title": "Calculate Sum",
        "readOnlyHint": True,
        "openWorldHint": False
    }
)
async def calculate_sum(a: float, b: float) -> str:
    """Add two numbers together.

    Args:
        a: First number to add
        b: Second number to add
    """
    result = a + b
    return str(result)
```

## Protocol Messages for Tools

### Listing Tools (`tools/list`)

Clients send a `tools/list` request to discover available tools. This operation supports pagination.

**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/list",
  "params": {
    "cursor": "optional-cursor-value"
  }
}
```

**Response Example:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "tools": [
      {
        "name": "get_weather",
        "title": "Weather Information Provider",
        "description": "Get current weather information for a location",
        "inputSchema": {
          "type": "object",
          "properties": {
            "location": {
              "type": "string",
              "description": "City name or zip code"
            }
          },
          "required": ["location"]
        }
      }
    ],
    "nextCursor": "next-page-cursor"
  }
}
```

### Calling Tools (`tools/call`)

Clients invoke a tool by sending a `tools/call` request.

**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "get_weather",
    "arguments": {
      "location": "New York"
    }
  }
}
```

**Response Example:**
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "Current weather in New York:\nTemperature: 72°F\nConditions: Partly cloudy"
      }
    ],
    "isError": false
  }
}
```

### Tool Result Types

Tool results can contain structured or unstructured content.

**Unstructured content** is returned in the `content` field and can include:
*   **Text Content**: Plain text messages.
    ```json
    { "type": "text", "text": "Tool result text" }
    ```
*   **Image Content**: Base64-encoded image data with MIME type.
    ```json
    { "type": "image", "data": "base64-encoded-data", "mimeType": "image/png" }
    ```
*   **Audio Content**: Base64-encoded audio data with MIME type.
    ```json
    { "type": "audio", "data": "base64-encoded-audio-data", "mimeType": "audio/wav" }
    ```
*   **Resource Links**: Links to MCP Resources.
    ```json
    { "type": "resource_link", "uri": "file:///project/src/main.rs", "name": "main.rs", "description": "Primary application entry point", "mimeType": "text/x-rust" }
    ```
*   **Embedded Resources**: Full MCP Resources embedded directly in the result.
    ```json
    { "type": "resource", "resource": { "uri": "file:///project/src/main.rs", "title": "Project Rust Main File", "mimeType": "text/x-rust", "text": "fn main() {\n    println!(\"Hello world!\");\n}" } }
    ```

**Structured content** is returned as a JSON object in the `structuredContent` field, typically validated against an `outputSchema` defined in the tool.

### List Changed Notification (`notifications/tools/list_changed`)

Servers can notify clients when the list of available tools changes.

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/tools/list_changed"
}
```

## Error Handling for Tools

Tools use two error reporting mechanisms:

1.  **Protocol Errors**: Standard JSON-RPC errors for issues like unknown tools, invalid arguments, or server errors.
    *   Example: `{"jsonrpc": "2.0", "id": 3, "error": {"code": -32602, "message": "Unknown tool: invalid_tool_name"}}`
2.  **Tool Execution Errors**: Reported in tool results with `isError: true`. This allows the LLM to see and potentially handle the error.
    *   Example: `{"jsonrpc": "2.0", "id": 4, "result": {"content": [{"type": "text", "text": "Failed to fetch weather data: API rate limit exceeded"}], "isError": true}}`

## Best Practices for Tools

*   **Provide clear, descriptive names and descriptions.**
*   **Use detailed JSON Schema definitions for parameters.**
*   **Include examples in tool descriptions** to demonstrate how the model should use them.
*   **Implement proper error handling and validation.**
*   **Use progress reporting** for long operations.
*   **Keep tool operations focused and atomic.**
*   **Document expected return value structures.**
*   **Implement proper timeouts.**
*   **Consider rate limiting** for resource-intensive operations.
*   **Log tool usage** for debugging and monitoring.
*   **Be accurate about tool annotations** (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`).

## Security Considerations for Tools

*   **Input validation**: Validate all parameters against the schema, sanitize file paths and system commands, prevent command injection.
*   **Access control**: Implement authentication and authorization where needed, audit tool usage, rate limit requests.
*   **Error handling**: Don't expose internal errors to clients, log security-relevant errors, handle timeouts appropriately, clean up resources after errors.
*   **User Confirmation**: Clients **SHOULD** prompt for user confirmation on sensitive operations and show tool inputs to the user before calling the server.
