# Setup Guide - IBKR Data Collection System

Step-by-step guide to get your IBKR data collection system up and running.

## 1. Install Python Dependencies

Open a terminal in the project directory and run:

```bash
pip install -r requirements.txt
```

This will install:
- `ib_async` - IBKR API wrapper
- `polars` - High-performance DataFrame library
- `nest_asyncio` - For Jupyter compatibility
- `pyarrow` - For Parquet file support

## 2. Install TWS or IB Gateway

1. Download from: https://www.interactivebrokers.com/en/trading/tws.php
2. Install the application
3. Log in with your IBKR credentials

## 3. Configure TWS API Settings

1. Open TWS or IB Gateway
2. Navigate to: **File > Global Configuration > API > Settings**
3. Enable the following:
   - ☑ **Enable ActiveX and Socket Clients**
   - ☑ **Read-Only API** (recommended for data collection)
4. Set the Socket Port:
   - **4001** for Paper Trading
   - **4002** for Live Trading (with proper permissions)
5. Add trusted IP:
   - Add `127.0.0.1` to "Trusted IP Addresses"
6. Click **Apply** and **OK**

## 4. Configure the Application

Edit `code/config.py` to match your setup:

```python
IBKR_CONFIG = {
    'host': '127.0.0.1',
    'port': 4002,        # Change to 4001 for paper trading
    'client_id': 1,
}
```

Optional: Customize your stock list and data parameters in the same file.

## 5. Test Connection

Run the connection test:

```bash
cd code
python main.py --test
```

You should see:
```
✓ Successfully connected to IBKR
Host: 127.0.0.1
Port: 4002
Client ID: 1
✓ Successfully retrieved X bars for AAPL
```

## 6. Collect Your First Data

### Using Command Line

```bash
# Collect default stocks
python main.py

# Collect specific stocks
python main.py AAPL MSFT GOOGL

# View all options
python main.py --help
```

### Using Python Script

Create a file `my_collection.py`:

```python
import asyncio
from data_collector import collect_stocks

async def main():
    collector = await collect_stocks(
        symbols=['AAPL', 'MSFT', 'GOOGL'],
        save_format='csv'
    )
    print("Data collection complete!")

asyncio.run(main())
```

Run it:
```bash
python my_collection.py
```

### Using Jupyter Notebook

See `code/example_usage.ipynb` for a complete interactive example.

## 7. Check Your Data

Data files are saved in the `outputs/` folder:

```
outputs/
├── AAPL_20251015_143022.csv
├── MSFT_20251015_143025.csv
└── GOOGL_20251015_143028.csv
```

## Troubleshooting

### "Failed to connect to IBKR"

**Check:**
1. TWS/Gateway is running
2. You're logged in
3. API is enabled in settings
4. Port number matches (4001/4002)
5. Socket clients are enabled

**Fix:**
- Restart TWS/Gateway
- Check firewall settings
- Verify credentials

### "No data retrieved for [SYMBOL]"

**Check:**
1. Market data subscription (you need subscription for the exchange)
2. Market hours (if using `use_rth=True`)
3. Symbol is correct
4. Exchange routing

**Fix:**
- Check IBKR account subscriptions
- Try `use_rth=False` for after-hours data
- Verify symbol on IBKR website

### "ImportError: No module named 'polars'"

**Fix:**
```bash
pip install polars
```

### "Connection timeout"

**Check:**
1. TWS is fully loaded
2. Network connection
3. Firewall not blocking

**Fix:**
- Increase timeout in config:
```python
IBKR_CONFIG = {
    'timeout': 60,  # Increase to 60 seconds
}
```

### "Rate limit exceeded"

**Fix:**
- Reduce concurrent requests:
```python
DATA_CONFIG = {
    'max_concurrent_requests': 10,  # Reduce from 50
    'request_delay': 0.5,  # Increase delay
}
```

## Best Practices

### 1. Start with Paper Trading
- Test your setup with paper trading first
- Use port 4001
- Verify everything works before live trading

### 2. Market Hours
- Most data is available during regular trading hours
- Set `use_rth=True` for regular hours only
- Use `use_rth=False` for extended hours (if subscribed)

### 3. Data Subscriptions
- Verify you have subscriptions for the data you need
- Check: Account > Settings > Market Data Subscriptions

### 4. Rate Limits
- Don't exceed 60 requests per 10 minutes for historical data
- The system manages this automatically
- Add delays if you encounter rate limit errors

### 5. Data Storage
- CSV for readability and compatibility
- Parquet for performance and smaller file size
- Include timestamps in filenames for version control

## Advanced Configuration

### Custom Bar Sizes

```python
DATA_CONFIG = {
    'duration': '1 W',       # 1 week of data
    'bar_size': '1 hour',    # Hourly bars
}
```

Available bar sizes:
- `'1 secs'`, `'5 secs'`, `'10 secs'`, `'15 secs'`, `'30 secs'`
- `'1 min'`, `'2 mins'`, `'3 mins'`, `'5 mins'`, `'10 mins'`, `'15 mins'`, `'30 mins'`
- `'1 hour'`, `'2 hours'`, `'3 hours'`, `'4 hours'`, `'8 hours'`
- `'1 day'`, `'1 week'`, `'1 month'`

### Data Types

```python
DATA_CONFIG = {
    'what_to_show': 'TRADES',  # Change data type
}
```

Available types:
- `'TRADES'` - Actual trades
- `'MIDPOINT'` - Bid-ask midpoint
- `'BID'` - Bid prices
- `'ASK'` - Ask prices
- `'BID_ASK'` - Bid and ask
- `'HISTORICAL_VOLATILITY'`
- `'OPTION_IMPLIED_VOLATILITY'`

## Next Steps

1. ✅ Verify connection works
2. ✅ Collect sample data
3. ✅ Check output files
4. 📊 Start analyzing your data
5. 🤖 Build your trading strategy
6. 📈 Backtest with collected data

## Support Resources

- **IBKR API Docs**: https://interactivebrokers.github.io/tws-api/
- **ib_async Docs**: https://ib-insync.readthedocs.io/
- **Polars Docs**: https://pola-rs.github.io/polars/
- **Project README**: See `README.md`
- **Plan Document**: See `plan/plan.md`

---

**Need Help?**

1. Check `fix/` folder for known issues
2. Review TWS logs
3. Check IBKR API documentation
4. Verify your account permissions

*Happy data collecting! 📊*

