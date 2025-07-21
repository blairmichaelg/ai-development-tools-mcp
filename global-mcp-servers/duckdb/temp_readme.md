# mcp-server-duckdb

This is a Model Context Protocol (MCP) server implementation for DuckDB.

## Features

- **DuckDB Integration**: Seamlessly interact with DuckDB databases.
- **SQL Query Execution**: Execute SQL queries directly through MCP tools.
- **Data Retrieval**: Retrieve query results in various formats.
- **In-memory and Persistent Databases**: Support for both in-memory and persistent DuckDB databases.

## Installation

```bash
pip install mcp-server-duckdb
```

## Usage

```python
from mcp_server_duckdb import DuckDBServer

server = DuckDBServer()
server.run()
```

## Tools

- `execute_sql(query: str)`: Executes a SQL query and returns the results.
- `load_csv(path: str, table_name: str)`: Loads a CSV file into a DuckDB table.

## Contributing

Contributions are welcome! Please see the [CONTRIBUTING.md](CONTRIBUTING.md) for more details.
