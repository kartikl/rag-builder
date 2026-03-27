# Incremental Chunk Upload Implementation

## Overview
Modified the system to support incremental chunk uploads to ChromaDB per folder. When a folder's processing is interrupted (e.g., crash, network error), it now resumes from the last successfully uploaded chunk instead of starting from scratch.

## Changes Made

### 1. Database Schema Updates (`database.py`)

#### Added `last_chunk_uploaded` column
- **Purpose**: Tracks the index of the last successfully uploaded chunk for each folder
- **Type**: Integer (nullable)
- **Location**: `FolderProcessingStateDB` SQLAlchemy model

#### Updated Pydantic Models
- **`FolderProcessingStateUpdate`**: Added `last_chunk_uploaded` field
- **`FolderProcessingStateResponse`**: Added `last_chunk_uploaded` field

#### Modified `update_folder_state()` function
- Added `last_chunk_uploaded` parameter
- Updates this field when status is 'processing' or 'completed'
- Preserves the value when resuming an interrupted upload
- Field is set to `None` on fresh starts

### 2. Vector Database Updates (`vectordb.py`)

#### New Function: `add_documents_batch_incremental()`
- **Purpose**: Upload documents in batches with progress tracking
- **Key Features**:
  - `start_index` parameter: Specifies which chunk to start uploading from
  - `progress_callback` parameter: Function called after each successful batch
  - Resumes from any point in the upload process
  - Maintains same batching logic as original function
  - Reports progress after each batch completion

**Parameters**:
```python
def add_documents_batch_incremental(
    collection: Collection,
    documents: List[str],
    metadatas: List[Dict],
    ids: List[str],
    batch_size: int = 10,
    folder_name: str = "",
    start_index: int = 0,  # NEW: Resume point
    progress_callback = None  # NEW: Progress tracking
) -> int
```

### 3. Processing Logic Updates (`RagBuilder.py`)

#### Modified `process_single_folder()` function

**Key Changes**:

1. **Resume Detection**:
   ```python
   existing_state = get_folder_state(db_config, folder_name)
   start_chunk_index = 0
   
   if existing_state and existing_state.last_chunk_uploaded is not None:
       start_chunk_index = existing_state.last_chunk_uploaded + 1
   ```

2. **Progress Callback**:
   ```python
   def update_progress(last_uploaded_index):
       update_folder_state(
           db_config, 
           folder_name, 
           collection_name, 
           'processing',
           last_chunk_uploaded=last_uploaded_index,
           base_directory=str(folder.parent)
       )
   ```

3. **Incremental Upload**:
   - Uses `add_documents_batch_incremental()` instead of `add_documents_batch()`
   - Passes `start_index` for resuming
   - Passes `progress_callback` for tracking
   - Handles case where all chunks are already uploaded

4. **Completion Tracking**:
   - Sets `last_chunk_uploaded` to `len(all_chunks) - 1` on successful completion
   - Preserves `last_chunk_uploaded` on failure for future resume

#### Updated Imports
- Added `add_documents_batch_incremental` to vectordb imports

## How It Works

### Fresh Upload Flow
1. Folder has no existing state → `start_chunk_index = 0`
2. Process all documents and create chunks
3. Upload chunks starting from index 0
4. After each batch: Update `last_chunk_uploaded` in database
5. On completion: Set `last_chunk_uploaded = total_chunks - 1`

### Resume Flow
1. Folder has existing state with `last_chunk_uploaded = 150`
2. Set `start_chunk_index = 151` (next chunk to upload)
3. Process all documents and create chunks (same as before)
4. Upload chunks starting from index 151
5. After each batch: Update `last_chunk_uploaded` in database
6. On completion: Set `last_chunk_uploaded = total_chunks - 1`

### Failure Handling
1. Upload fails at chunk 200 (batch upload exception)
2. Database still has `last_chunk_uploaded = 190` (last successful batch)
3. Folder marked as 'failed' but `last_chunk_uploaded` preserved
4. On retry: Resume from chunk 191

## Benefits

1. **Resilience**: Network interruptions or crashes don't lose progress
2. **Efficiency**: Large folders don't need to re-upload thousands of chunks
3. **Cost Savings**: Reduces embedding API calls for already-processed chunks
4. **Progress Visibility**: Database always reflects actual upload state
5. **Automatic Resume**: No manual intervention needed to resume

## Database Migration

The new `last_chunk_uploaded` column will be automatically created by SQLAlchemy on the next run:
- Existing rows will have `NULL` for this field (treated as starting from 0)
- New processing will populate this field incrementally
- No data loss or manual migration required

## Testing Recommendations

1. **Test Resume After Crash**: 
   - Start processing a large folder
   - Kill the process mid-upload
   - Restart → Should resume from last uploaded chunk

2. **Test Already Completed**:
   - Process a folder completely
   - Run again → Should skip (already completed)

3. **Test Force Reprocess**:
   - Use `force_reprocess=True`
   - Should clear `last_chunk_uploaded` and restart from 0

4. **Test Batch Progress**:
   - Check database during upload
   - Verify `last_chunk_uploaded` updates after each batch
