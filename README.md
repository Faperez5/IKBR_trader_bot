# IBKR Data Collection System

A high-performance Python system for collecting stock market data from Interactive Brokers (IBKR) API using async programming and efficient data processing.

## Features

✨ **Asynchronous Data Collection**: Concurrent API requests using asyncio for maximum efficiency  
⚡ **High Performance**: Polars DataFrames for 5-10x faster data processing vs pandas  
🔄 **Robust Connection**: Automatic reconnection and error handling  
📊 **Multiple Stocks**: Collect data for multiple stocks simultaneously  
💾 **Flexible Output**: Export to CSV, Parquet, or JSON formats  
🎯 **Easy Configuration**: Centralized configuration management  
⏱️ **Execution Timing**: Built-in timer shows execution duration and performance metrics  

## Project Structure

```
Daytrader AI/
├── code/                   # Source code
│   ├── library.py          # Library imports
│   ├── config.py           # Configuration
│   ├── ibkr_client.py      # IBKR connection handler
│   ├── data_collector.py   # Data collection logic
│   └── main.py             # Main execution script
├── plan/                   # Project planning
│   └── plan.md             # Detailed project plan
├── fix/                    # Issue documentation
│   └── README.md           # Fix tracking
├── outputs/                # Data outputs
└── requirements.txt        # Python dependencies
```

## Prerequisites

1. **Python 3.8+**
2. **IBKR Account** with API access enabled
3. **TWS or IB Gateway** installed and running
   - Download: https://www.interactivebrokers.com/en/trading/tws.php

## Installation

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure IBKR connection** (edit `code/config.py`):
   ```python
   IBKR_CONFIG = {
       'host': '127.0.0.1',
       'port': 4002,  # 4001 for paper trading, 4002 for live
       'client_id': 1,
   }
   ```

3. **Enable API in TWS:**
   - Open TWS or IB Gateway
   - Go to: File > Global Configuration > API > Settings
   - Enable "ActiveX and Socket Clients"
   - Set Socket port to 4002 (or your preferred port)
   - Add `127.0.0.1` to Trusted IP Addresses

## Usage

### Quick Start

**Test connection:**
```bash
cd code
python main.py --test
```

**Collect default stocks:**
```bash
python main.py
```

**Collect specific stocks:**
```bash
python main.py AAPL MSFT GOOGL TSLA
```

### Python API

```python
import asyncio
from data_collector import collect_stocks

# Collect data for specific stocks
async def run():
    collector = await collect_stocks(
        symbols=['AAPL', 'MSFT', 'GOOGL'],
        save_format='csv'
    )
    # Data is automatically saved to outputs/

asyncio.run(run())
```

### Advanced Usage

```python
from ibkr_client import IBKRClient
from data_collector import DataCollector
import asyncio

async def collect_custom():
    async with DataCollector() as collector:
        # Collect 1 week of hourly data
        await collector.collect_multiple_stocks(
            symbols=['AAPL', 'GOOGL'],
            duration='1 W',
            bar_size='1 hour'
        )
        
        # Get summary
        collector.display_summary()
        
        # Save to parquet
        collector.save_all(format='parquet')

asyncio.run(collect_custom())
```

## Configuration

### Stock Selection
Edit `code/config.py` to modify default stocks:
```python
DEFAULT_STOCKS = [
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA'
]
```

### Data Parameters
```python
DATA_CONFIG = {
    'duration': '1 D',        # '1 D', '1 W', '1 M', '1 Y'
    'bar_size': '5 mins',     # '1 min', '5 mins', '1 hour', '1 day'
    'what_to_show': 'MIDPOINT', # 'TRADES', 'MIDPOINT', 'BID', 'ASK'
    'use_rth': True,          # Regular Trading Hours only
}
```

### Output Format
```python
OUTPUT_CONFIG = {
    'default_format': 'csv',  # 'csv', 'parquet', 'json'
    'include_timestamp': True, # Add timestamp to filenames
}
```

## Data Output

Collected data is saved to the `outputs/` folder with the following structure:

**CSV Format:**
```csv
date,open,high,low,close,volume,average,barCount,symbol,return_pct
2025-10-15 09:30:00,175.23,175.45,175.10,175.32,1234567,175.28,856,AAPL,0.05
```

**DataFrame Columns:**
- `date`: Timestamp
- `open`, `high`, `low`, `close`: OHLC prices
- `volume`: Trading volume
- `average`: Average price
- `barCount`: Number of trades
- `symbol`: Stock ticker
- `return_pct`: Percentage return (if enabled)

## Troubleshooting

### Connection Issues

**Error: "Failed to connect to IBKR"**
- Ensure TWS/Gateway is running
- Check API is enabled in TWS settings
- Verify port number matches (4001/4002)
- Check firewall settings

**Error: "No data retrieved"**
- Verify you have market data subscription for the stock
- Check market hours (if `use_rth=True`)
- Ensure stock symbol is correct

### Data Issues

**Missing data for some stocks:**
- Some stocks may not have data for the requested timeframe
- Check IBKR market data subscriptions
- Verify exchange is correct (use 'SMART' routing)

### Performance Issues

**Slow data collection:**
- Reduce number of concurrent requests in config
- Increase `request_delay` to avoid rate limits
- Use larger bar sizes for longer timeframes

## Technical Details

### Why Asyncio?
- **Concurrent Requests**: Multiple stocks fetched simultaneously
- **Non-blocking I/O**: Efficient use of waiting time
- **Better Performance**: Up to 50x faster for multiple stocks

### Why Polars?
- **Speed**: 5-10x faster than pandas
- **Memory**: Lower memory footprint
- **Type Safety**: Better type system
- **Modern**: Built on Rust and Apache Arrow

### API Rate Limits
IBKR has the following rate limits:
- Historical data: 60 requests per 10 minutes
- Real-time data: 100 snapshots per second

The system automatically manages these limits.

## Development

### Adding New Features

1. Update plan in `plan/plan.md`
2. Implement changes in appropriate module
3. Document any fixes in `fix/` folder
4. Update this README

### Testing

```bash
# Test connection
python code/main.py --test

# Test single stock
python code/main.py AAPL
```

## Resources

- [IBKR API Documentation](https://interactivebrokers.github.io/tws-api/)
- [ib_async Documentation](https://ib-insync.readthedocs.io/)
- [Polars Documentation](https://pola-rs.github.io/polars/)
- [TWS Download](https://www.interactivebrokers.com/en/trading/tws.php)

## License

This project is for educational and personal use. Please comply with IBKR's API terms of service.

## Support

For issues or questions:
1. Check the `fix/` folder for known issues
2. Review IBKR API documentation
3. Check TWS/Gateway logs
4. Verify API settings in TWS

---

**Version:** 1.0.0  
**Created:** October 15, 2025  
**Python:** 3.8+  

*Built with ❤️ for efficient market data collection*

