"""
Vector Database module for RAG Builder application.
Handles Qdrant interactions for storing and retrieving embeddings.
"""

from typing import Dict, List, Optional, Any
import requests
import hashlib
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue


# ============================================================================
# Configuration Models
# ============================================================================

class VectorDBConfig:
    """Configuration for vector database connection."""

    def __init__(
        self,
        host: str = '10.2.234.43',
        port: int = 6333,
        embedding_model: str = 'nomic-embed-text',
        embedding_url: str = 'http://localhost:11434/api/embeddings',
        vector_size: int = 768  # Default for nomic-embed-text
    ):
        self.host = host
        self.port = port
        self.embedding_model = embedding_model
        self.embedding_url = embedding_url
        self.vector_size = vector_size

    @classmethod
    def from_dict(cls, config: Dict[str, any]) -> 'VectorDBConfig':
        """Create VectorDBConfig from dictionary."""
        return cls(
            host=config.get('host', '10.2.234.43'),
            port=config.get('port', 6333),
            embedding_model=config.get('embedding_model', 'nomic-embed-text'),
            embedding_url=config.get('embedding_url', 'http://localhost:11434/api/embeddings'),
            vector_size=config.get('vector_size', 768)
        )


# ============================================================================
# Qdrant Client Management
# ============================================================================

def create_chroma_client(config: VectorDBConfig = None) -> QdrantClient:
    """Create a Qdrant client (named for compatibility with existing code).

    Args:
        config: VectorDBConfig instance. If None, uses default localhost:6333

    Returns:
        QdrantClient instance
    """
    if config is None:
        config = VectorDBConfig()

    return QdrantClient(host=config.host, port=config.port)


def check_connection(client: QdrantClient) -> bool:
    """Check if Qdrant connection is alive.

    Args:
        client: QdrantClient instance

    Returns:
        True if connection is alive, False otherwise
    """
    try:
        collections = client.get_collections()
        print(f"Qdrant connection successful. Collections: {len(collections.collections)}")
        return True
    except Exception as e:
        print(f"Qdrant connection failed: {e}")
        return False


def get_embedding(text: str, config: VectorDBConfig = None) -> List[float]:
    """Get embedding vector for a text using Ollama API.

    Args:
        text: Text to embed
        config: VectorDBConfig instance. If None, uses default settings

    Returns:
        Embedding vector as list of floats
    """
    if config is None:
        config = VectorDBConfig()

    try:
        response = requests.post(
            config.embedding_url,
            json={
                "model": config.embedding_model,
                "prompt": text
            }
        )
        response.raise_for_status()
        return response.json()["embedding"]
    except Exception as e:
        print(f"Error getting embedding: {e}")
        raise


def get_embeddings_batch(texts: List[str], config: VectorDBConfig = None) -> List[List[float]]:
    """Get embedding vectors for multiple texts.

    Args:
        texts: List of texts to embed
        config: VectorDBConfig instance. If None, uses default settings

    Returns:
        List of embedding vectors
    """
    embeddings = []
    for text in texts:
        embeddings.append(get_embedding(text, config))
    return embeddings


# ============================================================================
# Collection Management
# ============================================================================

class Collection:
    """Wrapper class to simulate ChromaDB Collection interface for Qdrant."""

    def __init__(self, client: QdrantClient, name: str, config: VectorDBConfig = None):
        self.client = client
        self.name = name
        self.config = config or VectorDBConfig()

    def count(self) -> int:
        """Get the number of points in the collection."""
        try:
            collection_info = self.client.get_collection(self.name)
            return collection_info.points_count
        except Exception as e:
            print(f"Error getting collection count: {e}")
            return 0

    def add(self, documents: List[str], metadatas: List[Dict], ids: List[str]):
        """Add documents to the collection (ChromaDB-compatible interface)."""
        # Generate embeddings for documents
        embeddings = get_embeddings_batch(documents, self.config)

        # Create points
        points = []
        for i, (doc_id, doc, metadata, embedding) in enumerate(zip(ids, documents, metadatas, embeddings)):
            # Generate numeric ID from string ID
            numeric_id = int(hashlib.md5(doc_id.encode()).hexdigest()[:8], 16)

            # Add document text to metadata
            payload = metadata.copy()
            payload['document'] = doc
            payload['id'] = doc_id  # Store original string ID

            points.append(PointStruct(
                id=numeric_id,
                vector=embedding,
                payload=payload
            ))

        # Upsert points
        self.client.upsert(
            collection_name=self.name,
            points=points
        )

    def query(self, query_texts: List[str], n_results: int = 10, 
              where: Dict = None, where_document: Dict = None) -> Dict:
        """Query the collection (ChromaDB-compatible interface)."""
        results = {
            'ids': [],
            'documents': [],
            'metadatas': [],
            'distances': []
        }

        for query_text in query_texts:
            # Get embedding for query
            query_embedding = get_embedding(query_text, self.config)

            # Build filter if provided
            query_filter = None
            if where:
                # Convert ChromaDB-style filter to Qdrant filter
                conditions = []
                for key, value in where.items():
                    conditions.append(FieldCondition(
                        key=key,
                        match=MatchValue(value=value)
                    ))
                if conditions:
                    query_filter = Filter(must=conditions)

            # Search
            search_results = self.client.search(
                collection_name=self.name,
                query_vector=query_embedding,
                limit=n_results,
                query_filter=query_filter
            )

            # Format results
            ids = []
            documents = []
            metadatas = []
            distances = []

            for hit in search_results:
                ids.append(hit.payload.get('id', str(hit.id)))
                documents.append(hit.payload.get('document', ''))

                # Remove document from metadata for return
                metadata = {k: v for k, v in hit.payload.items() if k not in ['document', 'id']}
                metadatas.append(metadata)
                distances.append(hit.score)

            results['ids'].append(ids)
            results['documents'].append(documents)
            results['metadatas'].append(metadatas)
            results['distances'].append(distances)

        return results


