# Debug Logging in MCP Server

## Overview

The MCP Server now includes comprehensive debug logging to track startup times and performance metrics at every stage of operation.

## Log Levels

- **DEBUG**: Detailed timing information, import times, internal operations
- **INFO**: High-level operations (tool calls, client initialization)
- **WARNING**: Non-fatal issues (collection not found, etc.)
- **ERROR**: Fatal errors (connection failures, exceptions)

## Startup Logging

When the server starts, you'll see:

```
2024-01-15 10:30:45.123 [DEBUG] === MCP Server Starting ===
2024-01-15 10:30:45.124 [DEBUG] Python version: 3.11.0
2024-01-15 10:30:45.125 [DEBUG] Added parent directory to path
2024-01-15 10:30:45.156 [DEBUG] Imported RagBuilder modules (31.23ms)
2024-01-15 10:30:45.189 [DEBUG] Imported MCP and Qdrant (33.45ms)
2024-01-15 10:30:45.190 [DEBUG] Total import time: 65.78ms
2024-01-15 10:30:45.195 [DEBUG] FastMCP server initialized (5.12ms)
2024-01-15 10:30:45.196 [DEBUG] Total startup time: 73.45ms
2024-01-15 10:30:45.196 [DEBUG] === MCP Server Ready (awaiting connections) ===
2024-01-15 10:30:45.197 [INFO] === Starting FastMCP server ===
```

## Client Initialization Logging

First time a tool is called:

```
2024-01-15 10:31:00.100 [DEBUG] Initializing Qdrant client...
2024-01-15 10:31:00.101 [DEBUG] Vector config loaded: 10.2.234.43:6333
2024-01-15 10:31:00.245 [INFO] Qdrant client initialized: 10.2.234.43:6333 (144.23ms)
```

Subsequent calls:

```
2024-01-15 10:31:05.500 [DEBUG] Qdrant client already initialized (reusing connection)
```

## Tool Execution Logging

### query_collection

```
2024-01-15 10:31:10.100 [INFO] query_collection called: collection='tsunami_pmi', query='authentication code...', n_results=10
2024-01-15 10:31:10.102 [DEBUG] Client ensured (2.15ms)
2024-01-15 10:31:10.125 [DEBUG] Collection retrieved (23.45ms)
2024-01-15 10:31:10.678 [DEBUG] Search completed (553.12ms)
2024-01-15 10:31:10.695 [INFO] query_collection completed in 595.34ms (ensure: 2.15ms, search: 553.12ms, format: 16.87ms)
```

### list_all_collections

```
2024-01-15 10:31:15.200 [INFO] list_all_collections called
2024-01-15 10:31:15.345 [INFO] list_all_collections completed in 145.23ms (18 collections)
```

### get_collection_info

```
2024-01-15 10:31:20.100 [INFO] get_collection_info called: collection='tsunami_clinacmodel'
2024-01-15 10:31:20.156 [INFO] get_collection_info completed in 56.78ms
```

### search_multiple_collections

```
2024-01-15 10:31:25.100 [INFO] search_multiple_collections called: 3 collections, query='database connection...'
2024-01-15 10:31:25.102 [DEBUG] Searching collection 1/3: 'tsunami_pmi'
2024-01-15 10:31:25.678 [DEBUG] Collection 'tsunami_pmi' searched in 576.23ms
2024-01-15 10:31:25.680 [DEBUG] Searching collection 2/3: 'tsunami_clinacmodel'
2024-01-15 10:31:26.234 [DEBUG] Collection 'tsunami_clinacmodel' searched in 554.12ms
2024-01-15 10:31:26.236 [DEBUG] Searching collection 3/3: 'tsunami_servicetools'
2024-01-15 10:31:26.789 [DEBUG] Collection 'tsunami_servicetools' searched in 553.45ms
2024-01-15 10:31:26.790 [INFO] search_multiple_collections completed in 1690.23ms
```

### check_qdrant_connection

```
2024-01-15 10:31:30.100 [INFO] check_qdrant_connection called
2024-01-15 10:31:30.145 [INFO] Connection check successful (45.23ms)
2024-01-15 10:31:30.146 [INFO] check_qdrant_connection completed in 46.12ms
```

## Warning Messages

```
2024-01-15 10:31:35.100 [WARNING] Collection 'tsunami_nonexistent' not found
2024-01-15 10:31:40.200 [WARNING] No collections found in Qdrant database
```

## Error Messages

```
2024-01-15 10:31:45.100 [ERROR] Connection check failed (1234.56ms)
2024-01-15 10:31:50.200 [ERROR] Server error: Connection refused
```

## Viewing Logs

### Default Behavior

Logs are written to **stderr** by default, so they won't interfere with the MCP protocol on stdout.

### Redirect to File

