import os
from pathlib import Path
from typing import List, Dict
from dask import delayed
import dask
from dask.distributed import Client as DaskClient, LocalCluster
import traceback

# Import configuration constants
from config import (
    FILE_TYPES,
    DEFAULT_DB_CONFIG,
    DEFAULT_VECTORDB_CONFIG,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_BATCH_SIZE,
    DEFAULT_MAX_WORKERS
)

# Import database functions from database module
from database import (
    initialize_state_table,
    get_folder_state,
    update_folder_state,
    FolderProcessingStateResponse,
    delete_all_folder_states
)

# Import vector database functions from vectordb module
from vectordb import (
    VectorDBConfig,
    create_chroma_client,
    check_connection,
    create_collection_name,
    get_or_create_collection,
    get_collection,
    add_documents_batch,
    add_documents_batch_incremental,
    create_document_metadata,
    create_document_id,
    delete_all_collections
)


# Document processing libraries
try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    print("Warning: python-docx not installed. Install with: pip install python-docx")

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("Warning: PyPDF2 not installed. Install with: pip install PyPDF2")

try:
    import docx2txt
    DOC_AVAILABLE = True
except ImportError:
    DOC_AVAILABLE = False
    print("Warning: docx2txt not installed. Install with: pip install docx2txt")

def read_pdf_file(file_path: Path) -> str:
    """Extract text from PDF file."""
    if not PDF_AVAILABLE:
        raise ImportError("PyPDF2 is required to read PDF files")

    text = ""
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
    except Exception as e:
        print(f"Error reading PDF {file_path}: {e}")
    return text

def read_docx_file(file_path: Path) -> str:
    """Extract text from DOCX file."""
    if not DOCX_AVAILABLE:
        raise ImportError("python-docx is required to read DOCX files")

    text = ""
    try:
        doc = Document(file_path)
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
    except Exception as e:
        print(f"Error reading DOCX {file_path}: {e}")
    return text

def read_doc_file(file_path: Path) -> str:
    """Extract text from DOC file."""
    if not DOC_AVAILABLE:
        raise ImportError("docx2txt is required to read DOC files")

    text = ""
    try:
        text = docx2txt.process(str(file_path))
    except Exception as e:
        print(f"Error reading DOC {file_path}: {e}")
    return text

