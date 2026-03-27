"""
Configuration module for RAG Builder application.
Contains all configuration constants, file types, and default settings.
"""

from typing import List, Dict

# ============================================================================
# File Processing Configuration
# ============================================================================

# Define file types to include in processing
FILE_TYPES: List[str] = [
    "cs", ".xml", ".cache", 
    #".resx", 
    ".h", 
    #".csproj", 
    ".cpp", ".vspscc", ".wrl", ".xaml", 
    ".xsd", ".wox", ".config", ".globalconfig", ".tbulic11", 
    ".txt", ".bat", 
    #".sln", 
    ".baml", ".ps1", 
    #".vssscc", 
    #".pdb", 
    ".settings", ".cd", ".xsx",
   #".datasource", 
    ".wxs", ".proto", #".lpu",#".editorconfig", 
    ".proj", ".pak", ".lref", ".xslt", #".dependencies", 
    ".vcxproj", #".tbu", 
    ".md", #".dat", ".wixproj", 
    ".c", #".mht", ".fakes", 
    ".XML", ".rc", 
    #".csv", ".xls", ".vcproj", 
    #".ruleset", ".user", 
    ".reg", ".manifest",  # ".docx", 
    ".vsmdi", 
    #".svn-base", #".testsettings", #".json", #".htm", #".sys",  # ".doc", 
    ".smc", ".props", 
    #".lib", #".filters", 
    ".cc", ".wxl", ".svcinfo", ".wsdl", #".aut", ".thmx", 
    ".dsp", ".testrunconfig", #".glo",  # ".zip", 
    ".vsprops", ".tallow", ".pfx", #".nupkg", 
    ".xss", ".xsc", #".pdf", #".xlsx", 
    ".uitest", ".svcmap", ".pump", ".orderedtest", ".targets", 
    #".snk", 
    ".razor", ".SCC", #".lnk", #".licx", ".inf", 
    ".def", ".xsl", ".rc2", ".Config",
    ".txt", ".md", ".py", ".cs", ".json", ".xml", ".html", ".css", ".js", ".h"
]

# ============================================================================
# Database Configuration
# ============================================================================

DEFAULT_DB_CONFIG: Dict[str, any] = {
    'host': '10.2.234.43',
    'port': 5432,
    'database': 'ragbuilder',
    'user': 'postgres',
    'password': 'passwd'
}

# ============================================================================
# Vector Database Configuration
# ============================================================================

DEFAULT_VECTORDB_CONFIG: Dict[str, any] = {
    'host': '10.2.234.43',
    'port': 6333,  # Qdrant default port
    'embedding_model': 'nomic-embed-text',
    'embedding_url': 'http://localhost:11434/api/embeddings',
    'vector_size': 768  # Default for nomic-embed-text (768), mxbai-embed-large (1024)
}

# ============================================================================
# Processing Configuration
# ============================================================================

# Text chunking settings
DEFAULT_CHUNK_SIZE: int = 1000
DEFAULT_CHUNK_OVERLAP: int = 200

# Batch processing settings
DEFAULT_BATCH_SIZE: int = 10  # Number of chunks to process at once
DEFAULT_MAX_WORKERS: int = 5  # Number of parallel Dask workers

# Collection naming
DEFAULT_COLLECTION_PREFIX: str = "tsunami"

# ============================================================================
# Application Settings
# ============================================================================

# Enable/disable verbose logging
VERBOSE_LOGGING: bool = True

# Retry settings
MAX_RETRIES: int = 3
RETRY_DELAY: int = 5  # seconds

# File size limits (in bytes)
MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100 MB

# ============================================================================
# Helper Functions
# ============================================================================

def get_db_config(custom_config: Dict[str, any] = None) -> Dict[str, any]:
    """Get database configuration with optional overrides.
    
    Args:
        custom_config: Dictionary with custom configuration values
    
    Returns:
        Merged configuration dictionary
    """
    config = DEFAULT_DB_CONFIG.copy()
    if custom_config:
        config.update(custom_config)
    return config


def get_vectordb_config(custom_config: Dict[str, any] = None) -> Dict[str, any]:
    """Get vector database configuration with optional overrides.
    
    Args:
        custom_config: Dictionary with custom configuration values
    
    Returns:
        Merged configuration dictionary
    """
    config = DEFAULT_VECTORDB_CONFIG.copy()
    if custom_config:
        config.update(custom_config)
    return config


def validate_config(config: Dict[str, any], config_type: str = 'db') -> bool:
    """Validate configuration dictionary.
    
    Args:
        config: Configuration dictionary to validate
        config_type: Type of config ('db' or 'vectordb')
    
    Returns:
        True if valid, raises ValueError if invalid
    """
    if config_type == 'db':
        required_keys = ['host', 'port', 'database', 'user', 'password']
        for key in required_keys:
            if key not in config:
                raise ValueError(f"Missing required database config key: {key}")
    
    elif config_type == 'vectordb':
        required_keys = ['host', 'port', 'embedding_model', 'embedding_url']
        for key in required_keys:
            if key not in config:
                raise ValueError(f"Missing required vector database config key: {key}")
    
    return True
