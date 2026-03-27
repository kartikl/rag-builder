"""
Database migration script for RAG Builder.
Creates the initial database schema for folder processing state tracking.

Usage:
    python migrate_database.py --config config.json
    python migrate_database.py --host localhost --port 5432 --database ragbuilder --user postgres --password postgres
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


def create_database(db_config: dict):
    """Create the database if it doesn't exist.
    
    Args:
        db_config: Database configuration
    """
    temp_config = db_config.copy()
    target_db = temp_config.get('database', 'ragbuilder')
    temp_config['database'] = 'postgres'
    
    try:
        engine = create_db_engine(temp_config)
        
        # Need to use isolation_level AUTOCOMMIT for CREATE DATABASE
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            conn.execute(text(f"CREATE DATABASE {target_db}"))
            print(f"Database '{target_db}' created successfully")
        
        engine.dispose()
    except Exception as e:
        print(f"Error creating database: {e}")
        raise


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


def get_table_info(db_config: dict, table_name: str):
    """Get information about a table's structure.
    
    Args:
        db_config: Database configuration
        table_name: Name of the table
    """
    engine = create_db_engine(db_config)
    inspector = inspect(engine)
    
    print(f"\nTable: {table_name}")
    print("=" * 80)
    
    # Get columns
    print("\nColumns:")
    for column in inspector.get_columns(table_name):
        nullable = "NULL" if column['nullable'] else "NOT NULL"
        default = f" DEFAULT {column['default']}" if column['default'] else ""
        print(f"  - {column['name']}: {column['type']} {nullable}{default}")
    
    # Get primary keys
    pk = inspector.get_pk_constraint(table_name)
    if pk and pk['constrained_columns']:
        print(f"\nPrimary Key: {', '.join(pk['constrained_columns'])}")
    
    # Get unique constraints
    unique_constraints = inspector.get_unique_constraints(table_name)
    if unique_constraints:
        print("\nUnique Constraints:")
        for uc in unique_constraints:
            print(f"  - {uc['name']}: {', '.join(uc['column_names'])}")
    
    # Get indexes
    indexes = inspector.get_indexes(table_name)
    if indexes:
        print("\nIndexes:")
        for idx in indexes:
            unique = "UNIQUE" if idx['unique'] else ""
            print(f"  - {idx['name']} {unique}: {', '.join(idx['column_names'])}")
    
    engine.dispose()


def check_column_exists(db_config: dict, table_name: str, column_name: str) -> bool:
    """Check if a column exists in a table.

    Args:
        db_config: Database configuration
        table_name: Name of the table
        column_name: Name of the column

    Returns:
        True if column exists, False otherwise
    """
    try:
        engine = create_db_engine(db_config)
        with engine.connect() as conn:
            result = conn.execute(
                text(
                    f"""SELECT EXISTS (
                        SELECT FROM information_schema.columns 
                        WHERE table_name = '{table_name}' 
                        AND column_name = '{column_name}'
                    );"""
                )
            )
            exists = result.scalar()
        engine.dispose()
        return exists
    except Exception as e:
        print(f"Error checking column existence: {e}")
        return False


def get_table_row_count(db_config: dict, table_name: str) -> int:
    """Get the number of rows in a table.

    Args:
        db_config: Database configuration
        table_name: Name of the table

    Returns:
        Number of rows, or 0 if error
    """
    try:
        engine = create_db_engine(db_config)
        with engine.connect() as conn:
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            count = result.scalar()
        engine.dispose()
        return count
    except Exception as e:
        print(f"Error getting row count: {e}")
        return 0


def check_schema_completeness(db_config: dict, table_name: str) -> dict:
    """Check if all required columns exist in the table.

    Args:
        db_config: Database configuration
        table_name: Name of the table

    Returns:
        Dictionary with 'complete' (bool) and 'missing_columns' (list)
    """
    required_columns = [
        'id',
        'folder_name',
        'collection_name',
        'status',
        'chunks_count',
        'files_count',
        'last_chunk_uploaded',
        'started_at',
        'completed_at',
        'error_message',
        'base_directory',
        'is_enabled'
    ]

    missing = []
    for column in required_columns:
        if not check_column_exists(db_config, table_name, column):
            missing.append(column)

    return {
        'complete': len(missing) == 0,
        'missing_columns': missing,
        'total_columns': len(required_columns),
        'existing_columns': len(required_columns) - len(missing)
    }


def run_migration(db_config: dict, drop_existing: bool = False, migrate_existing: bool = False):
    """Run the database migration.

    Args:
        db_config: Database configuration
        drop_existing: If True, drop existing tables before creating (first-time initialization)
        migrate_existing: If True, run migrations on existing tables to add missing columns
    """
    print("Starting database migration...")
    print(f"Target database: {db_config.get('database', 'ragbuilder')}")
    print(f"Host: {db_config.get('host', 'localhost')}:{db_config.get('port', 5432)}")
    print()

    # Check if database exists
    if not check_database_exists(db_config):
        print(f"Database '{db_config.get('database', 'ragbuilder')}' does not exist.")
        create = input("Would you like to create it? (y/n): ").lower().strip()
        if create == 'y':
            create_database(db_config)
        else:
            print("Migration cancelled.")
            return
    else:
        print(f"Database '{db_config.get('database', 'ragbuilder')}' exists.")

    # Check if table exists
    table_name = 'folder_processing_state'
    table_exists = check_table_exists(db_config, table_name)

    if table_exists:
        row_count = get_table_row_count(db_config, table_name)
        print(f"\nTable '{table_name}' already exists with {row_count} row(s).")

        # Check schema completeness
        schema_check = check_schema_completeness(db_config, table_name)
        print(f"Schema status: {schema_check['existing_columns']}/{schema_check['total_columns']} columns present")

        if not schema_check['complete']:
            print(f"⚠ Missing columns: {', '.join(schema_check['missing_columns'])}")

        if drop_existing:
            print("\n" + "!" * 80)
            print("WARNING: This will DROP the existing table and DELETE ALL DATA!")
            print("!" * 80)
            confirm = input("\nType 'YES' to proceed: ").strip()

            if confirm != 'YES':
                print("\nOperation cancelled.")
                return

            print("\nDropping existing table...")
            engine = create_db_engine(db_config)
            Base.metadata.drop_all(engine)
            engine.dispose()
            print("Table dropped.")

            # Create fresh table
            print(f"\nCreating table '{table_name}' with fresh schema...")
            initialize_state_table(db_config)
            print("Table created successfully.")

        elif migrate_existing:
            print("\nRunning migrations on existing table...")

            # Import migrate_state_table from database module
            from database import migrate_state_table

            # Check what needs to be migrated
            needs_migration = False
            missing_columns = []

            if not check_column_exists(db_config, table_name, 'last_chunk_uploaded'):
                missing_columns.append('last_chunk_uploaded')
                needs_migration = True

            if not check_column_exists(db_config, table_name, 'is_enabled'):
                missing_columns.append('is_enabled')
                needs_migration = True

            if needs_migration:
                print(f"  Missing columns: {', '.join(missing_columns)}")
                migrate_state_table(db_config)
                print("\nMigrations completed successfully.")
            else:
                print("  ✓ All columns present, no migration needed.")

        else:
            print("Table already exists. Use:")
            print("  --drop    : Drop and recreate table (DELETES ALL DATA)")
            print("  --migrate : Add missing columns to existing table (preserves data)")
            get_table_info(db_config, table_name)
            return
    else:
        # Table doesn't exist - create it
        print(f"\nTable '{table_name}' does not exist.")
        print(f"Creating table '{table_name}'...")
        initialize_state_table(db_config)
        print("Table created successfully.")

    # Display table structure
    get_table_info(db_config, table_name)

    print("\n" + "=" * 80)
    print("Migration completed successfully!")
    print("=" * 80)


def main():
    """Main function to run the migration script."""
    parser = argparse.ArgumentParser(
        description='Database migration script for RAG Builder',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # First-time setup (create tables)
  python migrate_database.py --config config.json

  # Using command line arguments
  python migrate_database.py --host localhost --port 5432 --database ragbuilder --user postgres --password postgres

  # Migrate existing tables (add missing columns, preserves data)
  python migrate_database.py --config config.json --migrate

  # Drop and recreate tables (DELETES ALL DATA)
  python migrate_database.py --config config.json --drop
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
    
    # Migration options
    parser.add_argument('--drop', action='store_true', help='Drop existing tables and recreate (DELETES ALL DATA)')
    parser.add_argument('--migrate', action='store_true', help='Run migrations on existing tables to add missing columns (preserves data)')

    args = parser.parse_args()

    # Validate that --drop and --migrate are not both specified
    if args.drop and args.migrate:
        parser.error("Cannot specify both --drop and --migrate. Choose one.")
    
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
        run_migration(db_config, drop_existing=args.drop, migrate_existing=args.migrate)
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
