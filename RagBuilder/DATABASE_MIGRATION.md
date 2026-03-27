# Database Migration Guide

## Overview
The RAG Builder application uses PostgreSQL to track the processing state of folders. This allows for incremental builds and recovery from failures.

## Files
- `database.py` - Database module containing ORM models, Pydantic validators, and database functions
- `migrate_database.py` - Migration script to create the database schema
- `db_config.json` - Sample database configuration file

## Database Schema

### Table: `folder_processing_state`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY, AUTO INCREMENT | Unique identifier |
| folder_name | VARCHAR(255) | UNIQUE, NOT NULL | Name of the folder being processed |
| collection_name | VARCHAR(255) | NOT NULL | ChromaDB collection name |
| status | VARCHAR(50) | NOT NULL | Processing status: 'processing', 'completed', or 'failed' |
| chunks_count | INTEGER | DEFAULT 0 | Number of chunks stored |
| files_count | INTEGER | DEFAULT 0 | Number of files processed |
| started_at | TIMESTAMP | NULL | When processing started |
| completed_at | TIMESTAMP | NULL | When processing completed/failed |
| error_message | TEXT | NULL | Error message if failed |
| base_directory | TEXT | NULL | Base directory path |

## Prerequisites

1. **PostgreSQL Server**
   - Install PostgreSQL 12 or higher
   - Ensure the server is running

2. **Python Dependencies**
   ```bash
   pip install sqlalchemy psycopg2-binary pydantic
   ```

## Migration Steps

### Option 1: Using Configuration File

1. **Edit the configuration file** (`db_config.json`):
   ```json
   {
     "host": "localhost",
     "port": 5432,
     "database": "ragbuilder",
     "user": "postgres",
     "password": "your_password"
   }
   ```

2. **Run the migration**:
   ```bash
   python migrate_database.py --config db_config.json
   ```

### Option 2: Using Command Line Arguments

```bash
python migrate_database.py \
  --host localhost \
  --port 5432 \
  --database ragbuilder \
  --user postgres \
  --password your_password
```

### Option 3: Using Defaults

If you're using the default PostgreSQL setup:
```bash
python migrate_database.py
```

This uses:
- Host: `localhost`
- Port: `5432`
- Database: `ragbuilder`
- User: `postgres`
- Password: `postgres`

## Migration Options

### Create Database
If the database doesn't exist, the script will prompt you to create it:
```
Database 'ragbuilder' does not exist.
Would you like to create it? (y/n): y
```

### Drop and Recreate Tables
To drop existing tables and recreate them:
```bash
python migrate_database.py --config db_config.json --drop
```

**⚠️ WARNING**: This will delete all existing data!

## Verifying the Migration

After running the migration, you should see output like:

```
Starting database migration...
Target database: ragbuilder
Host: localhost:5432

Database 'ragbuilder' exists.

Creating table 'folder_processing_state'...
State table initialized successfully.
Table created successfully.

Table: folder_processing_state
================================================================================

Columns:
  - id: INTEGER NOT NULL
  - folder_name: VARCHAR(255) NOT NULL
  - collection_name: VARCHAR(255) NOT NULL
  - status: VARCHAR(50) NOT NULL
  - chunks_count: INTEGER
  - files_count: INTEGER
  - started_at: TIMESTAMP
  - completed_at: TIMESTAMP
  - error_message: TEXT
  - base_directory: TEXT

Primary Key: id

Unique Constraints:
  - uq_folder_name: folder_name

================================================================================
Migration completed successfully!
================================================================================
```

## Manual Database Setup

If you prefer to set up the database manually:

```sql
-- Create database
CREATE DATABASE ragbuilder;

-- Connect to the database
\c ragbuilder

-- Create table
CREATE TABLE folder_processing_state (
    id SERIAL PRIMARY KEY,
    folder_name VARCHAR(255) UNIQUE NOT NULL,
    collection_name VARCHAR(255) NOT NULL,
    status VARCHAR(50) NOT NULL,
    chunks_count INTEGER DEFAULT 0,
    files_count INTEGER DEFAULT 0,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    error_message TEXT,
    base_directory TEXT,
    CONSTRAINT uq_folder_name UNIQUE (folder_name)
);
```

## Troubleshooting

### Cannot connect to database
```
Error: could not connect to server: Connection refused
```
**Solution**: Ensure PostgreSQL server is running:
```bash
# Windows
pg_ctl -D "C:\Program Files\PostgreSQL\15\data" start

# Linux/Mac
sudo systemctl start postgresql
```

### Authentication failed
```
Error: password authentication failed for user "postgres"
```
**Solution**: Check your password in the configuration. You may need to update `pg_hba.conf`.

### Database already exists
If you want to recreate the database:
```sql
-- Drop the database (will delete all data!)
DROP DATABASE ragbuilder;

-- Then run the migration script again
```

### Permission denied
```
Error: permission denied to create database
```
**Solution**: Ensure your user has CREATEDB privilege:
```sql
ALTER USER postgres CREATEDB;
```

## Using the Database Module

### In Your Code

```python
from database import (
    initialize_state_table,
    get_folder_state,
    update_folder_state,
    get_all_folder_states,
    delete_folder_state
)

# Database configuration
db_config = {
    'host': 'localhost',
    'port': 5432,
    'database': 'ragbuilder',
    'user': 'postgres',
    'password': 'postgres'
}

# Initialize database
initialize_state_table(db_config)

# Get folder state
state = get_folder_state(db_config, 'my_folder')
if state:
    print(f"Status: {state.status}")
    print(f"Chunks: {state.chunks_count}")

# Update folder state
update_folder_state(
    db_config,
    folder_name='my_folder',
    collection_name='my_collection',
    status='completed',
    chunks_count=1000,
    files_count=50
)

# Get all states
all_states = get_all_folder_states(db_config)
for state in all_states:
    print(f"{state.folder_name}: {state.status}")

# Delete a state
deleted = delete_folder_state(db_config, 'my_folder')
```

## Best Practices

1. **Backup Before Migration**: Always backup your database before running migrations with `--drop`
2. **Test First**: Run migrations on a test database before production
3. **Use Configuration Files**: Store credentials in config files, not in code
4. **Secure Passwords**: Don't commit passwords to version control
5. **Connection Pooling**: The database module uses `pool_pre_ping=True` for connection health checks

## Next Steps

After successful migration:
1. Update your `RagBuilder.py` configuration with correct database credentials
2. Run the RAG Builder application
3. Monitor the `folder_processing_state` table for processing status
