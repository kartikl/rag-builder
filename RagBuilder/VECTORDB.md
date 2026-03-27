# Vector Database Module Documentation

## Overview
The `vectordb.py` module provides a clean abstraction layer for ChromaDB interactions in the RAG Builder application. It encapsulates all vector database operations including client management, collection operations, and document storage.

## Architecture

```
RagBuilder.py
    ↓
vectordb.py (abstraction layer)
    ↓
ChromaDB (vector database)
    ↓
Ollama (embedding service)
```

## Components

### Configuration

#### `VectorDBConfig`
Configuration class for vector database connections.

**Attributes:**
- `host`: ChromaDB server host (default: 'localhost')
- `port`: ChromaDB server port (default: 8000)
- `embedding_model`: Ollama model name (default: 'nomic-embed-text')
- `embedding_url`: Ollama API endpoint (default: 'http://localhost:11434/api/embeddings')

**Example:**
```python
from vectordb import VectorDBConfig

# Using defaults
config = VectorDBConfig()

# Custom configuration
config = VectorDBConfig(
    host='192.168.1.100',
    port=8000,
    embedding_model='mxbai-embed-large',
    embedding_url='http://localhost:11434/api/embeddings'
)

# From dictionary
config_dict = {
    'host': 'localhost',
    'port': 8000,
    'embedding_model': 'nomic-embed-text',
    'embedding_url': 'http://localhost:11434/api/embeddings'
}
config = VectorDBConfig.from_dict(config_dict)
```

### Client Management

#### `create_chroma_client(config=None)`
Creates a ChromaDB HTTP client.

**Parameters:**
- `config`: VectorDBConfig instance (optional)

**Returns:** ChromaDB HttpClient

**Example:**
```python
from vectordb import create_chroma_client, VectorDBConfig

# Using defaults
client = create_chroma_client()

# With custom config
config = VectorDBConfig(host='localhost', port=8000)
client = create_chroma_client(config)
```

#### `check_connection(client)`
Verifies ChromaDB connection is alive.

**Parameters:**
- `client`: ChromaDB client instance

**Returns:** Boolean (True if connected)

**Example:**
```python
from vectordb import create_chroma_client, check_connection

client = create_chroma_client()
if check_connection(client):
    print("Connected to ChromaDB!")
else:
    print("Connection failed!")
```

#### `create_embedding_function(config=None)`
Creates an Ollama embedding function for ChromaDB.

**Parameters:**
- `config`: VectorDBConfig instance (optional)

**Returns:** OllamaEmbeddingFunction

### Collection Management

#### `create_collection_name(folder_name, prefix='tsunami')`
Generates a standardized collection name.

**Parameters:**
- `folder_name`: Name of the folder
- `prefix`: Collection name prefix (default: 'tsunami')

**Returns:** Formatted collection name string

**Example:**
```python
from vectordb import create_collection_name

name = create_collection_name("My Folder")
# Returns: "tsunami_my_folder"

name = create_collection_name("test-data", prefix="project")
# Returns: "project_test_data"
```

#### `get_or_create_collection(client, collection_name, config=None)`
Gets existing collection or creates new one.

**Parameters:**
- `client`: ChromaDB client instance
- `collection_name`: Name of the collection
- `config`: VectorDBConfig for embedding function (optional)

**Returns:** Collection instance

**Example:**
```python
from vectordb import create_chroma_client, get_or_create_collection

client = create_chroma_client()
collection = get_or_create_collection(client, "my_collection")
```

#### `get_collection(client, collection_name)`
Retrieves an existing collection by name.

**Parameters:**
- `client`: ChromaDB client instance
- `collection_name`: Name of the collection

**Returns:** Collection instance or None

**Example:**
```python
from vectordb import create_chroma_client, get_collection

client = create_chroma_client()
collection = get_collection(client, "my_collection")
if collection:
    print(f"Found collection with {collection.count()} documents")
```

#### `delete_collection(client, collection_name)`
Deletes a collection.

