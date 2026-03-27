"""
Database module for RAG Builder application.
Handles PostgreSQL interactions using SQLAlchemy ORM and Pydantic validation.
"""

from typing import Dict, Optional
from datetime import datetime

# SQLAlchemy imports
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, UniqueConstraint, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import IntegrityError

# Pydantic imports
from pydantic import BaseModel, Field

# SQLAlchemy Base
Base = declarative_base()


# ============================================================================
# Pydantic Models for Data Validation
# ============================================================================

class FolderProcessingStateCreate(BaseModel):
    """Pydantic model for creating a new folder processing state."""
    folder_name: str = Field(..., min_length=1, max_length=255)
    collection_name: str = Field(..., min_length=1, max_length=255)
    status: str = Field(..., pattern='^(pending|processing|completed|failed)$')
    base_directory: Optional[str] = None

    class Config:
        from_attributes = True


class FolderProcessingStateUpdate(BaseModel):
    """Pydantic model for updating folder processing state."""
    status: str = Field(..., pattern='^(pending|processing|completed|failed)$')
    chunks_count: Optional[int] = Field(default=0, ge=0)
    files_count: Optional[int] = Field(default=0, ge=0)
    last_chunk_uploaded: Optional[int] = Field(default=None, ge=0)
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class FolderProcessingStateResponse(BaseModel):
    """Pydantic model for folder processing state response."""
    id: int
    folder_name: str
    collection_name: str
    status: str
    chunks_count: int
    files_count: int
    last_chunk_uploaded: Optional[int]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]
    base_directory: Optional[str]
    is_enabled: bool = True

    class Config:
        from_attributes = True


# ============================================================================
# SQLAlchemy ORM Models
# ============================================================================

