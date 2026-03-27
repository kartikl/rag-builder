# Setup Instructions for Qdrant MCP Server (FastMCP)

## Prerequisites

1. Python 3.10 or higher
2. Qdrant database running and accessible
3. Ollama running for embeddings (if using local embeddings)

## Installation Steps

### 1. Install Python Dependencies

```bash
# Navigate to the RagBuilder directory
cd C:\Users\z0058n6k\source\repos\RagBuilder

# Install requirements
pip install -r RagBuilder\requirements.txt

# Install FastMCP
pip install fastmcp
```

### 2. Verify Qdrant Connection

The server connects directly to Qdrant at **http://10.2.234.43:6333**

```bash
# Test Qdrant connection
python MCPServer\test_connection.py

# Or test manually with Python
python -c "from qdrant_client import QdrantClient; client = QdrantClient(host='10.2.234.43', port=6333); print('Connected:', client.get_collections())"

# Or check in browser
# Navigate to: http://10.2.234.43:6333/dashboard
```

### 3. Configure the MCP Server

The server uses configuration from `RagBuilder\config.py`. Default settings:
- **Qdrant Host**: 10.2.234.43
- **Qdrant Port**: 6333
- **Embedding Model**: nomic-embed-text
- **Embedding URL**: http://localhost:11434/api/embeddings
- **Vector Size**: 768

To modify these settings, edit `RagBuilder\config.py`:

```python
DEFAULT_VECTORDB_CONFIG = {
    'host': 'YOUR_QDRANT_HOST',
    'port': 6333,
    'embedding_model': 'nomic-embed-text',
    'embedding_url': 'YOUR_OLLAMA_URL',
    'vector_size': 768
}
```

### 4. Test the MCP Server

```bash
# Navigate to MCPServer directory
cd MCPServer

# Run the server (FastMCP handles stdio automatically)
python MCPServer.py
```

The server will start and wait for MCP protocol messages via stdio.

## Integration with GitHub Copilot / Claude Desktop

### For Claude Desktop (macOS/Linux)

Edit `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or equivalent:

```json
{
  "mcpServers": {
    "qdrant-query": {
      "command": "python",
      "args": [
        "/absolute/path/to/RagBuilder/MCPServer/MCPServer.py"
      ]
    }
  }
}
```

### For Visual Studio / VS Code

Add to your `.mcp.json` in the workspace root:

```json
{
  "servers": {
    "qdrant-query": {
      "command": "python",
      "args": [
        "C:\\Users\\z0058n6k\\source\\repos\\RagBuilder\\MCPServer\\MCPServer.py"
      ],
      "description": "Query Qdrant vector database for code search"
    }
  }
}
```

## Available Tools

Once configured, the following tools will be available to your AI assistant:

1. **query_collection** - Search a specific collection
   ```json
   {
     "collection_name": "tsunami_myproject",
     "query_text": "authentication code",
     "n_results": 10,
     "metadata_filter": {"folder": "myproject"}
   }
   ```

2. **list_all_collections** - List all collections (no arguments)

3. **get_collection_info** - Get collection details
   ```json
   {
     "collection_name": "tsunami_myproject"
   }
   ```

4. **search_multiple_collections** - Search multiple collections
   ```json
   {
     "collection_names": ["tsunami_project1", "tsunami_project2"],
     "query_text": "database connection",
     "n_results": 5
   }
   ```

5. **check_qdrant_connection** - Verify Qdrant connection (no arguments)

## Troubleshooting

### ModuleNotFoundError: No module named 'fastmcp'

```bash
pip install fastmcp
```

### ModuleNotFoundError: No module named 'qdrant_client'

```bash
pip install qdrant-client
```

### Connection refused to Qdrant

- Verify Qdrant is running: Check if you can access http://10.2.234.43:6333/dashboard
- Check firewall settings
- Verify the host and port in `RagBuilder\config.py`

### Embedding service not available

- Make sure Ollama is running
- Test: `curl http://localhost:11434/api/embeddings -d '{"model":"nomic-embed-text","prompt":"test"}'`
- Update `embedding_url` in config if Ollama runs on a different host/port

## Collections

Your `.mcp.json` shows these collections are available:
- tsunami_hetgantrystoppingverificationutility
- tsunami_leinitassistant
- tsunami_keyfile
- tsunami_staticcodeanalysisrules
- tsunami_pmi
- tsunami_embeddedinstaller
- tsunami_leinstallationhelpers
- tsunami_servicetools
- tsunami_utilities
- tsunami_lecontrolsysteminstaller
- tsunami_xiservicetool (may not exist based on null URL)
- tsunami_clinacmodel
- tsunami_startup (may not exist based on null URL)
- tsunami_clinacmodelserverbridge
- tsunami_precisiongantrybalance
- tsunami_lepmi
- tsunami_logcollector

Use `list_collections` tool to see which collections actually exist in your Qdrant instance.

## Next Steps

1. Install dependencies
2. Test the connection
3. Configure your MCP client (GitHub Copilot, Claude Desktop, etc.)
4. Restart your MCP client to load the new server
5. Try querying your collections!

## Example Usage

After setup, you can ask your AI assistant:

- "Query the tsunami_pmi collection for code related to patient management"
- "List all available collections"
- "Search for authentication code across multiple collections"
- "Get information about the tsunami_clinacmodel collection"
