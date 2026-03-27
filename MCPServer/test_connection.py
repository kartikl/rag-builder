#!/usr/bin/env python3
"""
Quick test script to verify Qdrant connection
Run this to test if the MCP server can connect to Qdrant
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qdrant_client import QdrantClient
from RagBuilder.config import DEFAULT_VECTORDB_CONFIG

def test_qdrant_connection():
    """Test connection to Qdrant server."""
    print("Testing Qdrant Connection...")
    print("=" * 60)
    
    host = DEFAULT_VECTORDB_CONFIG['host']
    port = DEFAULT_VECTORDB_CONFIG['port']
    url = f"http://{host}:{port}"
    
    print(f"Connecting to: {url}")
    print()
    
    try:
        # Create Qdrant client
        client = QdrantClient(host=host, port=port)
        
        # Test connection by getting collections
        collections_response = client.get_collections()
        collections = collections_response.collections
        
        print("✓ Connection successful!")
        print(f"✓ Found {len(collections)} collections")
        print()
        
        if collections:
            print("Available collections:")
            for i, col in enumerate(collections, 1):
                info = client.get_collection(col.name)
                count = info.points_count
                print(f"  {i}. {col.name} ({count} documents)")
        else:
            print("No collections found (database is empty)")
        
        print()
        print("=" * 60)
        print("✓ Qdrant connection test PASSED")
        return True
        
    except Exception as e:
        print("✗ Connection failed!")
        print(f"✗ Error: {e}")
        print()
        print("=" * 60)
        print("Troubleshooting:")
        print(f"  1. Verify Qdrant is running at {url}")
        print(f"  2. Check browser: {url}/dashboard")
        print("  3. Check firewall settings")
        print("  4. Verify config in RagBuilder/config.py")
        print()
        print("✗ Qdrant connection test FAILED")
        return False

if __name__ == "__main__":
    success = test_qdrant_connection()
    sys.exit(0 if success else 1)
