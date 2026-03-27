"""
Vector Database module for RAG Builder application.
Handles ChromaDB interactions for storing and retrieving embeddings.
"""

from typing import Dict, List, Optional
import chromadb
from chromadb.utils import embedding_functions
from chromadb.api.models.Collection import Collection


# ============================================================================
# Configuration Models
# ============================================================================

class VectorDBConfig:
    """Configuration for vector database connection."""
    
    def __init__(
        self,
        host: str = 'localhost',
        port: int = 8000,
        embedding_model: str = 'nomic-embed-text',
        embedding_url: str = 'http://localhost:11434/api/embeddings'
    ):
        self.host = host
        self.port = port
        self.embedding_model = embedding_model
        self.embedding_url = embedding_url
    
    @classmethod
    def from_dict(cls, config: Dict[str, any]) -> 'VectorDBConfig':
        """Create VectorDBConfig from dictionary."""
        return cls(
            host=config.get('host', 'localhost'),
            port=config.get('port', 8000),
            embedding_model=config.get('embedding_model', 'nomic-embed-text'),
            embedding_url=config.get('embedding_url', 'http://localhost:11434/api/embeddings')
        )


# ============================================================================
# ChromaDB Client Management
# ============================================================================

def create_chroma_client(config: VectorDBConfig = None) -> chromadb.HttpClient:
    """Create a ChromaDB HTTP client.
    
    Args:
        config: VectorDBConfig instance. If None, uses default localhost:8000
    
    Returns:
        ChromaDB HttpClient instance
    """
    if config is None:
        config = VectorDBConfig()
    
    return chromadb.HttpClient(host=config.host, port=config.port)


def check_connection(client: chromadb.HttpClient) -> bool:
    """Check if ChromaDB connection is alive.
    
    Args:
        client: ChromaDB client instance
    
    Returns:
        True if connection is alive, False otherwise
    """
    try:
        heartbeat = client.heartbeat()
        print(f"ChromaDB heartbeat: {heartbeat}")
        return True
    except Exception as e:
        print(f"ChromaDB connection failed: {e}")
        return False


def create_embedding_function(config: VectorDBConfig = None):
    """Create an Ollama embedding function.
    
    Args:
        config: VectorDBConfig instance. If None, uses default settings
    
    Returns:
        OllamaEmbeddingFunction instance
    """
    if config is None:
        config = VectorDBConfig()
    
    return embedding_functions.OllamaEmbeddingFunction(
        model_name=config.embedding_model,
        url=config.embedding_url
    )


# ============================================================================
# Collection Management
# ============================================================================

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
    client: chromadb.HttpClient,
    collection_name: str,
    config: VectorDBConfig = None
) -> Collection:
    """Get an existing collection or create a new one.
    
    Args:
        client: ChromaDB client instance
        collection_name: Name of the collection
        config: VectorDBConfig instance for embedding function
    
    Returns:
        Collection instance
    """
    embedding_function = create_embedding_function(config)
    
    collection = client.get_or_create_collection(
        name=collection_name,
        embedding_function=embedding_function
    )
    
    return collection


def get_collection(client: chromadb.HttpClient, collection_name: str) -> Optional[Collection]:
    """Get an existing collection by name.
    
    Args:
        client: ChromaDB client instance
        collection_name: Name of the collection
    
    Returns:
        Collection instance if found, None otherwise
    """
    try:
        return client.get_collection(name=collection_name)
    except Exception as e:
        print(f"Collection '{collection_name}' not found: {e}")
        return None


def delete_collection(client: chromadb.HttpClient, collection_name: str) -> bool:
    """Delete a collection.
    
    Args:
        client: ChromaDB client instance
        collection_name: Name of the collection to delete
    
    Returns:
        True if deleted successfully, False otherwise
    """
    try:
        client.delete_collection(name=collection_name)
        return True
    except Exception as e:
        print(f"Error deleting collection '{collection_name}': {e}")
        return False


def list_collections(client: chromadb.HttpClient) -> List[Collection]:
    """List all collections in ChromaDB.
    
    Args:
        client: ChromaDB client instance
    
    Returns:
        List of Collection instances
    """
    return client.list_collections()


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
        collection: ChromaDB collection instance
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
        collection: ChromaDB collection instance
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
        collection: ChromaDB collection instance
    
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
        collection: ChromaDB collection instance
        query_texts: List of query text strings
        n_results: Number of results to return per query
        where: Metadata filter dictionary
        where_document: Document content filter dictionary
    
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

def delete_all_collections(client: chromadb.HttpClient) -> int:
    """Delete all collections in ChromaDB.
    
    Args:
        client: ChromaDB client instance
    
    Returns:
        Number of collections deleted
    """
    print("\nDeleting all existing collections...")
    existing_collections = list_collections(client)
    
    for col in existing_collections:
        print(f"  Deleting collection: {col.name}")
        client.delete_collection(name=col.name)
    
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
