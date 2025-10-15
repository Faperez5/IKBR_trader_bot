"""
config.py - Configuration settings for IBKR Data Collection System

Centralized configuration management for the entire project.
Modify these settings based on your IBKR account and data requirements.
"""

from pathlib import Path
from typing import List, Dict
import os

# ============================================================================
# PROJECT PATHS
# ============================================================================
PROJECT_ROOT = Path(__file__).parent.parent
CODE_DIR = PROJECT_ROOT / "code"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
PLAN_DIR = PROJECT_ROOT / "plan"
FIX_DIR = PROJECT_ROOT / "fix"

# Create directories if they don't exist
for directory in [OUTPUTS_DIR, PLAN_DIR, FIX_DIR]:
    directory.mkdir(exist_ok=True, parents=True)

# ============================================================================
# IBKR CONNECTION SETTINGS
# ============================================================================
IBKR_CONFIG = {
    'host': '127.0.0.1',          # TWS/Gateway host (usually localhost)
    'port': 4002,                  # TWS: 7497 (live), 7496 (paper)
                                   # Gateway: 4002 (live), 4001 (paper)
    'client_id': 1,                # Unique client identifier
    'timeout': 30,                 # Connection timeout in seconds
    'readonly': False,             # Set to True for read-only mode
}

# ============================================================================
# DATA COLLECTION SETTINGS
# ============================================================================
DATA_CONFIG = {
    # Historical Data Parameters
    'duration': '1 D',             # Duration: '1 D', '1 W', '1 M', '1 Y'
    'bar_size': '5 mins',          # Bar size: '1 min', '5 mins', '15 mins', '1 hour', '1 day'
    'what_to_show': 'MIDPOINT',    # Data type: 'TRADES', 'MIDPOINT', 'BID', 'ASK', 'BID_ASK'
    'use_rth': True,               # Use Regular Trading Hours only
    'format_date': 1,              # 1 for datetime objects, 2 for UNIX timestamps
    
    # Request Settings
    'max_concurrent_requests': 50,  # Max concurrent API requests (IBKR limit)
    'request_delay': 0.1,          # Delay between requests (seconds)
    'retry_attempts': 3,           # Number of retry attempts on failure
    'retry_delay': 2,              # Delay between retries (seconds)
}

# ============================================================================
# STOCK SELECTION
# ============================================================================
# Default list of stocks to collect data for
DEFAULT_STOCKS: List[str] = [
    'AAPL',    # Apple Inc.
    'MSFT',    # Microsoft Corporation
    'GOOGL',   # Alphabet Inc.
    'AMZN',    # Amazon.com Inc.
    'TSLA',    # Tesla Inc.
    'META',    # Meta Platforms Inc.
    'NVDA',    # NVIDIA Corporation
    'JPM',     # JPMorgan Chase & Co.
    'V',       # Visa Inc.
    'WMT',     # Walmart Inc.
]

# Stock contract parameters
STOCK_PARAMS = {
    'exchange': 'SMART',           # Smart routing for best execution
    'currency': 'USD',             # US Dollars
    'primary_exchange': '',        # Leave empty for SMART routing
}

# ============================================================================
# DATA PROCESSING SETTINGS
# ============================================================================
PROCESSING_CONFIG = {
    # Polars DataFrame settings
    'optimize_dtypes': True,       # Optimize data types for memory efficiency
    'null_strategy': 'drop',       # How to handle null values: 'drop', 'fill', 'keep'
    
    # Data transformations
    'add_indicators': True,        # Add technical indicators
    'normalize_dates': True,       # Normalize datetime formats
    'calculate_returns': True,     # Calculate price returns
    
    # LazyFrame optimization settings
    'use_lazy_frames': 'auto',    # 'auto', True, or False - auto uses lazy only for large datasets
    'lazy_threshold_rows': 1000,   # Minimum rows to use LazyFrame (auto mode)
    'lazy_collect_streaming': False,  # Use streaming for very large datasets
    'projection_pushdown': True,   # Optimize column selection (LazyFrame feature)
    'predicate_pushdown': True,    # Optimize row filtering (LazyFrame feature)
    'slice_pushdown': True,        # Optimize LIMIT operations (LazyFrame feature)
}

# ============================================================================
# OUTPUT SETTINGS
# ============================================================================
OUTPUT_CONFIG = {
    # File format settings
    'default_format': 'csv',       # Default output format: 'csv', 'parquet', 'json'
    'include_timestamp': True,     # Include timestamp in filenames
    'compress': False,             # Compress output files
    
    # CSV settings
    'csv_separator': ',',
    'csv_decimal': '.',
    
    # Naming conventions
    'filename_template': '{symbol}_{date}_{time}.{ext}',
}

# ============================================================================
# LOGGING SETTINGS
# ============================================================================
LOGGING_CONFIG = {
    'level': 'INFO',               # Log level: DEBUG, INFO, WARNING, ERROR, CRITICAL
    'log_to_file': True,          # Save logs to file
    'log_to_console': True,       # Print logs to console
    'log_file': str(OUTPUTS_DIR / 'ibkr_collector.log'),
    'max_log_size': 10 * 1024 * 1024,  # 10 MB
    'backup_count': 5,            # Number of backup log files
}

# ============================================================================
# ADVANCED SETTINGS
# ============================================================================
ADVANCED_CONFIG = {
    # Performance tuning
    'use_cache': True,            # Cache frequently requested data
    'cache_ttl': 300,             # Cache time-to-live (seconds)
    
    # Error handling
    'fail_fast': False,           # Stop on first error or continue
    'save_partial_results': True, # Save results even if some requests fail
    
    # API management
    'respect_rate_limits': True,  # Automatically respect IBKR rate limits
    'rate_limit_buffer': 0.9,     # Use 90% of rate limit to be safe
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_output_path(symbol: str, extension: str = 'csv') -> Path:
    """
    Generate output file path with timestamp
    
    Args:
        symbol: Stock symbol
        extension: File extension (csv, parquet, json)
    
    Returns:
        Path object for output file
    """
    from datetime import datetime
    
    if OUTPUT_CONFIG['include_timestamp']:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{symbol}_{timestamp}.{extension}"
    else:
        filename = f"{symbol}.{extension}"
    
    return OUTPUTS_DIR / filename


def validate_config() -> bool:
    """
    Validate configuration settings
    
    Returns:
        True if configuration is valid
    """
    # Check port number
    if not (1024 <= IBKR_CONFIG['port'] <= 65535):
        print(f"Warning: Port {IBKR_CONFIG['port']} may be invalid")
        return False
    
    # Check stock list
    if not DEFAULT_STOCKS:
        print("Warning: No stocks defined in DEFAULT_STOCKS")
        return False
    
    # Check directories exist
    for directory in [OUTPUTS_DIR, PLAN_DIR, FIX_DIR]:
        if not directory.exists():
            print(f"Warning: Directory {directory} does not exist")
            return False
    
    return True


# Validate configuration on import
if __name__ != "__main__":
    validate_config()