def create_collection_name(folder_name: str, prefix: str = "tsunami") -> str:
    """Generate a standardized collection name from folder name.

    Args:
        folder_name: Name of the folder
        prefix: Prefix for the collection name

    Returns:
        Formatted collection name
    """
    normalized = folder_name.lower().replace(' ', '_').replace('-', '_')
    return f"{prefix}_{normalized}"


def get_or_create_collection(
    client: QdrantClient,
    collection_name: str,
    config: VectorDBConfig = None
) -> Collection:
    """Get an existing collection or create a new one.

    Args:
        client: QdrantClient instance
        collection_name: Name of the collection
        config: VectorDBConfig instance for embedding settings

    Returns:
        Collection wrapper instance
    """
    if config is None:
        config = VectorDBConfig()

    # Check if collection exists
    try:
        client.get_collection(collection_name)
        print(f"Collection '{collection_name}' already exists")
    except Exception:
        # Create collection
        print(f"Creating collection '{collection_name}' with vector size {config.vector_size}")
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=config.vector_size, distance=Distance.COSINE)
        )

    return Collection(client, collection_name, config)


def get_collection(client: QdrantClient, collection_name: str, config: VectorDBConfig = None) -> Optional[Collection]:
    """Get an existing collection by name.

    Args:
        client: QdrantClient instance
        collection_name: Name of the collection
        config: VectorDBConfig instance

    Returns:
        Collection wrapper instance if found, None otherwise
    """
    try:
        client.get_collection(collection_name)
        return Collection(client, collection_name, config)
    except Exception as e:
        print(f"Collection '{collection_name}' not found: {e}")
        return None


def delete_collection(client: QdrantClient, collection_name: str) -> bool:
    """Delete a collection.

    Args:
        client: QdrantClient instance
        collection_name: Name of the collection to delete

    Returns:
        True if deleted successfully, False otherwise
    """
    try:
        client.delete_collection(collection_name=collection_name)
        return True
    except Exception as e:
        print(f"Error deleting collection '{collection_name}': {e}")
        return False


def list_collections(client: QdrantClient) -> List[Collection]:
    """List all collections in Qdrant.

    Args:
        client: QdrantClient instance

    Returns:
        List of Collection wrapper instances
    """
    collections_response = client.get_collections()
    return [Collection(client, col.name) for col in collections_response.collections]


# ============================================================================
# Document Operations
# ============================================================================

def add_documents_batch(
    collection: Collection,
    documents: List[str],
    metadatas: List[Dict],
    ids: List[str],
    batch_size: int = 10,
    folder_name: str = ""
) -> int:
    """Add documents to a collection in batches to avoid timeouts.

    Args:
        collection: Collection wrapper instance
        documents: List of document text chunks
        metadatas: List of metadata dictionaries
        ids: List of document IDs
        batch_size: Number of documents to process per batch
        folder_name: Name of the folder (for logging)

    Returns:
        Total number of documents added

    Raises:
        Exception: If batch addition fails
    """
    if not documents:
        print(f"[{folder_name}] No documents to add")
        return 0

    total_chunks = len(documents)
    collection_name = collection.name

    print(f"Storing {total_chunks} chunks in collection '{collection_name}' (batch size: {batch_size})...")

    for i in range(0, total_chunks, batch_size):
        end_idx = min(i + batch_size, total_chunks)
        batch_chunks = documents[i:end_idx]
        batch_metadatas = metadatas[i:end_idx]
        batch_ids = ids[i:end_idx]

        batch_num = i // batch_size + 1
        total_batches = (total_chunks + batch_size - 1) // batch_size

        print(f"  [{folder_name}] Processing batch {batch_num}/{total_batches} ({end_idx}/{total_chunks} chunks)...")

        try:
            collection.add(
                documents=batch_chunks,
                metadatas=batch_metadatas,
                ids=batch_ids
            )
        except Exception as e:
            print(f"[{folder_name}] Error adding batch {batch_num}: {e}")
            raise

    final_count = collection.count()
    print(f"[{folder_name}] Successfully stored embeddings. Collection now contains {final_count} documents")

    return total_chunks