**Parameters:**
- `client`: ChromaDB client instance
- `collection_name`: Name of the collection

**Returns:** Boolean (True if successful)

#### `list_collections(client)`
Lists all collections.

**Parameters:**
- `client`: ChromaDB client instance

**Returns:** List of Collection instances

**Example:**
```python
from vectordb import create_chroma_client, list_collections

client = create_chroma_client()
collections = list_collections(client)
for col in collections:
    print(f"Collection: {col.name}")
```

### Document Operations

#### `add_documents_batch(collection, documents, metadatas, ids, batch_size=10, folder_name="")`
Adds documents to a collection in batches to avoid timeouts.

**Parameters:**
- `collection`: ChromaDB collection instance
- `documents`: List of document text chunks
- `metadatas`: List of metadata dictionaries
- `ids`: List of document IDs
- `batch_size`: Documents per batch (default: 10)
- `folder_name`: For logging (optional)

**Returns:** Total number of documents added

**Example:**
```python
from vectordb import create_chroma_client, get_or_create_collection, add_documents_batch

client = create_chroma_client()
collection = get_or_create_collection(client, "docs")

documents = ["chunk 1", "chunk 2", "chunk 3"]
metadatas = [
    {'source': 'file1.txt', 'chunk': 0},
    {'source': 'file1.txt', 'chunk': 1},
    {'source': 'file2.txt', 'chunk': 0}
]
ids = ["doc_0", "doc_1", "doc_2"]

count = add_documents_batch(
    collection=collection,
    documents=documents,
    metadatas=metadatas,
    ids=ids,
    batch_size=10,
    folder_name="MyFolder"
)
print(f"Added {count} documents")
```

#### `get_collection_count(collection)`
Gets document count in a collection.

**Parameters:**
- `collection`: ChromaDB collection instance

**Returns:** Integer count

#### `query_collection(collection, query_texts, n_results=10, where=None, where_document=None)`
Queries a collection for similar documents.

**Parameters:**
- `collection`: ChromaDB collection instance
- `query_texts`: List of query strings
- `n_results`: Number of results per query (default: 10)
- `where`: Metadata filter dictionary (optional)
- `where_document`: Document content filter (optional)

**Returns:** Query results dictionary

**Example:**
```python
from vectordb import create_chroma_client, get_collection, query_collection

client = create_chroma_client()
collection = get_collection(client, "docs")

results = query_collection(
    collection=collection,
    query_texts=["How does authentication work?"],
    n_results=5,
    where={"folder": "CommonLibrary"}
)

for i, doc in enumerate(results['documents'][0]):
    print(f"{i+1}. {doc[:100]}...")
```

### Helper Functions

#### `create_document_metadata(filename, filepath, chunk_index, total_chunks, folder, **kwargs)`
Creates standardized metadata dictionary.

**Parameters:**
- `filename`: Source file name
- `filepath`: Full file path
- `chunk_index`: Chunk index in document
- `total_chunks`: Total chunks in document
- `folder`: Folder name
- `**kwargs`: Additional metadata fields

**Returns:** Metadata dictionary

**Example:**
```python
from vectordb import create_document_metadata

metadata = create_document_metadata(
    filename="test.txt",
    filepath="/path/to/test.txt",
    chunk_index=0,
    total_chunks=5,
    folder="MyFolder",
    author="John Doe",  # Additional field
    category="documentation"  # Additional field
)
```

#### `create_document_id(folder_name, counter)`
Creates standardized document ID.

**Parameters:**
- `folder_name`: Folder name
- `counter`: Sequential counter

**Returns:** Document ID string

**Example:**
```python
from vectordb import create_document_id

doc_id = create_document_id("MyFolder", 42)
# Returns: "MyFolder_doc_42"
```

### Batch Operations

#### `delete_all_collections(client)`
Deletes all collections in ChromaDB.

**Parameters:**
- `client`: ChromaDB client instance

**Returns:** Number of collections deleted

