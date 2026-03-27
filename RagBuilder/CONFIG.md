# Configuration Module Documentation

## Overview
The `config.py` module centralizes all configuration constants, default settings, and file type definitions for the RAG Builder application. This provides a single source of truth for configuration values and makes it easy to modify settings without changing business logic.

## Why Configuration Module?

### Benefits:
1. **Single Source of Truth** - All configuration in one place
2. **Easy Customization** - Modify settings without touching code
3. **Default Values** - Sensible defaults for quick starts
4. **Type Safety** - Constants with type hints
5. **Maintainability** - Easy to find and update settings

## Configuration Sections

### 1. File Processing Configuration

#### `FILE_TYPES`
List of file extensions to process.

**Type:** `List[str]`

**Included File Types:**
- **Source Code**: `.cs`, `.cpp`, `.c`, `.h`, `.py`, `.js`, `.html`, `.css`
- **Documents**: `.txt`, `.md`, `.pdf`, `.docx`, `.doc`
- **Data**: `.json`, `.xml`, `.csv`, `.xls`, `.xlsx`
- **Configuration**: `.config`, `.settings`, `.props`, `.targets`
- **Project Files**: `.csproj`, `.sln`, `.vcxproj`, `.proj`
- And many more...

**Usage:**
```python
from config import FILE_TYPES

# Use in file processing
if file_extension in FILE_TYPES:
    process_file(file_path)
```

**Customization:**
```python
# Add custom file types
from config import FILE_TYPES

CUSTOM_FILE_TYPES = FILE_TYPES + [".custom", ".special"]
```

### 2. Database Configuration

#### `DEFAULT_DB_CONFIG`
Default PostgreSQL connection settings.

**Type:** `Dict[str, any]`

**Default Values:**
```python
{
    'host': 'localhost',
    'port': 5432,
    'database': 'ragbuilder',
    'user': 'postgres',
    'password': 'postgres'
}
```

**Usage:**
```python
from config import DEFAULT_DB_CONFIG

# Use defaults
db_config = DEFAULT_DB_CONFIG.copy()

# Override specific values
db_config['password'] = 'my_secure_password'
db_config['host'] = '192.168.1.100'
```

**Helper Function:**
```python
from config import get_db_config

# Get defaults
config = get_db_config()

# Get with overrides
config = get_db_config({'password': 'secure_pass'})
```

### 3. Vector Database Configuration

#### `DEFAULT_VECTORDB_CONFIG`
Default ChromaDB and Ollama settings.

**Type:** `Dict[str, any]`

**Default Values:**
```python
{
    'host': 'localhost',
    'port': 8000,
    'embedding_model': 'nomic-embed-text',
    'embedding_url': 'http://localhost:11434/api/embeddings'
}
```

**Usage:**
```python
from config import DEFAULT_VECTORDB_CONFIG

# Use defaults
vectordb_config = DEFAULT_VECTORDB_CONFIG.copy()

# Use different model
vectordb_config['embedding_model'] = 'mxbai-embed-large'
```

**Helper Function:**
```python
from config import get_vectordb_config

# Get defaults
config = get_vectordb_config()

# Get with overrides
config = get_vectordb_config({'embedding_model': 'all-minilm'})
```

### 4. Processing Configuration

#### Text Chunking Settings

**`DEFAULT_CHUNK_SIZE`**: `1000` (characters)
- Size of each text chunk for embedding

**`DEFAULT_CHUNK_OVERLAP`**: `200` (characters)
- Overlap between consecutive chunks

**Usage:**
```python
from config import DEFAULT_CHUNK_SIZE, DEFAULT_CHUNK_OVERLAP

chunks = chunk_text(text, chunk_size=DEFAULT_CHUNK_SIZE, overlap=DEFAULT_CHUNK_OVERLAP)
```

#### Batch Processing Settings

**`DEFAULT_BATCH_SIZE`**: `10`
- Number of chunks to process per batch (avoids timeouts)

**`DEFAULT_MAX_WORKERS`**: `3`
- Number of parallel Dask workers

**Usage:**
```python
from config import DEFAULT_BATCH_SIZE, DEFAULT_MAX_WORKERS

collections = process_and_store_embeddings(
    directory,
    max_workers=DEFAULT_MAX_WORKERS
)
```

