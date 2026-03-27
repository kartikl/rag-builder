# RAG Builder - Quick Reference Guide

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install chromadb sqlalchemy psycopg2-binary pydantic dask distributed
```

### 2. Setup Database
```bash
# Interactive setup (recommended)
python RagBuilder/setup_database.py

# Or using migration script
python RagBuilder/migrate_database.py --config db_config.json
```

### 3. Configure Services

**PostgreSQL** (for state tracking):
```json
{
  "host": "localhost",
  "port": 5432,
  "database": "ragbuilder",
  "user": "postgres",
  "password": "postgres"
}
```

**ChromaDB** (for vectors):
```bash
# Start ChromaDB
docker run -p 8000:8000 chromadb/chroma
```

**Ollama** (for embeddings):
```bash
# Start Ollama
ollama serve

# Pull embedding model
ollama pull nomic-embed-text
```

### 4. Run Application
```python
python RagBuilder/RagBuilder.py
```

## 📁 Project Structure

```
RagBuilder/
├── RagBuilder.py          # Main application
├── database.py            # State tracking (PostgreSQL)
├── vectordb.py            # Vector storage (ChromaDB)
├── migrate_database.py    # Database migration
├── setup_database.py      # Interactive setup
├── db_config.json         # Database config
├── DATABASE_MIGRATION.md  # Setup docs
├── VECTORDB.md            # Vector DB docs
└── REFACTORING_SUMMARY.md # Architecture overview
```

## 🔧 Common Tasks

### Check Connection Status
```python
from vectordb import create_chroma_client, check_connection
from database import initialize_state_table

# Check ChromaDB
client = create_chroma_client()
if check_connection(client):
    print("✓ ChromaDB connected")

# Check PostgreSQL
try:
    initialize_state_table(db_config)
    print("✓ PostgreSQL connected")
except Exception as e:
    print(f"✗ PostgreSQL error: {e}")
```

### Process Documents
```python
from RagBuilder import process_and_store_embeddings

collections = process_and_store_embeddings(
    base_directory="/path/to/documents",
    chunk_size=1000,
    max_workers=3,
    db_config=db_config,
    vectordb_config=vectordb_config,
    force_reprocess=False
)
```

### Query Processed Documents
```python
from vectordb import create_chroma_client, get_collection, query_collection

client = create_chroma_client()
collection = get_collection(client, "tsunami_myfolder")

results = query_collection(
    collection=collection,
    query_texts=["your search query"],
    n_results=5
)

for doc in results['documents'][0]:
    print(doc)
```

### Check Processing State
```python
from database import get_folder_state, get_all_folder_states

# Check specific folder
state = get_folder_state(db_config, "MyFolder")
if state:
    print(f"Status: {state.status}")
    print(f"Chunks: {state.chunks_count}")
    print(f"Files: {state.files_count}")

# Check all folders
all_states = get_all_folder_states(db_config)
for state in all_states:
    print(f"{state.folder_name}: {state.status} ({state.chunks_count} chunks)")
```

### Retry Failed Folders
```python
# Automatically retries failed folders
collections = process_and_store_embeddings(
    base_directory="/path/to/documents",
    db_config=db_config,
    vectordb_config=vectordb_config,
    force_reprocess=False  # False = only retry failed
)
```

### Force Reprocess Everything
```python
collections = process_and_store_embeddings(
    base_directory="/path/to/documents",
    db_config=db_config,
    vectordb_config=vectordb_config,
    force_reprocess=True  # True = reprocess everything
)
```

## ⚙️ Configuration

### Database Configuration
```python
db_config = {
    'host': 'localhost',        # PostgreSQL host
    'port': 5432,               # PostgreSQL port
    'database': 'ragbuilder',   # Database name
    'user': 'postgres',         # Username
    'password': 'postgres'      # Password
}
```

### Vector Database Configuration
```python
vectordb_config = {
    'host': 'localhost',                                    # ChromaDB host
    'port': 8000,                                           # ChromaDB port
    'embedding_model': 'nomic-embed-text',                  # Ollama model
    'embedding_url': 'http://localhost:11434/api/embeddings'  # Ollama API
}
```

### Processing Configuration
```python
process_and_store_embeddings(
    base_directory="/path/to/docs",  # Source directory
    chunk_size=1000,                 # Characters per chunk
    max_workers=3,                   # Parallel workers (folders)
    db_config=db_config,
    vectordb_config=vectordb_config,
    force_reprocess=False            # Incremental vs full
)
```

## 🐛 Troubleshooting

### PostgreSQL Connection Failed
```bash
# Check if PostgreSQL is running
sudo systemctl status postgresql

# Start PostgreSQL
sudo systemctl start postgresql

# Verify connection
psql -h localhost -U postgres -d ragbuilder
```

### ChromaDB Connection Failed
```bash
# Check if ChromaDB is running
curl http://localhost:8000/api/v1/heartbeat

# Start ChromaDB
docker run -p 8000:8000 chromadb/chroma

# Or if installed locally
chroma run --host localhost --port 8000
```

### Ollama Not Responding
```bash
# Check if Ollama is running
curl http://localhost:11434/api/version

