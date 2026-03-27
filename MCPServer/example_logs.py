#!/usr/bin/env python3
"""
Example script demonstrating the debug logging output
Shows what you'll see in the logs when running the MCP server
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

print("=" * 80)
print("MCP Server Debug Logging Example")
print("=" * 80)
print()
print("When you run: python MCPServer.py")
print()
print("You'll see output like this (on stderr):")
print()
print("-" * 80)
print("""
2024-01-15 10:30:45.123 [DEBUG] === MCP Server Starting ===
2024-01-15 10:30:45.124 [DEBUG] Python version: 3.11.0 (main, ...)
2024-01-15 10:30:45.125 [DEBUG] Added parent directory to path
2024-01-15 10:30:45.156 [DEBUG] Imported RagBuilder modules (31.23ms)
2024-01-15 10:30:45.189 [DEBUG] Imported MCP and Qdrant (33.45ms)
2024-01-15 10:30:45.190 [DEBUG] Total import time: 65.78ms
2024-01-15 10:30:45.195 [DEBUG] FastMCP server initialized (5.12ms)
2024-01-15 10:30:45.196 [DEBUG] Total startup time: 73.45ms
2024-01-15 10:30:45.196 [DEBUG] === MCP Server Ready (awaiting connections) ===
2024-01-15 10:30:45.197 [INFO] === Starting FastMCP server ===
""")
print("-" * 80)
print()
print("Then when a tool is called (e.g., query_collection):")
print()
print("-" * 80)
print("""
2024-01-15 10:31:10.100 [INFO] query_collection called: collection='tsunami_pmi', query='patient data validation...', n_results=10
2024-01-15 10:31:10.102 [DEBUG] Initializing Qdrant client...
2024-01-15 10:31:10.103 [DEBUG] Vector config loaded: 10.2.234.43:6333
2024-01-15 10:31:10.245 [INFO] Qdrant client initialized: 10.2.234.43:6333 (143.23ms)
Qdrant client initialized: 10.2.234.43:6333
2024-01-15 10:31:10.248 [DEBUG] Client ensured (145.67ms)
2024-01-15 10:31:10.270 [DEBUG] Collection retrieved (22.34ms)
2024-01-15 10:31:10.823 [DEBUG] Search completed (553.12ms)
2024-01-15 10:31:10.840 [INFO] query_collection completed in 740.23ms (ensure: 145.67ms, search: 553.12ms, format: 17.23ms)
""")
print("-" * 80)
print()
print("Subsequent calls reuse the Qdrant client (faster):")
print()
print("-" * 80)
print("""
2024-01-15 10:31:15.000 [INFO] list_all_collections called
2024-01-15 10:31:15.002 [DEBUG] Qdrant client already initialized (reusing connection)
2024-01-15 10:31:15.145 [INFO] list_all_collections completed in 145.23ms (18 collections)
""")
print("-" * 80)
print()
print("=" * 80)
print("Key Metrics to Watch:")
print("=" * 80)
print()
print("✓ Startup time: Should be < 100ms")
print("✓ Client init: Should be < 200ms (first call only)")
print("✓ Search time: Typically 200-800ms (depends on collection)")
print("✓ Format time: Should be < 50ms")
print()
print("=" * 80)
print("To redirect logs to a file:")
print("=" * 80)
print()
print("  python MCPServer.py 2> server.log")
print()
print("Then view in real-time:")
print()
print("  tail -f server.log")
print()
print("=" * 80)
print()
print("See DEBUG_LOGGING.md for complete documentation")
print()
