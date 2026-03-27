# FastMCP HTTP Mode - Port 9090

## Overview

The MCP Server now runs in **HTTP mode** using uvicorn on **port 9090**, instead of stdio mode. This makes it accessible as a web service.

## Changes Made

### 1. Import uvicorn

```python
import uvicorn
```

### 2. Updated Main Entry Point

**Before (stdio mode):**
```python
if __name__ == "__main__":
    mcp.run()
```

**After (HTTP mode):**
```python
if __name__ == "__main__":
    # Get the ASGI app from FastMCP
    app = mcp.get_asgi_app()
    
    # Run with uvicorn for HTTP transport
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=9090,
        log_level="info"
    )
```

## Configuration

| Parameter | Value | Description |
|-----------|-------|-------------|
| **Transport** | HTTP/SSE | Server-Sent Events over HTTP |
| **Host** | 0.0.0.0 | Listen on all network interfaces |
| **Port** | 9090 | HTTP server port |
| **Protocol** | ASGI | Async Server Gateway Interface |

## Access Points

### Local Access
```
http://localhost:9090
```

### Network Access
```
http://10.2.234.43:9090
http://your-server-ip:9090
```

### SSE Endpoint
```
http://localhost:9090/sse
```

## Installation

**Required packages:**
```bash
pip install fastmcp uvicorn qdrant-client requests
```

## Running the Server

```bash
cd MCPServer
python MCPServer.py
```

**Expected output:**
```
2024-01-15 10:30:00.075 [DEBUG] === MCP Server Starting ===
2024-01-15 10:30:00.196 [DEBUG] === MCP Server Ready (awaiting connections) ===
2024-01-15 10:30:00.197 [INFO] === Starting FastMCP server on HTTP port 9090 ===
2024-01-15 10:30:00.198 [INFO] Server will be available at: http://0.0.0.0:9090
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:9090 (Press CTRL+C to quit)
```

## Testing the Server

### 1. Check if server is running
```bash
curl http://localhost:9090/
```

### 2. Access SSE endpoint
```bash
curl http://localhost:9090/sse
```

### 3. Browser access
Open http://localhost:9090 in your browser

### 4. Check from another machine
```bash
curl http://10.2.234.43:9090/
```

## Benefits of HTTP Mode

✅ **Network accessible** - Can be accessed from other machines  
✅ **Web-based** - Standard HTTP protocol  
✅ **RESTful** - Can be integrated with web apps  
✅ **SSE support** - Real-time updates via Server-Sent Events  
✅ **Standard port** - Easy to configure firewalls  
✅ **Debuggable** - Use curl, Postman, or browser  

## Differences from stdio Mode

| Aspect | stdio Mode | HTTP Mode (Port 9090) |
|--------|-----------|----------------------|
| **Transport** | stdin/stdout | HTTP/SSE |
| **Access** | Local process only | Network accessible |
| **Client** | MCP client (e.g., Copilot) | HTTP clients, browsers |
| **Protocol** | Binary/JSON over stdio | HTTP/JSON over TCP |
| **Port** | N/A | 9090 |
| **Discovery** | Process spawning | URL endpoint |

## MCP Client Configuration

For MCP clients that support HTTP transport, configure like:

```json
{
  "mcpServers": {
    "qdrant-query": {
      "url": "http://localhost:9090",
      "transport": "sse"
    }
  }
}
```

## Firewall Configuration

To allow external access, open port 9090:

**Windows Firewall:**
```powershell
New-NetFirewallRule -DisplayName "MCP Server" -Direction Inbound -LocalPort 9090 -Protocol TCP -Action Allow
```

**Linux (ufw):**
```bash
sudo ufw allow 9090/tcp
```

## Uvicorn Options

You can customize uvicorn settings in the code:

```python
uvicorn.run(
    app,
    host="0.0.0.0",        # Listen address
    port=9090,              # Port number
    log_level="info",       # Logging level: debug, info, warning, error
    reload=False,           # Auto-reload on code changes
    workers=1,              # Number of worker processes
    access_log=True         # Log all requests
)
```

## Advanced: HTTPS Support

To enable HTTPS, use SSL certificates:

```python
uvicorn.run(
    app,
    host="0.0.0.0",
    port=9090,
    ssl_keyfile="/path/to/key.pem",
    ssl_certfile="/path/to/cert.pem"
)
```

## Troubleshooting

### Port Already in Use

**Error:**
```
OSError: [Errno 48] Address already in use
```

**Solution:**
1. Check what's using port 9090:
   ```bash
   # Windows
   netstat -ano | findstr :9090
   
   # Linux/Mac
   lsof -i :9090
   ```

2. Change the port in MCPServer.py:
   ```python
   uvicorn.run(app, host="0.0.0.0", port=9091)  # Use different port
   ```

### Cannot Access from Network

**Symptoms:**
- Works on localhost
- Doesn't work from other machines

**Solutions:**
1. Check firewall (see Firewall Configuration above)
2. Verify host is `0.0.0.0` (not `127.0.0.1`)
3. Check network connectivity
4. Verify server is actually listening:
   ```bash
   netstat -an | grep 9090
   ```

### Import Error: uvicorn not found

**Error:**
```
ModuleNotFoundError: No module named 'uvicorn'
```

**Solution:**
```bash
pip install uvicorn
```

Or install with optional extras:
```bash
pip install uvicorn[standard]
```

## Performance

Uvicorn is a high-performance ASGI server:
- **Async I/O** - Non-blocking operations
- **Fast** - Built on uvloop (production-ready)
- **Scalable** - Can run multiple workers
- **Standard** - ASGI-compliant

## Logging

The server logs both:
1. **Application logs** (stderr) - Your debug logs
2. **Uvicorn logs** (stdout) - HTTP access logs

To separate them:
```bash
python MCPServer.py > access.log 2> debug.log
```

## Monitoring

### Request Logs
Uvicorn logs all HTTP requests:
```
INFO:     127.0.0.1:52342 - "GET /sse HTTP/1.1" 200 OK
```

### Application Metrics
Check debug logs for timing:
```
[INFO] query_collection completed in 595.12ms
```

## Production Deployment

For production, consider:

1. **Process manager** (systemd, supervisor)
2. **Reverse proxy** (nginx, Apache)
3. **Load balancer** (if scaling)
4. **SSL termination**
5. **Multiple workers**

Example with multiple workers:
```python
uvicorn.run(app, host="0.0.0.0", port=9090, workers=4)
```

## Summary

The MCP Server now runs as an **HTTP service on port 9090** using uvicorn, making it:
- Network accessible
- Web-friendly
- Standard HTTP protocol
- Easy to integrate
- Production-ready

Access it at **http://localhost:9090** or **http://your-server-ip:9090**! 🚀