def read_text_file(file_path: Path) -> str:
    """Read text file with UTF-8 encoding."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        try:
            with open(file_path, 'r', encoding='latin-1') as f:
                return f.read()
        except Exception as e:
            print(f"Error reading text file {file_path}: {e}")
            return ""
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return ""

def read_files_from_directory(directory_path: str, file_types: List[str] = None) -> List[Dict[str, str]]:
    """Read all files from the specified directory using appropriate readers."""
    documents = []
    directory = Path(directory_path)

    if not directory.exists():
        raise ValueError(f"Directory {directory_path} does not exist")

    if file_types is None:
        file_types = FILE_TYPES

    for file_path in directory.rglob('*'):
        if file_path.is_file():
            file_extension = file_path.suffix.lower()

            # Skip if not in allowed file types
            if file_extension not in file_types and file_path.suffix not in file_types:
                continue

            try:
                content = ""

                # Route to appropriate reader based on file type
                if file_extension == '.pdf':
                    if PDF_AVAILABLE:
                        content = read_pdf_file(file_path)
                    else:
                        print(f"Skipping PDF {file_path.name}: PyPDF2 not installed")
                        continue

                elif file_extension == '.docx':
                    if DOCX_AVAILABLE:
                        content = read_docx_file(file_path)
                    else:
                        print(f"Skipping DOCX {file_path.name}: python-docx not installed")
                        continue

                elif file_extension == '.doc':
                    if DOC_AVAILABLE:
                        content = read_doc_file(file_path)
                    else:
                        print(f"Skipping DOC {file_path.name}: docx2txt not installed")
                        continue

                else:
                    # Default to text file reader
                    content = read_text_file(file_path)

                if content:
                    documents.append({
                        'content': content,
                        'filename': file_path.name,
                        'filepath': str(file_path)
                    })

            except Exception as e:
                print(f"Error processing {file_path}: {e}")

    return documents

def chunk_text(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP) -> List[str]:
    """Split text into chunks of specified size with overlap."""
    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap

    return chunks

def perform_first_run_cleanup(client, db_config: Dict[str, str]):
    """Clean up existing collections and state on first run.

    Args:
        client: ChromaDB client instance
        db_config: PostgreSQL connection config
    """
    print("\n" + "="*60)
    print("FIRST RUN CLEANUP")
    print("="*60)

    # Delete all ChromaDB collections
    delete_all_collections(client)

    # Delete all folder processing states from PostgreSQL
    delete_all_folder_states(db_config)

    print("First run cleanup complete!")
    print("="*60 + "\n")

def process_single_folder(folder: Path, chunk_size: int, is_first_run: bool, 
                          db_config: Dict[str, str], vectordb_config: VectorDBConfig):
    """Process a single folder and store embeddings in ChromaDB with state tracking."""
    folder_name = folder.name
    collection_name = create_collection_name(folder_name)

    try:
        # Check if we're resuming from a previous incomplete run
        existing_state = get_folder_state(db_config, folder_name)
        start_chunk_index = 0

        if existing_state and existing_state.last_chunk_uploaded is not None:
            # Resume from the next chunk after the last uploaded one
            start_chunk_index = existing_state.last_chunk_uploaded + 1
            print(f"\n[{folder_name}] Resuming from chunk {start_chunk_index}")

        # Mark as processing
        update_folder_state(db_config, folder_name, collection_name, 'processing', 
                          base_directory=str(folder.parent))

        # Each process needs its own ChromaDB client
        client = create_chroma_client(vectordb_config)

        print(f"\nProcessing folder: {folder_name}")
        print(f"Collection name: {collection_name}")

        # Create or get collection for this folder
        collection = get_or_create_collection(client, collection_name, vectordb_config)

        # Read files from this folder
        print(f"Reading files from {folder}...")
        documents = read_files_from_directory(str(folder))
        print(f"Found {len(documents)} files in {folder_name}")

        # Process each document
        all_chunks = []
        all_metadatas = []
        all_ids = []
        chunk_counter = 0

        for doc in documents:
            # Chunk the document
            chunks = chunk_text(doc['content'], chunk_size=chunk_size)

            for i, chunk in enumerate(chunks):
                all_chunks.append(chunk)

                # Create metadata using vectordb helper
                metadata = create_document_metadata(
                    filename=doc['filename'],
                    filepath=doc['filepath'],
                    chunk_index=i,
                    total_chunks=len(chunks),
                    folder=folder_name
                )
                all_metadatas.append(metadata)

                # Create document ID using vectordb helper
                doc_id = create_document_id(folder_name, chunk_counter)
                all_ids.append(doc_id)
                chunk_counter += 1

        # Update state with total chunks_count and files_count for progress tracking
        print(f"[{folder_name}] Total chunks to process: {len(all_chunks)}")
        update_folder_state(
            db_config,
            folder_name,
            collection_name,
            'processing',
            chunks_count=len(all_chunks),
            files_count=len(documents),
            base_directory=str(folder.parent)
        )

        # Define progress callback to update state after each batch
        def update_progress(last_uploaded_index):
            """Update the last_chunk_uploaded in the database."""
            update_folder_state(
                db_config, 
                folder_name, 
                collection_name, 
                'processing',
                last_chunk_uploaded=last_uploaded_index,
                base_directory=str(folder.parent)
            )

        # Store in ChromaDB with incremental batching
        chunks_added = 0
        if all_chunks:
            if start_chunk_index >= len(all_chunks):
                # All chunks already uploaded
                print(f"[{folder_name}] All chunks already uploaded, marking as completed")
                chunks_added = 0
            else:
                # Upload chunks incrementally with progress tracking
                chunks_added = add_documents_batch_incremental(
                    collection=collection,
                    documents=all_chunks,
                    metadatas=all_metadatas,
                    ids=all_ids,
                    batch_size=DEFAULT_BATCH_SIZE,
                    folder_name=folder_name,
                    start_index=start_chunk_index,
                    progress_callback=update_progress
                )
        else:
            print(f"[{folder_name}] No chunks to store")

        # Mark as completed
        update_folder_state(
            db_config, 
            folder_name, 
            collection_name, 
            'completed', 
            chunks_count=len(all_chunks), 
            files_count=len(documents),
            last_chunk_uploaded=len(all_chunks) - 1 if all_chunks else None
        )

        return folder_name, collection_name, chunks_added, 'completed', None

    except Exception as e:
        error_msg = f"{str(e)}\n{traceback.format_exc()}"
        print(f"[{folder_name}] ERROR: {error_msg}")

        # Mark as failed (preserve last_chunk_uploaded so we can resume)
        update_folder_state(db_config, folder_name, collection_name, 'failed', 
                          error_message=error_msg)

        return folder_name, collection_name, 0, 'failed', error_msg

def process_and_store_embeddings(base_directory: str, chunk_size: int = DEFAULT_CHUNK_SIZE, 
                                  max_workers: int = DEFAULT_MAX_WORKERS, 
                                  db_config: Dict[str, str] = None, vectordb_config: Dict[str, any] = None,
                                  force_reprocess: bool = False):
    """Read files, generate embeddings, and store in ChromaDB with one collection per top-level folder using Dask.

    Args:
        base_directory: Root directory containing folders to process
        chunk_size: Size of text chunks (default from config)
        max_workers: Maximum number of parallel workers (default from config)
        db_config: PostgreSQL connection config (default from config)
        vectordb_config: ChromaDB connection config (default from config)
        force_reprocess: If True, reprocess all folders regardless of state
    """
    # Default database config
    if db_config is None:
        db_config = DEFAULT_DB_CONFIG.copy()

    # Default vector database config
    if vectordb_config is None:
        vectordb_config = VectorDBConfig()
    else:
        vectordb_config = VectorDBConfig.from_dict(vectordb_config)

    # Initialize state table
    initialize_state_table(db_config)

    # Connect to ChromaDB for initial setup
    client = create_chroma_client(vectordb_config)
    if not check_connection(client):
        raise ConnectionError("Failed to connect to ChromaDB")

    base_path = Path(base_directory)
    if not base_path.exists():
        raise ValueError(f"Directory {base_directory} does not exist")

    # Get all top-level folders
    top_level_folders = [f for f in base_path.iterdir() if f.is_dir()]

    # Sort folders alphabetically by name
    top_level_folders = sorted(top_level_folders, key=lambda f: f.name.lower())

    print(f"Found {len(top_level_folders)} top-level folders")

    # Step 1: Initialize all folders in database with "pending" status if they don't exist
    print("\nInitializing folder states in database...")
    for folder in top_level_folders:
        folder_name = folder.name
        state = get_folder_state(db_config, folder_name)

        if state is None:
            # Create new entry with "pending" status
            collection_name = create_collection_name(folder_name)
            update_folder_state(
                db_config, 
                folder_name, 
                collection_name, 
                'pending',
                base_directory=str(folder.parent)
            )
            print(f"  {folder_name}: Created with status 'pending'")
        else:
            print(f"  {folder_name}: Already exists with status '{state.status}'")

    # Step 2: Categorize folders based on their current state
    processing_folders = []  # Priority 1: Resume interrupted processing
    pending_folders = []     # Priority 2: Start new processing
    failed_folders = []      # Priority 3: Retry failed processing
    skipped_folders = []     # Already completed
    disabled_folders = []    # Disabled by user

    for folder in top_level_folders:
        folder_name = folder.name
        state = get_folder_state(db_config, folder_name)

        # Skip folders that are disabled
        if not state.is_enabled:
            disabled_folders.append(folder_name)
            print(f"  {folder_name}: Disabled (is_enabled=False) - skipping")
            continue

        if state.status == 'completed' and not force_reprocess:
            # Already completed - skip unless force reprocess
            skipped_folders.append(folder_name)
            print(f"  {folder_name}: Already completed ({state.chunks_count} chunks) - skipping")

        elif state.status == 'processing':
            # Was processing - crashed or interrupted, resume first
            processing_folders.append(folder)
            print(f"  {folder_name}: Was processing (interrupted) - will resume [PRIORITY 1]")

        elif state.status == 'pending':
            # Not yet processed
            pending_folders.append(folder)
            print(f"  {folder_name}: Pending - will process [PRIORITY 2]")

        elif state.status == 'failed':
            # Failed previously - retry
            failed_folders.append(folder)
            print(f"  {folder_name}: Failed previously - will retry [PRIORITY 3]")

        elif force_reprocess:
            # Force reprocess overrides any status
            pending_folders.append(folder)
            print(f"  {folder_name}: Forcing reprocess")

    # Step 3: Build prioritized processing queue
    # Priority: processing > pending > failed
    folders_to_process = processing_folders + pending_folders + failed_folders

    print(f"\n{'='*60}")
    print(f"Processing Queue Summary:")
    print(f"{'='*60}")
    print(f"  Priority 1 (Resuming):  {len(processing_folders)} folders")
    print(f"  Priority 2 (Pending):   {len(pending_folders)} folders")
    print(f"  Priority 3 (Failed):    {len(failed_folders)} folders")
    print(f"  Skipped (Completed):    {len(skipped_folders)} folders")
    print(f"  Skipped (Disabled):     {len(disabled_folders)} folders")
    print(f"  Total to process:       {len(folders_to_process)} folders")
    print(f"{'='*60}\n")

    if not folders_to_process:
        print("No folders to process!")
        return {}

    is_first_run = False

    # Clean up if this is the first run
    if is_first_run:
        perform_first_run_cleanup(client, db_config)

    # Set up Dask with limited workers
    print(f"\nStarting Dask cluster with {max_workers} workers...")
    cluster = LocalCluster(n_workers=max_workers, threads_per_worker=1, processes=True)
    dask_client = DaskClient(cluster)
    print(f"Dask dashboard available at: {dask_client.dashboard_link}")

    try:
        # Create delayed tasks for each folder to process
        delayed_tasks = []
        for folder in folders_to_process:
            task = delayed(process_single_folder)(folder, chunk_size, is_first_run, db_config, vectordb_config)
            delayed_tasks.append(task)

        # Execute all tasks in parallel with limited concurrency
        print(f"\nProcessing {len(delayed_tasks)} folders in parallel (max {max_workers} concurrent)...")
        results = dask.compute(*delayed_tasks)

        # Build collections dictionary from results
        collections = {}
        total_chunks = 0
        successful = 0
        failed = 0

        for folder_name, collection_name, chunk_count, status, error in results:
            if status == 'completed':
                # Reconnect to get collection reference for return value
                collection = get_collection(client, collection_name)
                if collection:
                    collections[folder_name] = collection
                    total_chunks += chunk_count
                    successful += 1
            else:
                failed += 1
                print(f"\n[FAILED] {folder_name}: {error}")

        print(f"\nProcessing complete!")
        print(f"  Successful: {successful}")
        print(f"  Failed: {failed}")
        print(f"  Total chunks: {total_chunks}")

    finally:
        # Clean up Dask cluster
        dask_client.close()
        cluster.close()
        print("Dask cluster closed")

    return collections

if __name__ == "__main__":
    # source_directory = r"C:\Users\z0058n6k\Sources\TsunamiHE"
    source_directory = r"C:\Users\z0058n6k\Sources\TsunamiHE\Main\Console"

    # Database configuration (override defaults if needed)
    db_config = DEFAULT_DB_CONFIG.copy()
    # db_config['password'] = 'your_password'  # Override specific values

    # Vector database configuration (override defaults if needed)
    vectordb_config = DEFAULT_VECTORDB_CONFIG.copy()
    # vectordb_config['embedding_model'] = 'mxbai-embed-large'  # Override specific values

    # Set force_reprocess=True to reprocess all folders regardless of state
    collections = process_and_store_embeddings(
        source_directory, 
        chunk_size=DEFAULT_CHUNK_SIZE,
        max_workers=DEFAULT_MAX_WORKERS,
        db_config=db_config,
        vectordb_config=vectordb_config,
        force_reprocess=False  # Change to True to reprocess everything
    )

    print(f"\n{'='*60}")
    print(f"Processing complete! Created {len(collections)} collections:")
    print(f"{'='*60}")

    for folder_name, collection in collections.items():
        print(f"  - {folder_name}: {collection.count()} documents")

    total_docs = sum(collection.count() for collection in collections.values())
    print(f"{'='*60}")
    print(f"Total documents across all collections: {total_docs}")
    print(f"{'='*60}")