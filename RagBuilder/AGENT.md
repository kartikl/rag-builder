# RAG Builder - Agent Instructions & Best Practices

## Overview
This document provides comprehensive instructions for AI coding agents and developers working on the RAG Builder project. It captures architectural decisions, best practices, and guidelines established during development.

---

## Table of Contents
1. [Project Architecture](#project-architecture)
2. [Code Organization Principles](#code-organization-principles)
3. [Module-Specific Guidelines](#module-specific-guidelines)
4. [Best Practices](#best-practices)
5. [Common Issues & Solutions](#common-issues--solutions)
6. [Performance Optimization](#performance-optimization)
7. [Testing Guidelines](#testing-guidelines)
8. [Extension Guidelines](#extension-guidelines)

---

## Project Architecture

### Layered Architecture
The project follows a **modular, layered architecture** with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────┐
│                 config.py (Configuration Layer)         │
└────────────────────┬────────────────────────────────────┘
                     │
         ┌───────────┼───────────┬─────────────┐
         ▼           ▼           ▼             ▼
    ┌────────┐  ┌────────┐  ┌─────────┐  ┌─────────┐
    │RagBuilder│ │database│ │vectordb │  │migrate  │
    │  .py   │  │  .py   │  │  .py    │  │  .py    │
    └───┬────┘  └───┬────┘  └────┬────┘  └─────────┘
        │           │            │
        ▼           ▼            ▼
   Business    PostgreSQL    ChromaDB
   Logic       (State)       (Vectors)
```

### Module Responsibilities

1. **`config.py`** - Configuration Layer
   - All constants and default values
   - No business logic
   - No external dependencies (except typing)

2. **`database.py`** - State Management Layer
   - PostgreSQL operations only
   - Pydantic models for validation
   - SQLAlchemy ORM for database access
   - No ChromaDB code

3. **`vectordb.py`** - Vector Storage Layer
   - ChromaDB operations only
   - Embedding function management
   - No PostgreSQL code

4. **`RagBuilder.py`** - Application Layer
   - Business logic orchestration
   - File reading and chunking
   - Coordinates database and vectordb modules
   - No raw SQL or ChromaDB implementation details

---

## Code Organization Principles

### 1. Separation of Concerns
**Rule:** Each module handles ONE responsibility.

**✅ Good:**
```python
# In database.py - only database operations
def get_folder_state(db_config, folder_name):
    session = SessionFactory()
    return session.query(FolderProcessingStateDB).filter_by(folder_name=folder_name).first()

# In vectordb.py - only vector operations
def get_collection(client, collection_name):
    return client.get_collection(name=collection_name)
```

**❌ Bad:**
```python
# Mixing concerns - database AND vector operations
def process_folder_with_db(folder, db_config, vectordb_config):
    # Database operation
    update_state(db_config, ...)
    # Vector operation
    collection = client.get_collection(...)
    # WRONG: Should be in separate modules
```

### 2. Configuration Management
**Rule:** All configuration in `config.py`, never hardcode values.

**✅ Good:**
```python
from config import DEFAULT_BATCH_SIZE, DEFAULT_CHUNK_SIZE

chunks_added = add_documents_batch(
    collection=collection,
    batch_size=DEFAULT_BATCH_SIZE
)
```

**❌ Bad:**
```python
# Hardcoded value
chunks_added = add_documents_batch(
    collection=collection,
    batch_size=10  # WRONG: Should use config constant
)
```

### 3. Type Safety
**Rule:** Always use type hints. Use Pydantic for data validation.

**✅ Good:**
```python
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

class FolderStateCreate(BaseModel):
    folder_name: str = Field(..., min_length=1, max_length=255)
    status: str = Field(..., pattern='^(processing|completed|failed)$')

def process_folder(folder: Path, config: Dict[str, str]) -> tuple[str, str, int]:
    ...
```

**❌ Bad:**
```python
# No type hints
def process_folder(folder, config):
    ...
```

### 4. Error Handling
**Rule:** Always use try/except with proper cleanup. Log errors with context.

**✅ Good:**
```python
def process_single_folder(folder: Path, ...):
    folder_name = folder.name
    try:
        update_folder_state(db_config, folder_name, collection_name, 'processing')
        # ... processing logic ...
        return folder_name, collection_name, chunks_added, 'completed', None
    except Exception as e:
        error_msg = f"{str(e)}\n{traceback.format_exc()}"
        print(f"[{folder_name}] ERROR: {error_msg}")
        update_folder_state(db_config, folder_name, collection_name, 'failed', error_message=error_msg)
        return folder_name, collection_name, 0, 'failed', error_msg
```

**❌ Bad:**
```python
def process_single_folder(folder: Path, ...):
    # No error handling
    update_folder_state(...)
    # If this fails, state is inconsistent
    process_documents(...)
```

### 5. Database Session Management
**Rule:** Always close database sessions. Use try/finally pattern.

**✅ Good:**
```python
def get_folder_state(db_config, folder_name):
    SessionFactory = get_session_factory(db_config)
    session = SessionFactory()
    try:
        state = session.query(FolderProcessingStateDB).filter_by(folder_name=folder_name).first()
        if state:
            return FolderProcessingStateResponse.from_orm(state)
        return None
    finally:
        session.close()  # Always close
```

**❌ Bad:**
```python
def get_folder_state(db_config, folder_name):
    session = SessionFactory()
    state = session.query(...).first()
    return state  # Session never closed - memory leak!
```

---

## Module-Specific Guidelines

### `config.py` Guidelines

**DO:**
- Define all constants at module level
- Use UPPER_CASE for constants
- Provide helper functions for config merging
- Include type hints for all constants
- Document default values

**DON'T:**
- Import from other project modules (except typing)
- Include business logic
- Make external API calls
- Read from databases or files

**Example:**
```python
# ✅ Good
DEFAULT_BATCH_SIZE: int = 10
DEFAULT_CHUNK_SIZE: int = 1000

def get_db_config(custom_config: Dict = None) -> Dict:
    config = DEFAULT_DB_CONFIG.copy()
    if custom_config:
        config.update(custom_config)
    return config

# ❌ Bad
def get_db_config():
    # Reading from file - should be in separate module
    with open('config.json') as f:
        return json.load(f)
```

### `database.py` Guidelines

**DO:**
- Use SQLAlchemy ORM for all database operations
- Use Pydantic models for validation
- Always close sessions in finally blocks
- Use transactions for multi-step operations
- Validate data with Pydantic before database operations

**DON'T:**
- Use raw SQL strings
- Mix ChromaDB operations here
- Leave sessions open
- Commit without error handling

**Example:**
```python
# ✅ Good
def update_folder_state(db_config, folder_name, collection_name, status, ...):
    SessionFactory = get_session_factory(db_config)
    session = SessionFactory()
    try:
        # Validate with Pydantic
        state_data = FolderProcessingStateCreate(
            folder_name=folder_name,
            collection_name=collection_name,
            status=status
        )
        
        # ORM operation
        state = session.query(FolderProcessingStateDB).filter_by(folder_name=folder_name).first()
        if state:
            state.status = status
        session.commit()
    except IntegrityError as e:
        session.rollback()
        raise
    finally:
        session.close()

# ❌ Bad
def update_folder_state(db_config, folder_name, status):
    conn = psycopg2.connect(...)
    cursor = conn.cursor()
    # Raw SQL - not type-safe
    cursor.execute("UPDATE folder_processing_state SET status = %s WHERE folder_name = %s", (status, folder_name))
    conn.commit()
    # No validation, no error handling, no session cleanup
```

### `vectordb.py` Guidelines

**DO:**
- Use VectorDBConfig for configuration
- Create new client instances per process (Dask workers)
- Batch documents to avoid timeouts
- Include logging with folder names for debugging
- Return meaningful values (counts, success/failure)

**DON'T:**
- Mix PostgreSQL operations here
- Share client instances across processes
- Process large batches (causes timeouts)
- Swallow exceptions without logging

**Example:**
```python
# ✅ Good
def add_documents_batch(collection, documents, metadatas, ids, batch_size=10, folder_name=""):
    if not documents:
        print(f"[{folder_name}] No documents to add")
        return 0
    
    total_chunks = len(documents)
    for i in range(0, total_chunks, batch_size):
        end_idx = min(i + batch_size, total_chunks)
        batch_chunks = documents[i:end_idx]
        
        print(f"  [{folder_name}] Processing batch {i//batch_size + 1}/...")
        try:
            collection.add(
                documents=batch_chunks,
                metadatas=metadatas[i:end_idx],
                ids=ids[i:end_idx]
            )
        except Exception as e:
            print(f"[{folder_name}] Error adding batch: {e}")
            raise
    
    return total_chunks

# ❌ Bad
def add_documents_batch(collection, documents):
    # No batching - will timeout on large datasets
    collection.add(documents=documents)
    # No error handling, no logging, no return value
```

### `RagBuilder.py` Guidelines

**DO:**
- Import from config, database, vectordb modules
- Use configuration constants
- Coordinate between modules
- Handle file reading and chunking
- Use Dask for parallel processing

**DON'T:**
- Include raw SQL or ChromaDB implementation
- Hardcode configuration values
- Mix module responsibilities
- Process folders sequentially (use Dask)

**Example:**
```python
# ✅ Good
from config import DEFAULT_BATCH_SIZE, DEFAULT_CHUNK_SIZE
from database import update_folder_state, get_folder_state
from vectordb import create_chroma_client, add_documents_batch

def process_single_folder(folder, chunk_size, db_config, vectordb_config):
    # Coordinate modules
    update_folder_state(db_config, folder_name, collection_name, 'processing')
    client = create_chroma_client(vectordb_config)
    collection = get_or_create_collection(client, collection_name)
    
    # Business logic
    documents = read_files_from_directory(str(folder))
    chunks = chunk_text(doc['content'], chunk_size=chunk_size)
    
    # Use module functions
    chunks_added = add_documents_batch(collection, all_chunks, batch_size=DEFAULT_BATCH_SIZE)
    update_folder_state(db_config, folder_name, collection_name, 'completed', chunks_count=chunks_added)

# ❌ Bad
def process_single_folder(folder):
    # Raw SQL - should use database module
    conn = psycopg2.connect(...)
    cursor.execute("UPDATE ...")
    
    # ChromaDB implementation - should use vectordb module
    client = chromadb.HttpClient(host='localhost', port=8000)
    collection.add(documents=chunks)  # No batching!
```

---

## Best Practices

### 1. Timeout Prevention

**Issue:** Ollama embedding service times out with large batches.

**Solution:**
```python
# ✅ Good: Use small batches
from config import DEFAULT_BATCH_SIZE

chunks_added = add_documents_batch(
    collection=collection,
    documents=all_chunks,
    batch_size=DEFAULT_BATCH_SIZE  # 10 chunks at a time
)

# ❌ Bad: Large batches cause timeouts
collection.add(documents=all_chunks)  # 100+ chunks - will timeout!
```

**Guideline:** Always batch ChromaDB operations. Start with 10 chunks/batch. Adjust based on:
- Network latency
- Chunk size
- Ollama server performance

### 2. Incremental Builds

**Issue:** Reprocessing everything on every run is inefficient.

**Solution:**
```python
# ✅ Good: Check state before processing
state = get_folder_state(db_config, folder_name)

if state is None:
    # Never processed
    folders_to_process.append(folder)
elif state.status == 'completed' and not force_reprocess:
    # Skip completed
    skipped_folders.append(folder_name)
elif state.status == 'failed':
    # Retry failed
    folders_to_process.append(folder)

# ❌ Bad: Always reprocess
for folder in all_folders:
    process_folder(folder)  # Inefficient!
```

**Guideline:** Always check processing state. Provide `force_reprocess` option for explicit reruns.

### 3. Parallel Processing

**Issue:** Sequential processing is slow for many folders.

**Solution:**
```python
# ✅ Good: Use Dask for parallelism
from dask import delayed
import dask

delayed_tasks = []
for folder in folders_to_process:
    task = delayed(process_single_folder)(folder, chunk_size, db_config, vectordb_config)
    delayed_tasks.append(task)

results = dask.compute(*delayed_tasks)

# ❌ Bad: Sequential processing
for folder in folders_to_process:
    process_single_folder(folder)  # Slow!
```

**Guideline:** 
- Use Dask for folder-level parallelism
- Limit workers to avoid overwhelming services (default: 3)
- Each worker gets its own ChromaDB client
- Use `processes=True` for true parallelism

### 4. Error Recovery

**Issue:** One folder failure shouldn't stop entire process.

**Solution:**
```python
# ✅ Good: Isolate failures
try:
    process_folder(folder)
    update_folder_state(db_config, folder_name, 'completed')
    return folder_name, 'completed', None
except Exception as e:
    error_msg = f"{str(e)}\n{traceback.format_exc()}"
    update_folder_state(db_config, folder_name, 'failed', error_message=error_msg)
    return folder_name, 'failed', error_msg  # Don't raise, return error

# Process continues with other folders
for folder_name, status, error in results:
    if status == 'completed':
        successful += 1
    else:
        failed += 1
        print(f"[FAILED] {folder_name}: {error}")

# ❌ Bad: One failure stops everything
for folder in folders:
    process_folder(folder)  # If this raises, nothing else processes
```

**Guideline:**
- Catch exceptions at folder level
- Store error in database
- Continue processing other folders
- Report failures at end

### 5. Database Consistency

**Issue:** Inconsistent state if operations fail mid-process.

**Solution:**
```python
# ✅ Good: Update state at boundaries
update_folder_state(db_config, folder_name, 'processing')  # Start
try:
    # ... processing ...
    update_folder_state(db_config, folder_name, 'completed', chunks_count=count)  # Success
except Exception as e:
    update_folder_state(db_config, folder_name, 'failed', error_message=str(e))  # Failure

# ❌ Bad: Update mid-process
process_documents()
update_folder_state(db_config, folder_name, 'processing')  # Too late!
create_embeddings()  # If this fails, state is wrong
```

**Guideline:**
- Mark 'processing' before starting
- Mark 'completed' or 'failed' in finally/except
- Never leave state as 'processing' after completion
- Crashed processes will show 'processing' - can retry these

### 6. Configuration Override Pattern

**Issue:** Hard to customize without changing code.

**Solution:**
```python
# ✅ Good: Allow overrides
def process_and_store_embeddings(
    base_directory: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,  # Config default
    max_workers: int = DEFAULT_MAX_WORKERS,
    db_config: Dict = None,  # Allow custom
    vectordb_config: Dict = None
):
    if db_config is None:
        db_config = DEFAULT_DB_CONFIG.copy()  # Use default if not provided
    
    if vectordb_config is None:
        vectordb_config = VectorDBConfig()

# Usage
collections = process_and_store_embeddings(
    "/path/to/docs",
    max_workers=10,  # Override default
    db_config=get_db_config({'password': 'custom'})  # Override default
)

# ❌ Bad: No customization
def process_and_store_embeddings(base_directory: str):
    db_config = {'host': 'localhost', 'password': 'postgres'}  # Hardcoded!
```

**Guideline:**
- All parameters should have config defaults
- Allow None, then use defaults
- Always copy default dicts (don't modify constants)
- Document what can be overridden

### 7. Logging Best Practices

**Issue:** Hard to debug without context.

**Solution:**
```python
# ✅ Good: Include context in logs
print(f"[{folder_name}] Processing batch {batch_num}/{total_batches} ({end_idx}/{total_chunks} chunks)...")
print(f"[{folder_name}] ERROR: {error_msg}")
print(f"[{folder_name}] Successfully stored embeddings. Collection now contains {collection.count()} documents")

# ❌ Bad: No context
print("Processing batch...")
print("Error occurred")
print("Done")
```

**Guideline:**
- Include folder name in brackets `[folder_name]`
- Include progress indicators (X/Y)
- Include counts and metrics
- Log both start and end of operations

### 8. Testing Strategy

**Test at module level:**

```python
# ✅ Good: Test each module independently
def test_database_operations():
    test_db_config = get_db_config({'database': 'test_ragbuilder'})
    update_folder_state(test_db_config, 'test_folder', 'test_collection', 'processing')
    state = get_folder_state(test_db_config, 'test_folder')
    assert state.status == 'processing'

def test_vectordb_operations():
    test_config = VectorDBConfig(host='localhost', port=8001)  # Test ChromaDB instance
    client = create_chroma_client(test_config)
    collection = get_or_create_collection(client, 'test_collection')
    assert collection is not None

# ❌ Bad: Integration tests only
def test_everything():
    # Tests everything at once - hard to debug failures
    process_and_store_embeddings("/test/data")
```

**Guideline:**
- Unit test each module separately
- Mock external dependencies
- Use test databases/collections
- Integration tests should be separate

---

## Common Issues & Solutions

### Issue 1: ReadTimeout in ChromaDB

**Symptoms:**
```
httpx.ReadTimeout: timed out in add.
```

**Root Cause:** Ollama embedding service can't process large batches before timeout.

**Solutions:**
1. Reduce batch size: `DEFAULT_BATCH_SIZE = 5`
2. Increase chunk size to reduce total chunks: `DEFAULT_CHUNK_SIZE = 2000`
3. Check Ollama service is running and responsive
4. Verify network connectivity

**Prevention:**
- Always use batching (never send all documents at once)
- Monitor batch processing time
- Adjust batch size based on performance

### Issue 2: Database Connection Pool Exhaustion

**Symptoms:**
```
sqlalchemy.exc.TimeoutError: QueuePool limit exceeded
```

**Root Cause:** Sessions not being closed.

**Solutions:**
1. Always use try/finally pattern
2. Close sessions explicitly
3. Use connection pooling settings

```python
# Fix
def get_folder_state(db_config, folder_name):
    session = SessionFactory()
    try:
        return session.query(...).first()
    finally:
        session.close()  # Always close!
```

**Prevention:**
- Code review checklist: "Are all sessions closed?"
- Use session context managers when possible

### Issue 3: Dask Worker Memory Issues

**Symptoms:**
```
MemoryError: Unable to allocate array
KilledWorker: Worker was killed
```

**Root Cause:** Too many workers or workers processing too much data.

**Solutions:**
1. Reduce number of workers: `max_workers=2`
2. Reduce batch size
3. Add memory limits to LocalCluster

```python
cluster = LocalCluster(
    n_workers=max_workers,
    threads_per_worker=1,
    processes=True,
    memory_limit='2GB'  # Limit per worker
)
```

**Prevention:**
- Monitor memory usage during processing
- Adjust workers based on available RAM
- Process fewer folders concurrently

### Issue 4: Inconsistent State After Crash

**Symptoms:**
Folders stuck in 'processing' state after application crash.

**Root Cause:** State updated to 'processing' but never completed/failed.

**Solutions:**
1. Detect crashed folders on startup
2. Auto-retry 'processing' folders

```python
# Detection
if state.status == 'processing':
    folders_to_process.append(folder)
    print(f"  {folder_name}: Was processing (possibly crashed) - will retry")
```

**Prevention:**
- Always use try/except around processing
- Update to 'failed' in except blocks
- Never leave state as 'processing' after exit

---

## Performance Optimization

### 1. Optimize Batch Size

**Measurement:**
```python
import time

start = time.time()
chunks_added = add_documents_batch(collection, documents, batch_size=10)
elapsed = time.time() - start

print(f"Processed {chunks_added} chunks in {elapsed:.2f}s")
print(f"Rate: {chunks_added/elapsed:.2f} chunks/second")
```

**Tuning:**
- Start with batch_size=10
- If no timeouts, try 15, then 20
- If timeouts occur, reduce to 5
- Find sweet spot for your environment

### 2. Optimize Chunking

**Memory Usage:**
```python
# ✅ Good: Generator pattern for large files
def chunk_text_generator(text, chunk_size=1000, overlap=200):
    start = 0
    while start < len(text):
        end = start + chunk_size
        yield text[start:end]
        start += chunk_size - overlap

# Use
for chunk in chunk_text_generator(large_text):
    process_chunk(chunk)

# ❌ Bad: Load all chunks in memory
chunks = chunk_text(large_text)  # Could be gigabytes!
for chunk in chunks:
    process_chunk(chunk)
```

### 3. Optimize Worker Count

**CPU-Bound:**
```python
# workers = CPU cores
max_workers = os.cpu_count()
```

**I/O-Bound (our case):**
```python
# workers = 2-3x CPU cores, but limited by external services
max_workers = min(os.cpu_count() * 2, 10)  # Cap at 10 due to Ollama
```

### 4. Optimize Database Queries

**Use Indexes:**
```sql
-- In migration script
CREATE INDEX idx_folder_name ON folder_processing_state(folder_name);
CREATE INDEX idx_status ON folder_processing_state(status);
```

**Batch Queries:**
```python
# ✅ Good: Single query
all_states = session.query(FolderProcessingStateDB).all()

# ❌ Bad: N queries
states = []
for folder in folders:
    state = get_folder_state(db_config, folder.name)  # N database calls!
    states.append(state)
```

---

## Testing Guidelines

### Unit Tests

```python
import pytest
from config import get_db_config, validate_config

def test_config_merge():
    config = get_db_config({'password': 'test'})
    assert config['password'] == 'test'
    assert config['host'] == 'localhost'  # Default preserved

def test_config_validation():
    with pytest.raises(ValueError):
        validate_config({'host': 'localhost'}, 'db')  # Missing required keys

def test_database_state():
    test_config = {'database': 'test_ragbuilder', ...}
    update_folder_state(test_config, 'test', 'test_coll', 'processing')
    state = get_folder_state(test_config, 'test')
    assert state.status == 'processing'

def test_vectordb_collection():
    test_config = VectorDBConfig(port=8001)  # Test instance
    client = create_chroma_client(test_config)
    collection = get_or_create_collection(client, 'test')
    assert collection is not None
```

### Integration Tests

```python
def test_end_to_end_processing(tmp_path):
    # Setup test data
    test_dir = tmp_path / "test_docs"
    test_dir.mkdir()
    (test_dir / "test.txt").write_text("Test content")
    
    # Run processing
    collections = process_and_store_embeddings(
        str(test_dir),
        db_config=test_db_config,
        vectordb_config=test_vectordb_config
    )
    
    assert len(collections) > 0
```

### Test Fixtures

```python
@pytest.fixture
def test_db_config():
    return {
        'host': 'localhost',
        'port': 5432,
        'database': 'test_ragbuilder',
        'user': 'postgres',
        'password': 'test'
    }

@pytest.fixture
def test_vectordb_config():
    return VectorDBConfig(
        host='localhost',
        port=8001,  # Different port for test instance
        embedding_model='nomic-embed-text'
    )

@pytest.fixture(autouse=True)
def cleanup_test_data(test_db_config):
    yield
    # Cleanup after each test
    SessionFactory = get_session_factory(test_db_config)
    session = SessionFactory()
    try:
        session.query(FolderProcessingStateDB).delete()
        session.commit()
    finally:
        session.close()
```

---

## Extension Guidelines

### Adding New File Types

1. Add to `config.py`:
```python
FILE_TYPES = [..., ".newtype"]
```

2. Add reader in `RagBuilder.py`:
```python
def read_newtype_file(file_path: Path) -> str:
    """Extract text from .newtype file."""
    # Implementation
    return text

# Update read_files_from_directory
elif file_extension == '.newtype':
    if NEWTYPE_AVAILABLE:
        content = read_newtype_file(file_path)
```

### Adding New Database Fields

1. Update Pydantic models in `database.py`:
```python
class FolderProcessingStateResponse(BaseModel):
    # Existing fields...
    # Always add new field(s) at the end of the model to avoid breaking changes
    new_field: Optional[str] = None
```

2. Update SQLAlchemy model:
```python
class FolderProcessingStateDB(Base):
    # Existing fields...
    # Always add new field(s) at the end of the model to avoid breaking changes
    new_field = Column(String(255), nullable=True)
```

3. Create migration script:
```python
def upgrade():
    op.add_column('folder_processing_state',
                  sa.Column('new_field', sa.String(255), nullable=True))
```

### Adding New Vector Database Provider

1. Create abstraction in `vectordb.py`:
```python
class VectorDBProvider(ABC):
    @abstractmethod
    def create_client(self, config):
        pass
    
    @abstractmethod
    def add_documents(self, collection, documents):
        pass

class ChromaDBProvider(VectorDBProvider):
    # Existing implementation

class PineconeProvider(VectorDBProvider):
    # New implementation
```

2. Update configuration:
```python
# In config.py
DEFAULT_VECTORDB_PROVIDER = 'chromadb'  # or 'pinecone'
```

### Adding Metrics/Monitoring

1. Add to database schema:
```python
class ProcessingMetrics(Base):
    __tablename__ = 'processing_metrics'
    id = Column(Integer, primary_key=True)
    folder_name = Column(String(255))
    processing_time = Column(Float)
    chunks_per_second = Column(Float)
    timestamp = Column(DateTime, default=datetime.now)
```

2. Collect during processing:
```python
start_time = time.time()
# ... processing ...
elapsed = time.time() - start_time
rate = chunks_added / elapsed

store_metrics(folder_name, elapsed, rate)
```

---

## Summary Checklist

### Before Committing Code

- [ ] Code follows module responsibilities (config/database/vectordb/RagBuilder)
- [ ] All database sessions are closed (try/finally pattern)
- [ ] No hardcoded configuration values
- [ ] Type hints on all functions
- [ ] Error handling with proper logging
- [ ] Batch operations for ChromaDB (no large unbatched adds)
- [ ] State tracking (processing → completed/failed)
- [ ] Configuration uses constants from config.py
- [ ] Pydantic validation for data models
- [ ] Documentation strings on new functions

### Before Deploying

- [ ] Database migration script created
- [ ] Configuration documented in CONFIG.md
- [ ] Integration tests passing
- [ ] Performance tested with realistic data sizes
- [ ] Error scenarios tested (network failures, timeouts)
- [ ] Monitoring/logging in place
- [ ] Backup strategy for PostgreSQL data
- [ ] Resource limits configured (workers, memory)

### When Debugging Issues

1. Check logs for context (folder name, batch number)
2. Verify all services running (PostgreSQL, ChromaDB, Ollama)
3. Check database state for stuck folders
4. Monitor resource usage (RAM, CPU)
5. Test individual modules separately
6. Reduce batch size/workers to isolate issues

---

## References

- **CONFIG.md** - Configuration documentation
- **DATABASE_MIGRATION.md** - Database setup
- **VECTORDB.md** - Vector database API
- **QUICK_REFERENCE.md** - Common tasks
- **REFACTORING_SUMMARY.md** - Architecture overview

---

**Last Updated:** Based on refactoring completed during development session  
**Version:** 1.0  
**Maintainer:** Development Team
