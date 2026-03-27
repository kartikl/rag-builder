"""
FastAPI application for RAG Builder.
Provides REST API endpoints for monitoring folder processing states.

Usage:
    # Run the API server
    uvicorn api:app --reload --host 0.0.0.0 --port 8080
    
    # Or run directly
    python api.py
"""

import sys
from pathlib import Path
from typing import List, Optional, Dict
from datetime import datetime

# Add parent directory to path to import modules
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Import database functions
from database import (
    get_folder_state,
    get_all_folder_states,
    FolderProcessingStateResponse
)

# Import configuration
from config import DEFAULT_DB_CONFIG

# ============================================================================
# FastAPI Application Setup
# ============================================================================

app = FastAPI(
    title="RAG Builder API",
    description="REST API for managing and monitoring folder processing states",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"]
)

# Add logging middleware for debugging
@app.middleware("http")
async def log_requests(request, call_next):
    import time
    start_time = time.time()

    print(f"Incoming request: {request.method} {request.url.path}")
    print(f"Headers: {dict(request.headers)}")

    response = await call_next(request)

    process_time = time.time() - start_time
    print(f"Completed in {process_time:.2f}s with status {response.status_code}")

    return response

# ============================================================================
# Database Configuration
# ============================================================================

# Load database configuration
# You can override this by setting environment variables or loading from config file
DB_CONFIG = DEFAULT_DB_CONFIG.copy()

# ============================================================================
# Pydantic Models for API Responses
# ============================================================================

class FolderStateResponse(BaseModel):
    """Response model for folder state."""
    id: int
    folder_name: str
    collection_name: str
    status: str
    chunks_count: int
    files_count: int
    last_chunk_uploaded: Optional[int] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    base_directory: Optional[str] = None
    is_enabled: bool = True

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "folder_name": "Automation",
                "collection_name": "tsunami_automation",
                "status": "completed",
                "chunks_count": 150,
                "files_count": 25,
                "last_chunk_uploaded": 149,
                "started_at": "2024-01-15T10:30:00",
                "completed_at": "2024-01-15T10:45:00",
                "error_message": None,
                "base_directory": "/path/to/base",
                "is_enabled": True
            }
        }


class FolderStatesListResponse(BaseModel):
    """Response model for list of folder states."""
    total: int
    filtered: int
    states: List[FolderStateResponse]

    class Config:
        json_schema_extra = {
            "example": {
                "total": 10,
                "filtered": 3,
                "states": [
                    {
                        "id": 1,
                        "folder_name": "Automation",
                        "collection_name": "tsunami_automation",
                        "status": "completed",
                        "chunks_count": 150,
                        "files_count": 25,
                        "last_chunk_uploaded": 149,
                        "started_at": "2024-01-15T10:30:00",
                        "completed_at": "2024-01-15T10:45:00",
                        "error_message": None,
                        "base_directory": "/path/to/base"
                    }
                ]
            }
        }


