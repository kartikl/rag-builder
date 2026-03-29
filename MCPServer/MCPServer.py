"""
MCP Server for Qdrant Vector Database Queries
Read-only server for querying collections in the Qdrant database
"""

import sys
import os
import time
import logging
from typing import List, Dict, Any, Optional

# ============================================================================
# Logging Configuration
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s.%(msecs)03d [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[logging.StreamHandler(sys.stderr)]
)
logger = logging.getLogger(__name__)

# Track startup time
_startup_time = time.time()
logger.info("=== MCP Server Starting ===")

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from RagBuilder.vectordb import (
    VectorDBConfig,
    get_collection,
    query_collection as vectordb_query_collection,
    list_collections,
    get_collection_count,
    check_connection,
)
from RagBuilder.config import DEFAULT_VECTORDB_CONFIG

try:
    from mcp.server.fastmcp import FastMCP
    from qdrant_client import QdrantClient
except ImportError as e:
    logger.error(f"Failed to import required packages: {e}")
    print(f"Error: Required package not installed. {e}")
    print("Install with: pip install fastmcp qdrant-client")
    sys.exit(1)

logger.info(f"Imports completed in {(time.time() - _startup_time)*1000:.0f}ms")


# ============================================================================
# Global Variables
# ============================================================================

mcp = FastMCP("qdrant-query-server")
qdrant_client = None
vector_config = None

logger.info(f"Server initialized in {(time.time() - _startup_time)*1000:.0f}ms")


# ============================================================================
# Helper Functions
# ============================================================================

def ensure_client():
    """Ensure Qdrant client is initialized and connected."""
    global qdrant_client, vector_config
    if qdrant_client is None:
        _start = time.time()
        vector_config = VectorDBConfig.from_dict(DEFAULT_VECTORDB_CONFIG)
        qdrant_client = QdrantClient(
            host=vector_config.host,
            port=vector_config.port
        )
        logger.info(f"Qdrant client initialized: {vector_config.host}:{vector_config.port} ({(time.time() - _start)*1000:.0f}ms)")


def format_query_results(
    collection_name: str,
    query_text: str,
    results: Dict,
    n_results: int,
    compact: bool = False
) -> str:
    """Format query results as readable text."""
    if not results or not results.get('documents') or not results['documents'][0]:
        return f"No results found in collection '{collection_name}'"

    output = ""
    if not compact:
        output += f"Query Results for '{collection_name}':\n"
        output += f"Query: {query_text}\n"
        output += f"Results: {len(results['documents'][0])}/{n_results}\n\n"

    docs = results['documents'][0]
    metadatas = results['metadatas'][0]
    distances = results['distances'][0]
    ids = results['ids'][0]

    for i, (doc, metadata, distance, doc_id) in enumerate(zip(docs, metadatas, distances, ids), 1):
        if compact:
            filename = metadata.get('filename', 'unknown')
            preview = doc[:100] + '...' if len(doc) > 100 else doc
            output += f"  {i}. [{filename}] (score: {distance:.4f})\n"
            output += f"     {preview}\n"
        else:
            output += f"Result {i}:\n"
            output += f"  Collection: {collection_name}\n"
            output += f"  Score: {distance:.4f}\n"
            output += f"  File: {metadata.get('filename', 'unknown')}\n"
            output += f"  Path: {metadata.get('filepath', 'unknown')}\n"

            if 'chunk_index' in metadata:
                output += f"  Chunk: {metadata['chunk_index'] + 1}/{metadata.get('total_chunks', '?')}\n"

            content_preview = doc[:300] + '...' if len(doc) > 300 else doc
            output += f"  Content: {content_preview}\n"
            output += "-" * 60 + "\n"

    return output


# ============================================================================
# MCP Tools - Collection Operations (Read-Only)
# ============================================================================

@mcp.tool()
def list_collections() -> str:
    """List all available collections in the Qdrant database.

    Returns:
        List of collection names with document counts
    """
    _start = time.time()
    logger.info("list_collections called")

    ensure_client()
    collections = list_collections(qdrant_client)

    if not collections:
        return "No collections found in Qdrant database"

    output = "Available Collections:\n\n"
    total_docs = 0

    for i, col in enumerate(collections, 1):
        count = get_collection_count(col)
        total_docs += count
        output += f"{i}. {col.name}\n"
        output += f"   Documents: {count:,}\n"

    output += f"\nTotal: {len(collections)} collections, {total_docs:,} documents"

    logger.info(f"list_collections completed in {(time.time() - _start)*1000:.0f}ms ({len(collections)} collections)")
    return output


@mcp.tool()
def get_collection_info(collection_name: str) -> str:
    """Get detailed information about a specific collection.

    Args:
        collection_name: Name of the collection

    Returns:
        Collection information including name, count, vector size, and embedding model
    """
    _start = time.time()
    logger.info(f"get_collection_info called: collection='{collection_name}'")

    ensure_client()

    collection = get_collection(qdrant_client, collection_name, vector_config)
    if collection is None:
        logger.warning(f"Collection '{collection_name}' not found")
        return f"Error: Collection '{collection_name}' not found"

    count = get_collection_count(collection)

    output = f"Collection: {collection_name}\n\n"
    output += f"Documents: {count:,}\n"
    output += f"Vector Size: {vector_config.vector_size}\n"
    output += f"Embedding Model: {vector_config.embedding_model}\n"
    output += f"Qdrant Host: {vector_config.host}:{vector_config.port}\n"

    logger.info(f"get_collection_info completed in {(time.time() - _start)*1000:.0f}ms")
    return output


