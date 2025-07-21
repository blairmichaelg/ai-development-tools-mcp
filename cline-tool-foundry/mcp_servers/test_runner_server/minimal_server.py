from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    name="minimal-server",
    version="1.0.0",
    description="A minimal server for testing.",
)


@mcp.tool()
def hello() -> str:
    return "Hello, world!"


if __name__ == "__main__":
    mcp.run(transport="stdio")
