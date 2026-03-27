"""
Quick Start Script for Database Setup

This script provides an interactive way to set up the RAG Builder database.
"""

import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from database import initialize_state_table, get_all_folder_states
from migrate_database import check_database_exists, create_database, run_migration


def quick_setup():
    """Interactive setup for RAG Builder database."""
    print("=" * 80)
    print("RAG Builder - Database Quick Setup")
    print("=" * 80)
    print()
    
    # Get database configuration
    print("Please provide database connection details:")
    print("(Press Enter to use default values)")
    print()
    
    host = input("Host [localhost]: ").strip() or "localhost"
    port = input("Port [5432]: ").strip() or "5432"
    database = input("Database name [ragbuilder]: ").strip() or "ragbuilder"
    user = input("Username [postgres]: ").strip() or "postgres"
    password = input("Password [postgres]: ").strip() or "postgres"
    
    db_config = {
        'host': host,
        'port': int(port),
        'database': database,
        'user': user,
        'password': password
    }
    
    print()
    print("=" * 80)
    print("Configuration Summary:")
    print("=" * 80)
    print(f"Host:     {db_config['host']}")
    print(f"Port:     {db_config['port']}")
    print(f"Database: {db_config['database']}")
    print(f"User:     {db_config['user']}")
    print("=" * 80)
    print()
    
    # Confirm
    confirm = input("Proceed with setup? (y/n): ").strip().lower()
    if confirm != 'y':
        print("Setup cancelled.")
        return
    
    print()
    
    try:
        # Run migration
        run_migration(db_config, drop_existing=False)
        
        print()
        print("✅ Setup completed successfully!")
        print()
        print("Next steps:")
        print("1. Update your RagBuilder.py with these database credentials")
        print("2. Run your RAG Builder application")
        print()
        print("To view the database configuration, check db_config.json")
        
        # Save configuration
        import json
        config_file = Path(__file__).parent / 'db_config.json'
        with open(config_file, 'w') as f:
            json.dump(db_config, f, indent=2)
        print(f"Configuration saved to: {config_file}")
        
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    quick_setup()
