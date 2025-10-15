# IBKR Data Collection System - Project Plan

## Project Overview
A Python-based system to connect to Interactive Brokers (IBKR) API and collect stock market data efficiently using asyncio and polars.

## Architecture

### Folder Structure
```
Daytrader AI/
├── code/               # All source code files
│   ├── library.py      # Library imports and dependencies
│   ├── config.py       # Configuration settings
│   ├── ibkr_client.py  # IBKR API connection handler
│   ├── data_collector.py # Data collection logic
│   └── main.py         # Main execution script
├── plan/               # Project planning documents
│   └── plan.md         # This file
├── fix/                # Documentation of fixes and issues
├── outputs/            # Data outputs and results
└── code.ipynb          # Original notebook reference
```

## Technical Stack

### Core Libraries
- **ib_async**: IBKR API wrapper with async support
- **polars**: High-performance DataFrame library (replacing pandas)
- **asyncio**: Asynchronous programming for efficient I/O operations
- **nest_asyncio**: Enable nested event loops (for Jupyter compatibility)

### Key Features
1. **Asynchronous Data Collection**: Use asyncio to handle multiple stock requests concurrently
2. **Efficient Data Processing**: Polars for fast data manipulation
3. **Modular Design**: Separated concerns for maintainability
4. **Error Handling**: Robust error handling and logging
5. **Configurable**: Easy configuration for different stocks and parameters

## Data Collection Workflow

1. **Connection Setup**
   - Initialize IBKR connection with configurable parameters
   - Support for multiple client IDs and ports

2. **Stock Selection**
   - Define list of stocks to monitor
   - Support for different exchanges and currencies

3. **Data Retrieval**
   - Async historical data collection
   - Configurable timeframes and bar sizes
   - Multiple data types (MIDPOINT, TRADES, BID, ASK)

4. **Data Processing**
   - Convert to Polars DataFrames
   - Data cleaning and transformation
   - Type optimization for memory efficiency

5. **Data Storage**
   - Save to outputs folder
   - Support for multiple formats (CSV, Parquet)
   - Timestamped filenames for tracking

## Implementation Phases

### Phase 1: Core Infrastructure ✓
- Set up folder structure
- Create library.py with dependencies
- Create configuration module

### Phase 2: IBKR Connection
- Implement async IBKR client wrapper
- Connection management and error handling
- Reconnection logic

### Phase 3: Data Collection
- Historical data collector
- Support for multiple stocks
- Async batch processing

### Phase 4: Data Processing
- Polars DataFrame integration
- Data transformation pipelines
- Export functionality

### Phase 5: Testing & Optimization
- Test with multiple stocks
- Performance optimization
- Documentation

## Configuration Parameters

```python
IBKR_CONFIG = {
    'host': '127.0.0.1',
    'port': 4002,
    'client_id': 1
}

DATA_CONFIG = {
    'duration': '1 D',
    'bar_size': '5 mins',
    'what_to_show': 'MIDPOINT',
    'use_rth': True
}

STOCKS = ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA']
```

## Performance Considerations

1. **Asyncio Benefits**:
   - Concurrent API requests
   - Non-blocking I/O operations
   - Better resource utilization

2. **Polars Benefits**:
   - 5-10x faster than pandas for large datasets
   - Lower memory footprint
   - Better type system
   - Built on Apache Arrow

3. **Best Practices**:
   - Batch requests to avoid API rate limits
   - Use connection pooling
   - Implement caching where appropriate
   - Graceful error recovery

## Future Enhancements

- Real-time data streaming
- Advanced data analytics
- Database integration
- Web dashboard for monitoring
- Automated trading strategies
- Multi-threading for CPU-bound operations

## Notes

- Ensure TWS or IB Gateway is running before executing
- Check API permissions in IBKR account settings
- Monitor API rate limits and adjust accordingly
- Keep sensitive credentials secure (use environment variables)

---
*Created: October 15, 2025*
*Version: 1.0*