class FolderProcessingStateDB(Base):
    """SQLAlchemy model for folder processing state."""
    __tablename__ = 'folder_processing_state'

    id = Column(Integer, primary_key=True, autoincrement=True)
    folder_name = Column(String(255), nullable=False, unique=True)
    collection_name = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False)
    chunks_count = Column(Integer, default=0)
    files_count = Column(Integer, default=0)
    last_chunk_uploaded = Column(Integer, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    base_directory = Column(Text, nullable=True)
    is_enabled = Column(Boolean, default=True, nullable=False)

    __table_args__ = (
        UniqueConstraint('folder_name', name='uq_folder_name'),
    )

    def __repr__(self):
        return f"<FolderProcessingState(folder_name='{self.folder_name}', status='{self.status}', is_enabled={self.is_enabled})>"


# ============================================================================
# Database Connection and Session Management
# ============================================================================

def create_db_engine(db_config: Dict[str, str]):
    """Create SQLAlchemy engine from database configuration.
    
    Args:
        db_config: Dictionary containing database connection parameters
                  (host, port, database, user, password)
    
    Returns:
        SQLAlchemy engine instance
    """
    db_url = (
        f"postgresql://{db_config.get('user', 'postgres')}:"
        f"{db_config.get('password', 'postgres')}@"
        f"{db_config.get('host', 'localhost')}:"
        f"{db_config.get('port', 5432)}/"
        f"{db_config.get('database', 'ragbuilder')}"
    )
    return create_engine(db_url, echo=False, pool_pre_ping=True)


def get_session_factory(db_config: Dict[str, str]):
    """Get SQLAlchemy session factory.
    
    Args:
        db_config: Dictionary containing database connection parameters
    
    Returns:
        SQLAlchemy sessionmaker instance
    """
    engine = create_db_engine(db_config)
    return sessionmaker(bind=engine)


def migrate_state_table(db_config: Dict[str, str]):
    """Migrate the state table to add missing columns if needed.

    Args:
        db_config: Dictionary containing database connection parameters
    """
    engine = create_db_engine(db_config)

    with engine.connect() as conn:
        # Check if the table exists first
        result = conn.execute(text(
            """
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'folder_processing_state'
            );
            """
        ))
        table_exists = result.scalar()

        if table_exists:
            print("Checking for missing columns in folder_processing_state table...")

            # Check if last_chunk_uploaded column exists
            result = conn.execute(text(
                """
                SELECT EXISTS (
                    SELECT FROM information_schema.columns 
                    WHERE table_name = 'folder_processing_state' 
                    AND column_name = 'last_chunk_uploaded'
                );
                """
            ))
            last_chunk_exists = result.scalar()

            if not last_chunk_exists:
                print("  Migrating: Adding last_chunk_uploaded column...")
                conn.execute(text(
                    """
                    ALTER TABLE folder_processing_state 
                    ADD COLUMN last_chunk_uploaded INTEGER;
                    """
                ))
                conn.commit()
                print("  ✓ Migration complete: last_chunk_uploaded column added")
            else:
                print("  ✓ last_chunk_uploaded column already exists")

            # Check if is_enabled column exists
            result = conn.execute(text(
                """
                SELECT EXISTS (
                    SELECT FROM information_schema.columns 
                    WHERE table_name = 'folder_processing_state' 
                    AND column_name = 'is_enabled'
                );
                """
            ))
            is_enabled_exists = result.scalar()

            if not is_enabled_exists:
                print("  Migrating: Adding is_enabled column...")
                conn.execute(text(
                    """
                    ALTER TABLE folder_processing_state 
                    ADD COLUMN is_enabled BOOLEAN NOT NULL DEFAULT TRUE;
                    """
                ))
                conn.commit()
                print("  ✓ Migration complete: is_enabled column added (default: TRUE)")
            else:
                print("  ✓ is_enabled column already exists")

            print("Migration check complete!")
        else:
            print("Table does not exist yet. Will be created on first run.")


def initialize_state_table(db_config: Dict[str, str]):
    """Create the processing state table if it doesn't exist using SQLAlchemy.

    This function will:
    1. Create the table if it doesn't exist
    2. Run migrations to add any missing columns to existing tables

    Args:
        db_config: Dictionary containing database connection parameters
    """
    engine = create_db_engine(db_config)
    Base.metadata.create_all(engine)
    print("State table initialized successfully")

    # Run migrations to add any missing columns
    migrate_state_table(db_config)


def get_folder_state(db_config: Dict[str, str], folder_name: str) -> Optional[FolderProcessingStateResponse]:
    """Get the processing state of a folder using SQLAlchemy ORM.
    
    Args:
        db_config: Dictionary containing database connection parameters
        folder_name: Name of the folder to query
    
    Returns:
        FolderProcessingStateResponse if found, None otherwise
    """
    SessionFactory = get_session_factory(db_config)
    session = SessionFactory()
    try:
        state = session.query(FolderProcessingStateDB).filter_by(folder_name=folder_name).first()
        if state:
            return FolderProcessingStateResponse.model_validate(state)
        return None
    finally:
        session.close()


def update_folder_state(db_config: Dict[str, str], folder_name: str, collection_name: str, 
                        status: str, chunks_count: int = 0, files_count: int = 0, 
                        last_chunk_uploaded: int = None, error_message: str = None, 
                        base_directory: str = None):
    """Update the processing state of a folder using SQLAlchemy ORM.

    Args:
        db_config: Dictionary containing database connection parameters
        folder_name: Name of the folder
        collection_name: Name of the ChromaDB collection
        status: Processing status ('pending', 'processing', 'completed', or 'failed')
        chunks_count: Number of chunks processed
        files_count: Number of files processed
        last_chunk_uploaded: Index of the last chunk successfully uploaded (for incremental uploads)
        error_message: Error message if status is 'failed'
        base_directory: Base directory path

    Raises:
        IntegrityError: If there's a database constraint violation
        Exception: For other database errors
    """
    SessionFactory = get_session_factory(db_config)
    session = SessionFactory()
    try:
        if status == 'pending':
            # Validate with Pydantic
            state_data = FolderProcessingStateCreate(
                folder_name=folder_name,
                collection_name=collection_name,
                status=status,
                base_directory=base_directory
            )

            # Check if record exists
            existing = session.query(FolderProcessingStateDB).filter_by(folder_name=folder_name).first()

            if existing:
                # Update existing record to pending (DO NOT update is_enabled flag)
                existing.status = status
                existing.collection_name = collection_name
                if base_directory is not None:
                    existing.base_directory = base_directory
            else:
                # Create new record with pending status and is_enabled = True
                new_state = FolderProcessingStateDB(
                    folder_name=folder_name,
                    collection_name=collection_name,
                    status=status,
                    base_directory=base_directory,
                    is_enabled=True
                )
                session.add(new_state)

        elif status == 'processing':
            # Validate with Pydantic
            state_data = FolderProcessingStateCreate(
                folder_name=folder_name,
                collection_name=collection_name,
                status=status,
                base_directory=base_directory
            )

            # Check if record exists
            existing = session.query(FolderProcessingStateDB).filter_by(folder_name=folder_name).first()

            if existing:
                # Update existing record
                existing.status = status
                existing.started_at = datetime.now()
                existing.collection_name = collection_name
                existing.error_message = None
                # Update chunks_count and files_count if provided
                if chunks_count > 0:
                    existing.chunks_count = chunks_count
                if files_count > 0:
                    existing.files_count = files_count
                # Preserve last_chunk_uploaded if resuming
                if last_chunk_uploaded is not None:
                    existing.last_chunk_uploaded = last_chunk_uploaded
            else:
                # Create new record
                new_state = FolderProcessingStateDB(
                    folder_name=folder_name,
                    collection_name=collection_name,
                    status=status,
                    started_at=datetime.now(),
                    base_directory=base_directory,
                    chunks_count=chunks_count,
                    files_count=files_count,
                    last_chunk_uploaded=last_chunk_uploaded
                )
                session.add(new_state)

        elif status == 'completed':
            # Validate with Pydantic
            update_data = FolderProcessingStateUpdate(
                status=status,
                chunks_count=chunks_count,
                files_count=files_count,
                last_chunk_uploaded=last_chunk_uploaded
            )

            # Update existing record
            state = session.query(FolderProcessingStateDB).filter_by(folder_name=folder_name).first()
            if state:
                state.status = status
                state.completed_at = datetime.now()
                state.chunks_count = chunks_count
                state.files_count = files_count
                state.last_chunk_uploaded = last_chunk_uploaded
                state.error_message = None

        elif status == 'failed':
            # Validate with Pydantic
            update_data = FolderProcessingStateUpdate(
                status=status,
                error_message=error_message
            )

            # Update existing record
            state = session.query(FolderProcessingStateDB).filter_by(folder_name=folder_name).first()
            if state:
                state.status = status
                state.completed_at = datetime.now()
                state.error_message = error_message

        session.commit()
    except IntegrityError as e:
        session.rollback()
        print(f"Database integrity error: {e}")
        raise
    except Exception as e:
        session.rollback()
        print(f"Database error: {e}")
        raise
    finally:
        session.close()


def get_all_folder_states(db_config: Dict[str, str], enabled_only: bool = False) -> list[FolderProcessingStateResponse]:
    """Get all folder processing states.

    Args:
        db_config: Dictionary containing database connection parameters
        enabled_only: If True, only return folders where is_enabled=True

    Returns:
        List of FolderProcessingStateResponse objects
    """
    SessionFactory = get_session_factory(db_config)
    session = SessionFactory()
    try:
        query = session.query(FolderProcessingStateDB)
        if enabled_only:
            query = query.filter_by(is_enabled=True)
        states = query.order_by(FolderProcessingStateDB.chunks_count.asc(), FolderProcessingStateDB.status.desc()).all()
        return [FolderProcessingStateResponse.model_validate(state) for state in states]
    finally:
        session.close()


def get_enabled_folder_states(db_config: Dict[str, str]) -> list[FolderProcessingStateResponse]:
    """Get only enabled folder processing states (is_enabled=True).

    Args:
        db_config: Dictionary containing database connection parameters

    Returns:
        List of FolderProcessingStateResponse objects where is_enabled=True
    """
    return get_all_folder_states(db_config, enabled_only=True)


def delete_folder_state(db_config: Dict[str, str], folder_name: str) -> bool:
    """Delete a folder processing state.

    Args:
        db_config: Dictionary containing database connection parameters
        folder_name: Name of the folder to delete

    Returns:
        True if deleted, False if not found
    """
    SessionFactory = get_session_factory(db_config)
    session = SessionFactory()
    try:
        state = session.query(FolderProcessingStateDB).filter_by(folder_name=folder_name).first()
        if state:
            session.delete(state)
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        print(f"Database error: {e}")
        raise
    finally:
        session.close()


def delete_all_folder_states(db_config: Dict[str, str]) -> int:
    """Delete all folder processing states from the database.

    Args:
        db_config: Dictionary containing database connection parameters

    Returns:
        Number of folder states deleted
    """
    SessionFactory = get_session_factory(db_config)
    session = SessionFactory()
    try:
        count = session.query(FolderProcessingStateDB).count()
        session.query(FolderProcessingStateDB).delete()
        session.commit()
        print(f"Deleted {count} folder processing state(s) from database")
        return count
    except Exception as e:
        session.rollback()
        print(f"Database error: {e}")
        raise
    finally:
        session.close()