**Example:**
```python
from vectordb import create_chroma_client, delete_all_collections

client = create_chroma_client()
deleted = delete_all_collections(client)
print(f"Deleted {deleted} collections")
```

## Complete Usage Example

```python
from vectordb import (
    VectorDBConfig,
    create_chroma_client,
    check_connection,
    create_collection_name,
    get_or_create_collection,
    add_documents_batch,
    create_document_metadata,
    create_document_id,
    query_collection
)

# 1. Configure and connect
config = VectorDBConfig(
    host='localhost',
    port=8000,
    embedding_model='nomic-embed-text',
    embedding_url='http://localhost:11434/api/embeddings'
)

client = create_chroma_client(config)
if not check_connection(client):
    raise ConnectionError("Failed to connect to ChromaDB")

# 2. Create collection
folder_name = "documentation"
collection_name = create_collection_name(folder_name)
collection = get_or_create_collection(client, collection_name, config)

# 3. Prepare documents
documents = [
    "This is the first chunk of text",
    "This is the second chunk of text",
    "This is the third chunk of text"
]

metadatas = [
    create_document_metadata(
        filename="doc1.txt",
        filepath="/docs/doc1.txt",
        chunk_index=i,
        total_chunks=len(documents),
        folder=folder_name
    )
    for i in range(len(documents))
]

ids = [create_document_id(folder_name, i) for i in range(len(documents))]

# 4. Add documents
chunks_added = add_documents_batch(
    collection=collection,
    documents=documents,
    metadatas=metadatas,
    ids=ids,
    batch_size=10,
    folder_name=folder_name
)

print(f"Added {chunks_added} chunks to {collection_name}")

# 5. Query documents
results = query_collection(
    collection=collection,
    query_texts=["text chunk"],
    n_results=3
)

for i, doc in enumerate(results['documents'][0]):
    print(f"Result {i+1}: {doc}")
```

## Best Practices

1. **Always check connection** before performing operations
2. **Use batch operations** for large document sets to avoid timeouts
3. **Standardize naming** with helper functions
4. **Handle errors** when getting collections (may not exist)
5. **Close connections** when done (handled by context managers)
6. **Use metadata** for efficient filtering during queries
7. **Tune batch_size** based on document size and network latency

## Integration with RagBuilder

The vectordb module is designed to work seamlessly with the RAG Builder application:

```python
from vectordb import VectorDBConfig
from database import initialize_state_table

# Vector DB config
vectordb_config = {
    'host': 'localhost',
    'port': 8000,
    'embedding_model': 'nomic-embed-text',
    'embedding_url': 'http://localhost:11434/api/embeddings'
}

# Database config
db_config = {
    'host': 'localhost',
    'port': 5432,
    'database': 'ragbuilder',
    'user': 'postgres',
    'password': 'postgres'
}

# Initialize
initialize_state_table(db_config)

# Process embeddings
collections = process_and_store_embeddings(
    base_directory="./data",
    chunk_size=1000,
    max_workers=3,
    db_config=db_config,
    vectordb_config=vectordb_config
)
```

## Troubleshooting

### Connection Issues
```python
from vectordb import create_chroma_client, check_connection

client = create_chroma_client()
if not check_connection(client):
    print("ChromaDB is not running or not accessible")
    print("Start ChromaDB: docker run -p 8000:8000 chromadb/chroma")
```

### Timeout Errors
If you get timeout errors when adding documents:
1. Reduce `batch_size` (try 5 instead of 10)
2. Check Ollama service is running
3. Verify network connectivity to Ollama

### Collection Not Found
```python
from vectordb import get_collection

collection = get_collection(client, "my_collection")
if collection is None:
    print("Collection doesn't exist - create it first")
```

## Performance Tips

1. **Batch Size**: Start with 10, adjust based on chunk size
2. **Parallel Processing**: Use Dask workers (configured in RagBuilder)
3. **Network**: Keep ChromaDB and Ollama on same host for best performance
4. **Memory**: Monitor RAM usage with large document sets
5. **Embeddings**: Cache embedding model in Ollama for faster processing