class StatusSummary(BaseModel):
    """Summary of folder processing states by status."""
    total: int
    statuses: Dict[str, int]  # Dynamic dictionary of status -> count

    class Config:
        json_schema_extra = {
            "example": {
                "total": 10,
                "statuses": {
                    "processing": 2,
                    "completed": 7,
                    "failed": 1
                }
            }
        }


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint - API information."""
    return {
        "name": "RAG Builder API",
        "version": "1.0.0",
        "description": "REST API for managing folder processing states",
        "endpoints": {
            "GET /api/folders": "Get all folder states (with filtering support)",
            "GET /api/folders/{folder_name}": "Get specific folder state",
            "GET /api/folders/summary": "Get status summary",
            "GET /api/folder_states": "Get distinct status values",
            "GET /api/health": "Health check",
            "GET /api/test": "Test endpoint"
        }
    }


@app.get("/api/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/test", tags=["Health"])
async def test_endpoint():
    """Simple test endpoint to verify API connectivity."""
    return {
        "message": "API is working!",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/folders", response_model=FolderStatesListResponse, tags=["Folders"])
async def get_folders(
    status: Optional[str] = Query(
        None,
        description="Filter by status (pending, processing, completed, failed)",
        regex="^(pending|processing|completed|failed)$"
    ),
    folder_name: Optional[str] = Query(
        None,
        description="Filter by folder name (partial match)"
    ),
    enabled_only: Optional[bool] = Query(
        False,
        description="If true, only return folders where is_enabled=true"
    ),
    limit: Optional[int] = Query(
        None,
        description="Limit number of results",
        ge=1
    )
):
    """
    Get all folder processing states with optional filtering.

    **Query Parameters:**
    - **status**: Filter by processing status (pending, processing, completed, failed)
    - **folder_name**: Filter by folder name (partial match, case-insensitive)
    - **enabled_only**: If true, only return enabled folders (is_enabled=true)
    - **limit**: Limit the number of results returned

    **Returns:**
    - List of folder states matching the filters
    - Total count of all folders
    - Count of filtered results
    """
    try:
        # Get all folder states (with optional enabled_only filter)
        all_states = get_all_folder_states(DB_CONFIG, enabled_only=enabled_only)
        total_count = len(all_states)
        
        # Apply filters
        filtered_states = all_states
        
        # Filter by status
        if status:
            filtered_states = [
                state for state in filtered_states 
                if state.status == status
            ]
        
        # Filter by folder name (partial match, case-insensitive)
        if folder_name:
            filtered_states = [
                state for state in filtered_states 
                if folder_name.lower() in state.folder_name.lower()
            ]
        
        # Apply limit
        if limit:
            filtered_states = filtered_states[:limit]
        
        # Convert to response models
        response_states = [
            FolderStateResponse.model_validate(state)
            for state in filtered_states
        ]
        
        return FolderStatesListResponse(
            total=total_count,
            filtered=len(response_states),
            states=response_states
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve folder states: {str(e)}"
        )


@app.get("/api/folders/summary", response_model=StatusSummary, tags=["Folders"])
async def get_status_summary(
    enabled_only: Optional[bool] = Query(
        False,
        description="If true, only count folders where is_enabled=true"
    )
):
    """
    Get a summary of folder processing states grouped by status.

    **Query Parameters:**
    - **enabled_only**: If true, only count enabled folders (is_enabled=true)

    **Returns:**
    - Total count of all folders
    - Count of folders for each status (pending, processing, completed, failed)
    """
    try:
        all_states = get_all_folder_states(DB_CONFIG, enabled_only=enabled_only)

        # Initialize all possible statuses with 0
        status_counts = {
            'pending': 0,
            'processing': 0,
            'completed': 0,
            'failed': 0
        }

        # Count actual statuses from database
        for state in all_states:
            status = state.status
            if status in status_counts:
                status_counts[status] += 1
            else:
                # Handle any unexpected status values
                status_counts[status] = status_counts.get(status, 0) + 1

        return StatusSummary(
            total=len(all_states),
            statuses=status_counts
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve status summary: {str(e)}"
        )


@app.get("/api/folders/{folder_name}", response_model=FolderStateResponse, tags=["Folders"])
async def get_folder(folder_name: str):
    """
    Get the processing state of a specific folder.

    **Path Parameters:**
    - **folder_name**: Name of the folder to query

    **Returns:**
    - Folder processing state details

    **Raises:**
    - 404: If folder not found
    """
    try:
        state = get_folder_state(DB_CONFIG, folder_name)

        if state is None:
            raise HTTPException(
                status_code=404,
                detail=f"Folder '{folder_name}' not found"
            )

        return FolderStateResponse.model_validate(state)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve folder state: {str(e)}"
        )


@app.get("/api/folder_states", response_model=List[str], tags=["Folders"])
async def get_all_folder_states_endpoint():
    """
    Get all distinct folder status values.

    This endpoint returns a list of unique status values that exist in the database.
    Useful for populating dropdown filters or understanding what statuses are in use.

    **Returns:**
    - List of distinct status values (e.g., ["processing", "completed", "failed"])

    **Example Response:**
    ```json
    ["processing", "completed", "failed"]
    ```
    """
    try:
        # Get all folder states from database
        all_states = get_all_folder_states(DB_CONFIG)

        # Extract unique status values
        distinct_statuses = list(set(state.status for state in all_states))

        # Sort for consistent ordering
        distinct_statuses.sort()

        return distinct_statuses

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve folder states: {str(e)}"
        )


# ============================================================================
# Error Handlers
# ============================================================================

@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Custom 404 handler."""
    return JSONResponse(
        status_code=404,
        content={
            "error": "Not Found",
            "message": str(exc.detail) if hasattr(exc, 'detail') else "Resource not found",
            "path": str(request.url)
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """Custom 500 handler."""
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": str(exc.detail) if hasattr(exc, 'detail') else "An internal error occurred",
            "path": str(request.url)
        }
    )


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    print("=" * 80)
    print("RAG Builder API Server")
    print("=" * 80)
    print(f"Database: {DB_CONFIG.get('database', 'ragbuilder')}")
    print(f"Host: {DB_CONFIG.get('host', 'localhost')}:{DB_CONFIG.get('port', 5432)}")
    print("=" * 80)
    print("\nStarting server...")
    print("API Documentation: http://localhost:8080/docs")
    print("Alternative Docs: http://localhost:8080/redoc")
    print("=" * 80)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8080,
        log_level="info"
    )
