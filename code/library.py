"""
library.py - Centralized library imports for IBKR Data Collection System

This module contains all the external dependencies used across the project.
Keeping imports centralized helps with dependency management and documentation.
"""

# ============================================================================
# ASYNC OPERATIONS
# ============================================================================
import asyncio
"""
asyncio: Built-in Python library for asynchronous programming
- Enables concurrent execution of I/O-bound operations
- Critical for efficient IBKR API data collection
"""

import nest_asyncio
"""
nest_asyncio: Allows nested asyncio event loops
- Required for Jupyter notebook compatibility
- Enables running async code in environments with existing event loops
Version: pip install nest_asyncio
"""

# ============================================================================
# IBKR API
# ============================================================================
from ib_async import IB, util
"""
ib_async: Asynchronous Python wrapper for Interactive Brokers API
- Full async/await support
- Clean Pythonic interface to IBKR TWS/Gateway
- Comprehensive market data and order management
Version: pip install ib_async
"""

from ib_async.contract import Stock, Contract
"""
Contract classes for defining financial instruments
- Stock: Equity contracts
- Contract: Base class for all instrument types
"""

# ============================================================================
# DATA PROCESSING
# ============================================================================
import polars as pl
"""
polars: Lightning-fast DataFrame library
- 5-10x faster than pandas for large datasets
- Built on Rust and Apache Arrow
- Lower memory footprint
- Better type system
Version: pip install polars
"""

# ============================================================================
# STANDARD LIBRARY
# ============================================================================
import logging
"""
logging: Python's built-in logging framework
- Structured error and info logging
- Configurable output levels
"""

from datetime import datetime, timedelta
"""
datetime: Date and time manipulation
- Timestamp generation for data collection
- Date range calculations
"""

from typing import List, Dict, Optional, Any, Tuple
"""
typing: Type hints for better code documentation and IDE support
"""

import os
from pathlib import Path
"""
os, pathlib: File system operations
- Directory creation
- Path manipulation
- File I/O operations
"""

import json
"""
json: JSON serialization/deserialization
- Configuration file handling
- Data export
"""

# ============================================================================
# OPTIONAL LIBRARIES (for extended functionality)
# ============================================================================
try:
    import pyarrow as pa
    """
    pyarrow: Apache Arrow integration
    - Efficient data interchange format
    - Fast Parquet file I/O
    - Required for some polars operations
    Version: pip install pyarrow
    """
    PYARROW_AVAILABLE = True
except ImportError:
    PYARROW_AVAILABLE = False
    print("Warning: pyarrow not installed. Parquet export will not be available.")

# ============================================================================
# VERSION INFORMATION
# ============================================================================
__version__ = "1.0.0"
__libraries__ = {
    "asyncio": "Built-in",
    "nest_asyncio": "Required",
    "ib_async": "Required",
    "polars": "Required",
    "pyarrow": "Optional (for Parquet support)"
}

# ============================================================================
# SETUP LOGGING
# ============================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('outputs/ibkr_collector.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
logger.info(f"Libraries loaded successfully - Version {__version__}")