```bash
# Redirect stderr to a log file
python MCPServer.py 2> mcp_server.log

# View logs in real-time
tail -f mcp_server.log
```

### Adjust Log Level

Edit `MCPServer.py` to change the log level:

```python
# For less verbose output (only INFO and above)
logging.basicConfig(level=logging.INFO, ...)

# For even less output (only WARNING and above)
logging.basicConfig(level=logging.WARNING, ...)

# For silent operation (only ERROR and above)
logging.basicConfig(level=logging.ERROR, ...)
```

## Performance Metrics

The logs show timing for:

1. **Module imports** - How long it takes to load dependencies
2. **Server initialization** - FastMCP setup time
3. **Client initialization** - Qdrant connection time (first call only)
4. **Collection retrieval** - Time to get collection metadata
5. **Search operations** - Query execution time
6. **Result formatting** - Time to format output

## Analyzing Performance

### Typical Timings (Reference)

- **Startup**: 50-100ms
- **Import time**: 30-80ms
- **Qdrant client init**: 100-200ms (first call)
- **Collection retrieval**: 10-50ms
- **Search query**: 200-800ms (depends on collection size and query)
- **Result formatting**: 10-50ms

### Slow Operations

If you see unusually high times:

- **> 500ms startup**: Check disk I/O, antivirus, network drives
- **> 500ms client init**: Check Qdrant server availability/latency
- **> 2000ms search**: Check collection size, embedding generation, network

## Example Session

```
2024-01-15 10:30:00.000 [DEBUG] === MCP Server Starting ===
2024-01-15 10:30:00.070 [DEBUG] Total import time: 70.12ms
2024-01-15 10:30:00.075 [DEBUG] FastMCP server initialized (5.23ms)
2024-01-15 10:30:00.075 [DEBUG] Total startup time: 75.67ms
2024-01-15 10:30:00.075 [DEBUG] === MCP Server Ready (awaiting connections) ===
2024-01-15 10:30:00.076 [INFO] === Starting FastMCP server ===

[MCP client connects...]

2024-01-15 10:30:10.100 [INFO] query_collection called: collection='tsunami_pmi', query='patient data...', n_results=5
2024-01-15 10:30:10.102 [DEBUG] Initializing Qdrant client...
2024-01-15 10:30:10.245 [INFO] Qdrant client initialized: 10.2.234.43:6333 (143.23ms)
2024-01-15 10:30:10.248 [DEBUG] Client ensured (145.67ms)
2024-01-15 10:30:10.270 [DEBUG] Collection retrieved (22.34ms)
2024-01-15 10:30:10.823 [DEBUG] Search completed (553.12ms)
2024-01-15 10:30:10.840 [INFO] query_collection completed in 740.23ms (ensure: 145.67ms, search: 553.12ms, format: 17.23ms)

2024-01-15 10:30:15.000 [INFO] query_collection called: collection='tsunami_clinacmodel', query='rendering engine...', n_results=10
2024-01-15 10:30:15.002 [DEBUG] Qdrant client already initialized (reusing connection)
2024-01-15 10:30:15.003 [DEBUG] Client ensured (1.23ms)
2024-01-15 10:30:15.025 [DEBUG] Collection retrieved (22.12ms)
2024-01-15 10:30:15.578 [DEBUG] Search completed (553.45ms)
2024-01-15 10:30:15.595 [INFO] query_collection completed in 595.12ms (ensure: 1.23ms, search: 553.45ms, format: 16.78ms)
```

## Disabling Debug Logging

To run without debug logs, change the log level to WARNING or ERROR:

```python
logging.basicConfig(
    level=logging.WARNING,  # Only show warnings and errors
    format='%(asctime)s.%(msecs)03d [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.StreamHandler(sys.stderr)
    ]
)
```

Or set an environment variable:

```bash
# Unix/Linux/macOS
export MCP_LOG_LEVEL=WARNING
python MCPServer.py

# Windows
set MCP_LOG_LEVEL=WARNING
python MCPServer.py
```

Then in code:
```python
log_level = os.getenv('MCP_LOG_LEVEL', 'DEBUG').upper()
logging.basicConfig(level=getattr(logging, log_level), ...)
```

## Benefits

✅ **Performance monitoring** - Track slow operations  
✅ **Debugging** - Understand execution flow  
✅ **Optimization** - Identify bottlenecks  
✅ **Troubleshooting** - Diagnose connection issues  
✅ **Production monitoring** - Track usage patterns  
✅ **No stdout pollution** - Logs to stderr, won't break MCP protocol  

## Summary

The MCP Server now provides comprehensive timing information at every stage of operation, making it easy to:
- Monitor startup time
- Track query performance
- Debug connection issues
- Identify bottlenecks
- Optimize slow operations