#### Collection Naming

**`DEFAULT_COLLECTION_PREFIX`**: `"tsunami"`
- Prefix for ChromaDB collection names

**Usage:**
```python
from config import DEFAULT_COLLECTION_PREFIX

collection_name = f"{DEFAULT_COLLECTION_PREFIX}_{folder_name}"
```

### 5. Application Settings

#### Logging

**`VERBOSE_LOGGING`**: `True`
- Enable detailed logging output

#### Retry Settings

**`MAX_RETRIES`**: `3`
- Maximum retry attempts for failed operations

**`RETRY_DELAY`**: `5` (seconds)
- Delay between retry attempts

#### File Size Limits

**`MAX_FILE_SIZE`**: `104857600` (100 MB)
- Maximum file size to process

## Helper Functions

### `get_db_config(custom_config=None)`
Get database configuration with optional overrides.

**Parameters:**
- `custom_config` (dict, optional): Override values

**Returns:** Merged configuration dictionary

**Example:**
```python
from config import get_db_config

# Use defaults
config = get_db_config()

# Override password
config = get_db_config({'password': 'new_password'})

# Override multiple values
config = get_db_config({
    'host': '192.168.1.100',
    'password': 'secure_pass',
    'database': 'my_ragbuilder'
})
```

### `get_vectordb_config(custom_config=None)`
Get vector database configuration with optional overrides.

**Parameters:**
- `custom_config` (dict, optional): Override values

**Returns:** Merged configuration dictionary

**Example:**
```python
from config import get_vectordb_config

# Use different model
config = get_vectordb_config({'embedding_model': 'mxbai-embed-large'})

# Use remote Ollama server
config = get_vectordb_config({
    'embedding_url': 'http://ollama-server:11434/api/embeddings'
})
```

### `validate_config(config, config_type='db')`
Validate configuration dictionary.

**Parameters:**
- `config` (dict): Configuration to validate
- `config_type` (str): Type of config ('db' or 'vectordb')

**Returns:** `True` if valid

**Raises:** `ValueError` if invalid

**Example:**
```python
from config import validate_config

db_config = {
    'host': 'localhost',
    'port': 5432,
    'database': 'ragbuilder',
    'user': 'postgres',
    'password': 'postgres'
}

try:
    validate_config(db_config, 'db')
    print("Configuration is valid")
except ValueError as e:
    print(f"Invalid configuration: {e}")
```

## Usage Examples

### Basic Usage with Defaults

```python
from config import DEFAULT_DB_CONFIG, DEFAULT_VECTORDB_CONFIG
from RagBuilder import process_and_store_embeddings

# Use all defaults
collections = process_and_store_embeddings(
    base_directory="/path/to/docs",
    db_config=DEFAULT_DB_CONFIG.copy(),
    vectordb_config=DEFAULT_VECTORDB_CONFIG.copy()
)
```

### Custom Configuration

```python
from config import get_db_config, get_vectordb_config

# Customize database
db_config = get_db_config({
    'host': '192.168.1.100',
    'password': 'my_secure_password'
})

# Customize vector database
vectordb_config = get_vectordb_config({
    'embedding_model': 'mxbai-embed-large',
    'port': 9000
})

collections = process_and_store_embeddings(
    base_directory="/path/to/docs",
    db_config=db_config,
    vectordb_config=vectordb_config
)
```

### Environment-Based Configuration

```python
import os
from config import get_db_config, get_vectordb_config

# Load from environment variables
db_config = get_db_config({
    'host': os.getenv('DB_HOST', 'localhost'),
    'password': os.getenv('DB_PASSWORD', 'postgres'),
    'database': os.getenv('DB_NAME', 'ragbuilder')
})

vectordb_config = get_vectordb_config({
    'host': os.getenv('CHROMA_HOST', 'localhost'),
    'port': int(os.getenv('CHROMA_PORT', 8000))
})
```

### File Types Customization

```python
from config import FILE_TYPES

# Add custom types
CUSTOM_TYPES = FILE_TYPES + [".log", ".trace"]

# Or create completely custom list
MY_FILE_TYPES = [".txt", ".md", ".pdf", ".docx"]

documents = read_files_from_directory("/path", file_types=MY_FILE_TYPES)
```

## Configuration File Approach