# Start Ollama
ollama serve

# Verify model is installed
ollama list | grep nomic-embed-text

# Pull model if needed
ollama pull nomic-embed-text
```

### Timeout Errors During Processing
```python
# Reduce batch size
# In vectordb.py, modify add_documents_batch call:
chunks_added = add_documents_batch(
    collection=collection,
    documents=all_chunks,
    metadatas=all_metadatas,
    ids=all_ids,
    batch_size=5,  # Reduced from 10
    folder_name=folder_name
)
```

### Database Migration Failed
```bash
# Drop and recreate database
python migrate_database.py --config db_config.json --drop

# Or manually
psql -U postgres -c "DROP DATABASE ragbuilder;"
psql -U postgres -c "CREATE DATABASE ragbuilder;"
python migrate_database.py --config db_config.json
```

## 📊 Monitoring

### View Processing Progress
```python
from database import get_all_folder_states

states = get_all_folder_states(db_config)

processing = [s for s in states if s.status == 'processing']
completed = [s for s in states if s.status == 'completed']
failed = [s for s in states if s.status == 'failed']

print(f"Processing: {len(processing)}")
print(f"Completed: {len(completed)}")
print(f"Failed: {len(failed)}")
```

### View Collection Statistics
```python
from vectordb import create_chroma_client, list_collections, get_collection_count

client = create_chroma_client()
collections = list_collections(client)

for col in collections:
    count = get_collection_count(col)
    print(f"{col.name}: {count} documents")
```

### Check Dask Dashboard
When processing is running:
```
Dask dashboard available at: http://127.0.0.1:8787/status
```
Open this URL in your browser to monitor:
- Worker status
- Task progress
- Memory usage
- Task graphs

## 🔍 Advanced Usage

### Custom Embedding Models
```python
vectordb_config = {
    'host': 'localhost',
    'port': 8000,
    'embedding_model': 'mxbai-embed-large',  # Different model
    'embedding_url': 'http://localhost:11434/api/embeddings'
}
```

### Custom Collection Names
```python
from vectordb import create_collection_name

# Default prefix
name = create_collection_name("MyFolder")  # "tsunami_myfolder"

# Custom prefix
name = create_collection_name("MyFolder", prefix="project")  # "project_myfolder"
```

### Query with Filters
```python
from vectordb import query_collection

results = query_collection(
    collection=collection,
    query_texts=["authentication"],
    n_results=10,
    where={"folder": "CommonLibrary"},  # Metadata filter
    where_document={"$contains": "oauth"}  # Document filter
)
```

### Delete Collections
```python
from vectordb import delete_collection, delete_all_collections

# Delete specific collection
delete_collection(client, "tsunami_myfolder")

# Delete all collections (careful!)
count = delete_all_collections(client)
print(f"Deleted {count} collections")
```

## 📈 Performance Tuning

### Optimize for Speed
```python
# Increase workers (more parallel processing)
max_workers = 10  # Process 10 folders at once

# Increase batch size (if no timeouts)
batch_size = 20  # More documents per batch
```

### Optimize for Stability
```python
# Decrease workers (less memory usage)
max_workers = 2

# Decrease batch size (avoid timeouts)
batch_size = 5
```

### Optimize Chunk Size
```python
# Smaller chunks = more granular search
chunk_size = 500

# Larger chunks = more context
chunk_size = 2000
```

## 💾 Backup and Restore

### Backup Database
```bash
# Backup PostgreSQL state
pg_dump -U postgres ragbuilder > ragbuilder_backup.sql

# Restore
psql -U postgres ragbuilder < ragbuilder_backup.sql
```

### Backup ChromaDB Collections
ChromaDB data is persisted in Docker volume or local directory. Back up that directory.

```bash
# If using Docker
docker cp <container_id>:/chroma/chroma ./chroma_backup

# Restore
docker cp ./chroma_backup <container_id>:/chroma/chroma
```

## 🔐 Security Best Practices

1. **Never commit passwords** to version control
2. **Use environment variables** for credentials
3. **Restrict database access** to localhost in production
4. **Use strong passwords** for PostgreSQL
5. **Enable SSL** for database connections in production

```python
import os

db_config = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 5432)),
    'database': os.getenv('DB_NAME', 'ragbuilder'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'postgres')
}
```

## 📚 Further Reading

- `DATABASE_MIGRATION.md` - Complete database setup guide
- `VECTORDB.md` - Vector database API documentation
- `REFACTORING_SUMMARY.md` - Architecture and design decisions

## 🆘 Getting Help

1. Check troubleshooting sections in docs
2. Review error messages and stack traces
3. Check service status (PostgreSQL, ChromaDB, Ollama)
4. Verify configurations match your setup
5. Test each component individually

## ✅ Health Check Checklist

- [ ] PostgreSQL running and accessible
- [ ] ChromaDB running on port 8000
- [ ] Ollama running with nomic-embed-text model
- [ ] Database initialized (run migration)
- [ ] Correct configuration in db_config.json
- [ ] Source directory exists and has documents
- [ ] Network connectivity between services
- [ ] Sufficient disk space for embeddings
- [ ] Sufficient RAM for parallel processing
