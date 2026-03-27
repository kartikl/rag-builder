"""
Database initialization script for RAG Builder.
Drops all existing tables and creates fresh schema.

WARNING: This script will DELETE ALL DATA in the database!

Usage:
    python db_init.py --config config.json
    python db_init.py --host localhost --port 5432 --database ragbuilder --user postgres --password postgres
    python db_init.py --config config.json --force  # Skip confirmation prompt
"""

import argparse
import json
import sys
from pathlib import Path

# Add parent directory to path to import database module
sys.path.insert(0, str(Path(__file__).parent))

from database import (
    Base, 
    FolderProcessingStateDB, 
    create_db_engine,
    initialize_state_table
)
from sqlalchemy import inspect, text


def load_config_from_file(config_file: str) -> dict:
    """Load database configuration from JSON file.
    
    Args:
        config_file: Path to JSON configuration file
        
    Returns:
        Dictionary with database configuration
    """
    with open(config_file, 'r') as f:
        return json.load(f)


def check_database_exists(db_config: dict) -> bool:
    """Check if the database exists.
    
    Args:
        db_config: Database configuration
        
    Returns:
        True if database exists, False otherwise
    """
    # Connect to postgres database to check if target database exists
    temp_config = db_config.copy()
    target_db = temp_config.get('database', 'ragbuilder')
    temp_config['database'] = 'postgres'
    
    try:
        engine = create_db_engine(temp_config)
        with engine.connect() as conn:
            result = conn.execute(
                text(f"SELECT 1 FROM pg_database WHERE datname = '{target_db}'")
            )
            exists = result.fetchone() is not None
        engine.dispose()
        return exists
    except Exception as e:
        print(f"Error checking database existence: {e}")
        return False


def check_table_exists(db_config: dict, table_name: str) -> bool:
    """Check if a table exists in the database.
    
    Args:
        db_config: Database configuration
        table_name: Name of the table to check
        
    Returns:
        True if table exists, False otherwise
    """
    try:
        engine = create_db_engine(db_config)
        inspector = inspect(engine)
        exists = table_name in inspector.get_table_names()
        engine.dispose()
        return exists
    except Exception as e:
        print(f"Error checking table existence: {e}")
        return False


def get_table_count(db_config: dict, table_name: str) -> int:
    """Get the number of rows in a table.
    
    Args:
        db_config: Database configuration
        table_name: Name of the table
        
    Returns:
        Number of rows in the table, or 0 if table doesn't exist
    """
    try:
        engine = create_db_engine(db_config)
        with engine.connect() as conn:
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            count = result.scalar()
        engine.dispose()
        return count
    except Exception as e:
        print(f"Error getting table count: {e}")
        return 0


def drop_all_tables(db_config: dict):
    """Drop all tables in the database.
    
    Args:
        db_config: Database configuration
    """
    print("\nDropping all tables...")
    engine = create_db_engine(db_config)
    
    try:
        # Drop all tables defined in Base metadata
        Base.metadata.drop_all(engine)
        print("✓ All tables dropped successfully")
    except Exception as e:
        print(f"Error dropping tables: {e}")
        raise
    finally:
        engine.dispose()


def initialize_database(db_config: dict, force: bool = False):
    """Initialize the database by dropping and recreating all tables.
    
    Args:
        db_config: Database configuration
        force: If True, skip confirmation prompts
    """
    print("=" * 80)
    print("DATABASE INITIALIZATION")
    print("=" * 80)
    print(f"Target database: {db_config.get('database', 'ragbuilder')}")
    print(f"Host: {db_config.get('host', 'localhost')}:{db_config.get('port', 5432)}")
    print()
    
    # Check if database exists
    if not check_database_exists(db_config):
        print(f"❌ Database '{db_config.get('database', 'ragbuilder')}' does not exist.")
        print("Please create the database first using migrate_database.py or manually.")
        return False
    
    print(f"✓ Database '{db_config.get('database', 'ragbuilder')}' exists.")
    
    # Check if tables exist and get row counts
    table_name = 'folder_processing_state'
    table_exists = check_table_exists(db_config, table_name)
    
    if table_exists:
        row_count = get_table_count(db_config, table_name)
        print(f"\n⚠️  Table '{table_name}' exists with {row_count} row(s)")
    else:
        print(f"\nTable '{table_name}' does not exist.")
    
    # Confirmation prompt
    if not force:
        print("\n" + "!" * 80)
        print("WARNING: This will DROP ALL TABLES and DELETE ALL DATA!")
        print("!" * 80)
        confirm = input("\nType 'YES' to proceed: ").strip()
        
        if confirm != 'YES':
            print("\n❌ Initialization cancelled.")
            return False
    
    # Drop all tables
    try:
        drop_all_tables(db_config)
    except Exception as e:
        print(f"\n❌ Failed to drop tables: {e}")
        return False
    
    # Create fresh tables
    print("\nCreating fresh tables...")
    try:
        initialize_state_table(db_config)
        print("✓ Tables created successfully")
    except Exception as e:
        print(f"\n❌ Failed to create tables: {e}")
        return False
    
    # Verify table creation
    if check_table_exists(db_config, table_name):
        row_count = get_table_count(db_config, table_name)
        print(f"✓ Table '{table_name}' verified ({row_count} rows)")
    else:
        print(f"❌ Failed to verify table '{table_name}'")
        return False
    
    print("\n" + "=" * 80)
    print("✓ DATABASE INITIALIZATION COMPLETE")
    print("=" * 80)
    return True


def main():
    """Main function to run the initialization script."""
    parser = argparse.ArgumentParser(
        description='Database initialization script for RAG Builder - DROPS ALL TABLES',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
⚠️  WARNING: This script will DELETE ALL DATA in the database!

Examples:
  # Using configuration file (with confirmation)
  python db_init.py --config config.json
  
  # Using command line arguments (with confirmation)
  python db_init.py --host localhost --port 5432 --database ragbuilder --user postgres --password postgres
  
  # Skip confirmation prompt (DANGEROUS!)
  python db_init.py --config config.json --force
        """
    )
    
    # Configuration file option
    parser.add_argument('--config', type=str, help='Path to JSON configuration file')
    
    # Individual connection parameters
    parser.add_argument('--host', type=str, default='localhost', help='Database host (default: localhost)')
    parser.add_argument('--port', type=int, default=5432, help='Database port (default: 5432)')
    parser.add_argument('--database', type=str, default='ragbuilder', help='Database name (default: ragbuilder)')
    parser.add_argument('--user', type=str, default='postgres', help='Database user (default: postgres)')
    parser.add_argument('--password', type=str, default='postgres', help='Database password (default: postgres)')
    
    # Force option to skip confirmation
    parser.add_argument('--force', action='store_true', help='Skip confirmation prompt (DANGEROUS!)')
    
    args = parser.parse_args()
    
    # Load configuration
    if args.config:
        print(f"Loading configuration from {args.config}")
        db_config = load_config_from_file(args.config)
    else:
        db_config = {
            'host': args.host,
            'port': args.port,
            'database': args.database,
            'user': args.user,
            'password': args.password
        }
    
    try:
        success = initialize_database(db_config, force=args.force)
        if not success:
            sys.exit(1)
    except Exception as e:
        print(f"\n❌ Initialization failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