For production deployments, consider using a configuration file:

### `app_config.json`
```json
{
  "database": {
    "host": "db.example.com",
    "port": 5432,
    "database": "production_ragbuilder",
    "user": "ragbuilder_user",
    "password": "secure_password"
  },
  "vectordb": {
    "host": "chroma.example.com",
    "port": 8000,
    "embedding_model": "nomic-embed-text",
    "embedding_url": "http://ollama.example.com:11434/api/embeddings"
  },
  "processing": {
    "chunk_size": 1500,
    "chunk_overlap": 300,
    "batch_size": 5,
    "max_workers": 5
  }
}
```

### Loading Configuration File

```python
import json
from config import DEFAULT_DB_CONFIG, DEFAULT_VECTORDB_CONFIG

def load_config(config_file='app_config.json'):
    """Load configuration from JSON file."""
    with open(config_file, 'r') as f:
        config = json.load(f)
    
    db_config = DEFAULT_DB_CONFIG.copy()
    db_config.update(config.get('database', {}))
    
    vectordb_config = DEFAULT_VECTORDB_CONFIG.copy()
    vectordb_config.update(config.get('vectordb', {}))
    
    processing_config = config.get('processing', {})
    
    return db_config, vectordb_config, processing_config

# Use it
db_config, vectordb_config, processing = load_config()

collections = process_and_store_embeddings(
    base_directory="/path/to/docs",
    chunk_size=processing.get('chunk_size', DEFAULT_CHUNK_SIZE),
    max_workers=processing.get('max_workers', DEFAULT_MAX_WORKERS),
    db_config=db_config,
    vectordb_config=vectordb_config
)
```

## Best Practices

### 1. Never Hardcode Credentials
```python
# ❌ Bad
db_config = {'password': 'mypassword123'}

# ✅ Good
db_config = {'password': os.getenv('DB_PASSWORD')}
```

### 2. Always Copy Defaults
```python
# ❌ Bad - modifies the constant
DEFAULT_DB_CONFIG['password'] = 'newpass'

# ✅ Good - creates a copy
db_config = DEFAULT_DB_CONFIG.copy()
db_config['password'] = 'newpass'
```

### 3. Validate Configuration
```python
from config import validate_config

config = get_custom_config()
validate_config(config, 'db')  # Raises error if invalid
```

### 4. Use Helper Functions
```python
# ❌ Verbose
config = DEFAULT_DB_CONFIG.copy()
config.update({'password': 'newpass'})

# ✅ Concise
config = get_db_config({'password': 'newpass'})
```

### 5. Document Custom Settings
```python
# Document why you're changing defaults
custom_config = get_vectordb_config({
    'batch_size': 5  # Reduced due to Ollama timeout issues on slow network
})
```

## Modifying Configuration

To modify default configuration:

1. **For Development**: Edit `config.py` directly
2. **For Production**: Use environment variables or config files
3. **For Testing**: Override with test-specific values

```python
# Testing
def test_processing():
    test_config = get_db_config({
        'database': 'test_ragbuilder',
        'password': 'test_password'
    })
    
    process_and_store_embeddings(
        "/test/data",
        db_config=test_config
    )
```

## Performance Tuning via Configuration

### For Speed
```python
from config import get_db_config, get_vectordb_config

config = {
    'chunk_size': 2000,      # Larger chunks
    'batch_size': 20,        # More per batch
    'max_workers': 10        # More parallel workers
}
```

### For Stability
```python
config = {
    'chunk_size': 500,       # Smaller chunks
    'batch_size': 5,         # Fewer per batch
    'max_workers': 2         # Fewer parallel workers
}
```

### For Memory Optimization
```python
config = {
    'chunk_size': 800,
    'batch_size': 5,
    'max_workers': 2,
    'max_file_size': 50 * 1024 * 1024  # 50MB limit
}
```

## Summary

The `config.py` module provides:
- ✅ Centralized configuration management
- ✅ Sensible defaults for quick starts
- ✅ Easy customization via helper functions
- ✅ Type-safe constants
- ✅ Validation capabilities
- ✅ Environment-based configuration support
- ✅ Performance tuning options

For more information, see:
- `QUICK_REFERENCE.md` - Quick start guide
- `REFACTORING_SUMMARY.md` - Architecture overview