def add_documents_batch_incremental(
    collection: Collection,
    documents: List[str],
    metadatas: List[Dict],
    ids: List[str],
    batch_size: int = 10,
    folder_name: str = "",
    start_index: int = 0,
    progress_callback = None
) -> int:
    """Add documents to a collection in batches with incremental progress tracking.

    Args:
        collection: Collection wrapper instance
        documents: List of document text chunks
        metadatas: List of metadata dictionaries
        ids: List of document IDs
        batch_size: Number of documents to process per batch
        folder_name: Name of the folder (for logging)
        start_index: Index to start uploading from (for resuming)
        progress_callback: Optional callback function(last_uploaded_index) called after each batch

    Returns:
        Total number of documents added

    Raises:
        Exception: If batch addition fails
    """
    if not documents:
        print(f"[{folder_name}] No documents to add")
        return 0

    total_chunks = len(documents)
    collection_name = collection.name

    # Resume from start_index if provided
    if start_index > 0:
        print(f"[{folder_name}] Resuming upload from chunk {start_index}/{total_chunks}...")
    else:
        print(f"[{folder_name}] Storing {total_chunks} chunks in collection '{collection_name}' (batch size: {batch_size})...")

    chunks_added = 0

    for i in range(start_index, total_chunks, batch_size):
        end_idx = min(i + batch_size, total_chunks)
        batch_chunks = documents[i:end_idx]
        batch_metadatas = metadatas[i:end_idx]
        batch_ids = ids[i:end_idx]

        batch_num = (i // batch_size) + 1
        total_batches = (total_chunks + batch_size - 1) // batch_size

        print(f"  [{folder_name}] Processing batch {batch_num}/{total_batches} ({end_idx}/{total_chunks} chunks)...")

        try:
            collection.add(
                documents=batch_chunks,
                metadatas=batch_metadatas,
                ids=batch_ids
            )
            chunks_added += len(batch_chunks)

            # Call progress callback to update state after each successful batch
            if progress_callback:
                progress_callback(end_idx - 1)  # Last index of this batch

        except Exception as e:
            print(f"[{folder_name}] Error adding batch {batch_num}: {e}")
            print(f"[{folder_name}] Successfully uploaded {chunks_added} chunks before error")
            raise

    final_count = collection.count()
    print(f"[{folder_name}] Successfully stored embeddings. Collection now contains {final_count} documents")

    return chunks_added


def get_collection_count(collection: Collection) -> int:
    """Get the number of documents in a collection.

    Args:
        collection: Collection wrapper instance

    Returns:
        Number of documents in the collection
    """
    return collection.count()


def query_collection(
    collection: Collection,
    query_texts: List[str],
    n_results: int = 10,
    where: Dict = None,
    where_document: Dict = None
) -> Dict:
    """Query a collection for similar documents.

    Args:
        collection: Collection wrapper instance
        query_texts: List of query text strings
        n_results: Number of results to return per query
        where: Metadata filter dictionary
        where_document: Document content filter dictionary (not fully supported in Qdrant)

    Returns:
        Query results dictionary
    """
    return collection.query(
        query_texts=query_texts,
        n_results=n_results,
        where=where,
        where_document=where_document
    )


# ============================================================================
# Batch Operations
# ============================================================================

def delete_all_collections(client: QdrantClient) -> int:
    """Delete all collections in Qdrant.

    Args:
        client: QdrantClient instance

    Returns:
        Number of collections deleted
    """
    print("\nDeleting all existing collections...")
    existing_collections = client.get_collections().collections

    for col in existing_collections:
        print(f"  Deleting collection: {col.name}")
        client.delete_collection(collection_name=col.name)

    print(f"Deleted {len(existing_collections)} collections\n")
    return len(existing_collections)


# ============================================================================
# Helper Functions
# ============================================================================

def create_document_metadata(
    filename: str,
    filepath: str,
    chunk_index: int,
    total_chunks: int,
    folder: str,
    **kwargs
) -> Dict:
    """Create a standardized metadata dictionary for a document chunk.

    Args:
        filename: Name of the source file
        filepath: Full path to the source file
        chunk_index: Index of this chunk in the document
        total_chunks: Total number of chunks in the document
        folder: Folder name
        **kwargs: Additional metadata fields

    Returns:
        Metadata dictionary
    """
    metadata = {
        'filename': filename,
        'filepath': filepath,
        'chunk_index': chunk_index,
        'total_chunks': total_chunks,
        'folder': folder
    }

    # Add any additional metadata
    metadata.update(kwargs)

    return metadata


def create_document_id(folder_name: str, counter: int) -> str:
    """Create a standardized document ID.

    Args:
        folder_name: Name of the folder
        counter: Sequential counter

    Returns:
        Document ID string
    """
    return f"{folder_name}_doc_{counter}"

