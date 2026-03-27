# Qdrant MCP Server (FastMCP)

This MCP (Model Context Protocol) server provides tools for querying the Qdrant vector database at **http://10.2.234.43:6333**. Built with **FastMCP** for simplified development and automatic schema generation.

## Features

The server exposes 5 tools for semantic code search:

1. **query_collection** - Query a specific collection for similar documents
2. **list_all_collections** - List all available collections in Qdrant
3. **get_collection_info** - Get information about a specific collection
4. **search_multiple_collections** - Search across multiple collections simultaneously
5. **check_qdrant_connection** - Check if Qdrant database connection is alive

## Installation

1. Install FastMCP and uvicorn:
```bash
pip install fastmcp uvicorn
```

2. Make sure all dependencies are installed:
```bash
pip install -r ../RagBuilder/requirements.txt
```

## Running the Server

### HTTP Mode (Port 9090)
```bash
python MCPServer.py
```

The server will start on HTTP port 9090 and be accessible at:
- Local: http://localhost:9090
- Network: http://your-ip:9090

FastMCP uses uvicorn to run as an HTTP/ASGI server with SSE (Server-Sent Events) transport.

### As an MCP Server
The server is designed to run as an MCP server using stdio transport. Configure it in your MCP client (like Claude Desktop or GitHub Copilot) by adding it to the configuration file.

## Configuration

The server connects directly to Qdrant using configuration from `RagBuilder/config.py`:

```python
DEFAULT_VECTORDB_CONFIG = {
    'host': '10.2.234.43',      # Qdrant server host
    'port': 6333,                # Qdrant default port
    'embedding_model': 'nomic-embed-text',
    'embedding_url': 'http://localhost:11434/api/embeddings',
    'vector_size': 768
}
```

**Connection**: The server creates a direct QdrantClient connection to `http://10.2.234.43:6333`

## Example Usage

### Querying a Collection

```python
{
    "collection_name": "tsunami_myproject",
    "query_text": "database connection code",
    "n_results": 5,
    "metadata_filter": {"folder": "myproject"}
}
```

### Listing Collections

No arguments required - the tool is called `list_all_collections`.

### Searching Multiple Collections

```python
{
    "collection_names": ["tsunami_project1", "tsunami_project2"],
    "query_text": "authentication logic",
    "n_results": 3
}
```

## Why FastMCP?

FastMCP provides several advantages over the standard MCP SDK:

- **Decorator-based**: Use `@mcp.tool()` to define tools - no manual schema definition
- **Automatic schema generation**: FastMCP generates JSON schemas from Python type hints
- **Simpler code**: Less boilerplate, more readable
- **Built-in error handling**: Automatic error formatting and handling
- **Type safety**: Full Python typing support with validation

## Integration with GitHub Copilot

To use this MCP server with GitHub Copilot in Visual Studio or VS Code, configure it in your MCP settings. The server will then be available as a tool that Copilot can use to query your indexed codebases.

## Directory Structure

```
MCPServer/
├── MCPServer.py       # Main MCP server implementation
└── README.md          # This file

RagBuilder/
├── vectordb.py        # Qdrant client and collection management
├── config.py          # Configuration settings
└── requirements.txt   # Python dependencies
```

## Troubleshooting

### Connection Issues

If you get connection errors, verify:
1. Qdrant is running on the configured host:port
2. The Ollama embedding service is accessible
3. The collections you're querying exist

### Missing Dependencies

If you get import errors:
```bash
pip install fastmcp qdrant-client requests
```

## Development

The server is built using FastMCP, which provides a simple decorator-based interface. It automatically handles:
- JSON schema generation from type hints
- Argument validation
- Error handling
- Stdio transport setup

### Adding New Tools

To add new tools, simply define a function with the `@mcp.tool()` decorator:

```python
@mcp.tool()
def my_new_tool(arg1: str, arg2: int = 10) -> str:
    """Tool description goes in the docstring.

    Args:
        arg1: Description of arg1
        arg2: Description of arg2 (default: 10)

    Returns:
        Description of return value
    """
    # Your implementation here
    return "result"
```

FastMCP automatically generates the JSON schema from your type hints and docstring!

## License

See main project license.