@mcp.tool()
def search_collection(
    collection_name: str,
    query_text: str,
    n_results: int = 10,
    metadata_filter: Optional[Dict[str, Any]] = None
) -> str:
    """Search within a specific collection using semantic search.

    Args:
        collection_name: Name of the collection to search
        query_text: Text to search for in the collection
        n_results: Number of results to return (default: 10)
        metadata_filter: Optional metadata filters (e.g., {"folder": "myproject"})

    Returns:
        Formatted search results with content and metadata
    """
    _start = time.time()
    logger.info(f"search_collection called: collection='{collection_name}', query='{query_text[:50]}...', n_results={n_results}")

    ensure_client()

    collection = get_collection(qdrant_client, collection_name, vector_config)
    if collection is None:
        logger.warning(f"Collection '{collection_name}' not found")
        return f"Error: Collection '{collection_name}' not found"

    where_filter = metadata_filter if metadata_filter else None
    results = vectordb_query_collection(
        collection=collection,
        query_texts=[query_text],
        n_results=n_results,
        where=where_filter
    )

    output = format_query_results(collection_name, query_text, results, n_results)

    logger.info(f"search_collection completed in {(time.time() - _start)*1000:.0f}ms")
    return output


@mcp.tool()
def search_multiple_collections(
    collection_names: List[str],
    query_text: str,
    n_results: int = 5
) -> str:
    """Search across multiple specific collections.

    Args:
        collection_names: List of collection names to search
        query_text: Text to search for
        n_results: Number of results per collection (default: 5)

    Returns:
        Combined search results from all specified collections
    """
    _start = time.time()
    logger.info(f"search_multiple_collections called: {len(collection_names)} collections, query='{query_text[:50]}...'")

    ensure_client()

    output = f"Searching {len(collection_names)} collections for: '{query_text}'\n\n"
    output += "=" * 80 + "\n\n"

    total_results = 0
    for idx, collection_name in enumerate(collection_names, 1):
        collection = get_collection(qdrant_client, collection_name, vector_config)
        if collection is None:
            output += f"Collection '{collection_name}': NOT FOUND\n\n"
            continue

        results = vectordb_query_collection(
            collection=collection,
            query_texts=[query_text],
            n_results=n_results
        )

        output += f"Collection: {collection_name}\n"
        output += "-" * 80 + "\n"
        output += format_query_results(collection_name, query_text, results, n_results, compact=True)
        output += "\n"

        if results and results.get('documents') and results['documents'][0]:
            total_results += len(results['documents'][0])

    output += "=" * 80 + "\n"
    output += f"Total results: {total_results}\n"

    logger.info(f"search_multiple_collections completed in {(time.time() - _start)*1000:.0f}ms")
    return output


@mcp.tool()
def search_all_collections(
    query_text: str,
    n_results_per_collection: int = 3
) -> str:
    """Search across all available collections in the database.

    Args:
        query_text: Text to search for
        n_results_per_collection: Number of results per collection (default: 3)

    Returns:
        Combined search results from all collections
    """
    _start = time.time()
    logger.info(f"search_all_collections called: query='{query_text[:50]}...'")

    ensure_client()

    collections = list_collections(qdrant_client)

    if not collections:
        return "No collections found in Qdrant database"

    output = f"Searching all collections for: '{query_text}'\n"
    output += f"Collections: {len(collections)}\n\n"
    output += "=" * 80 + "\n\n"

    total_results = 0
    collections_with_results = 0

    for collection_obj in collections:
        collection = get_collection(qdrant_client, collection_obj.name, vector_config)
        if collection is None:
            continue

        results = vectordb_query_collection(
            collection=collection,
            query_texts=[query_text],
            n_results=n_results_per_collection
        )

        if results and results.get('documents') and results['documents'][0]:
            count = len(results['documents'][0])
            if count > 0:
                collections_with_results += 1
                total_results += count

                output += f"Collection: {collection_obj.name}\n"
                output += "-" * 80 + "\n"
                output += format_query_results(collection_obj.name, query_text, results, n_results_per_collection, compact=True)
                output += "\n"

    output += "=" * 80 + "\n"
    output += f"Results found in {collections_with_results}/{len(collections)} collections\n"
    output += f"Total results: {total_results}\n"

    logger.info(f"search_all_collections completed in {(time.time() - _start)*1000:.0f}ms ({collections_with_results} collections with results)")
    return output


@mcp.tool()
def check_connection() -> str:
    """Check if Qdrant database connection is alive.

    Returns:
        Connection status with host, port, and collection count
    """
    _start = time.time()
    logger.info("check_connection called")

    ensure_client()

    is_connected = check_connection(qdrant_client)

    if is_connected:
        collections = list_collections(qdrant_client)
        output = "✓ Qdrant connection successful\n"
        output += f"Host: {vector_config.host}:{vector_config.port}\n"
        output += f"Collections: {len(collections)}\n"
        logger.info(f"Connection check successful ({(time.time() - _start)*1000:.0f}ms)")
    else:
        output = "✗ Qdrant connection failed\n"
        output += f"Host: {vector_config.host}:{vector_config.port}\n"
        logger.error(f"Connection check failed ({(time.time() - _start)*1000:.0f}ms)")

    return output


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    logger.info("=== Starting FastMCP server ===")
    logger.info(f"Total startup time: {(time.time() - _startup_time)*1000:.0f}ms")

    # Support MCP_TRANSPORT env var: "stdio" for VS Code/Copilot CLI, "sse" for HTTP server
    transport = os.environ.get("MCP_TRANSPORT", "sse")
    logger.info(f"Using transport: {transport}")

    try:
        mcp.run(transport=transport)
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        raise

