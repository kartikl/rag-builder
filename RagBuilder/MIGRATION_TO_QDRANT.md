# Migration from ChromaDB to Qdrant

## Overview
The `vectordb.py` module has been migrated from ChromaDB to Qdrant while maintaining API compatibility with the rest of the codebase.

## Key Changes

### 1. **Client Configuration**
- **Port Changed**: Default port changed from `8000` (ChromaDB) to `6333` (Qdrant)
- **Added `vector_size`**: Required for Qdrant collection creation (default: 768 for nomic-embed-text)
- **Updated in**: `config.py` - `DEFAULT_VECTORDB_CONFIG`

### 2. **Dependencies**
- **Removed**: `chromadb>=0.4.0`
- **Added**: `qdrant-client>=1.7.0` and `requests>=2.31.0`
- **Updated in**: `requirements.txt`

### 3. **Embedding Handling**
- **ChromaDB**: Embeddings generated automatically by the database using embedding functions
- **Qdrant**: Embeddings must be generated externally via Ollama API
- **New Functions**:
  - `get_embedding(text, config)` - Generate embedding for a single text
  - `get_embeddings_batch(texts, config)` - Generate embeddings for multiple texts

### 4. **Collection Wrapper Class**
Created a `Collection` class that wraps Qdrant client to simulate ChromaDB's Collection interface:
- `count()` - Get number of points
- `add()` - Add documents with metadata
- `query()` - Search for similar documents

### 5. **ID Handling**
- **ChromaDB**: Uses string IDs directly
- **Qdrant**: Requires numeric IDs
- **Solution**: Generate numeric IDs using MD5 hash, store original string ID in payload

### 6. **Document Storage**
- **ChromaDB**: Stores documents and metadata separately
- **Qdrant**: Stores documents as part of the payload (metadata)
- Documents are stored in the `document` field of the payload

## Files Modified

1. **`vectordb.py`** - Complete rewrite to use Qdrant
2. **`config.py`** - Updated default port and added `vector_size`
3. **`requirements.txt`** - Updated dependencies

## Files Created

1. **`vectordb-chroma.py`** - Backup of original ChromaDB implementation
2. **`collection_reset_qdrant.py`** - Qdrant-specific collection management script

## API Compatibility

All public functions maintain the same signatures:
- `create_chroma_client(config)` - Returns QdrantClient (name kept for compatibility)
- `check_connection(client)`
- `get_or_create_collection(client, collection_name, config)`
- `get_collection(client, collection_name, config)`
- `delete_collection(client, collection_name)`
- `list_collections(client)`
- `add_documents_batch(...)`
- `add_documents_batch_incremental(...)`
- `query_collection(...)`
- `delete_all_collections(client)`
- `create_document_metadata(...)`
- `create_document_id(...)`
- `create_collection_name(...)`

## Configuration Updates Needed

Update your Qdrant connection settings in `config.py`:

```python
DEFAULT_VECTORDB_CONFIG: Dict[str, any] = {
    'host': 'your-qdrant-host',  # e.g., '10.2.234.43' or 'localhost'
    'port': 6333,                 # Qdrant default port
    'embedding_model': 'nomic-embed-text',
    'embedding_url': 'http://localhost:11434/api/embeddings',
    'vector_size': 768  # 768 for nomic-embed-text, 1024 for mxbai-embed-large
}
```

## Embedding Model Notes

Common embedding models and their vector sizes:
- `nomic-embed-text`: 768 dimensions
- `mxbai-embed-large`: 1024 dimensions
- `all-MiniLM-L6-v2`: 384 dimensions

Make sure `vector_size` matches your embedding model's output dimension.

## Installation

```bash
# Install updated dependencies
pip install -r requirements.txt

# Verify Qdrant is running
# Default: http://localhost:6333
# Dashboard: http://localhost:6333/dashboard
```

## Testing

1. Start Qdrant server
2. Start Ollama with your embedding model:
   ```bash
   ollama pull nomic-embed-text
   ```
3. Run your RagBuilder script as usual - the API is compatible

## Collection Management

Use the new `collection_reset_qdrant.py` script to view or delete collections:

```bash
# View collection statistics (safe)
python collection_reset_qdrant.py

# To delete, uncomment the deletion line in the script
```

## Rollback

If you need to rollback to ChromaDB:
1. Restore `vectordb-chroma.py` to `vectordb.py`
2. Update `config.py` port back to `8000`
3. Update `requirements.txt` to use `chromadb>=0.4.0`
4. Remove `requests` from requirements if not needed elsewhere

## Benefits of Qdrant

1. **Performance**: Better scalability for large datasets
2. **Filtering**: More powerful metadata filtering capabilities
3. **Production-Ready**: Better suited for production deployments
4. **Monitoring**: Built-in dashboard and metrics
5. **Flexibility**: More control over vector operations
