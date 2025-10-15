"""
main.py - Main execution script for IBKR Data Collection

This is the primary entry point for collecting stock market data from IBKR.
Run this script to collect data for configured stocks.

Usage:
    python main.py                          # Collect default stocks
    python main.py AAPL MSFT GOOGL          # Collect specific stocks
    python main.py --all                    # Collect all configured stocks
"""

import asyncio
import sys
import logging
import time
from typing import List

# Enable nested event loops (for Jupyter compatibility)
import nest_asyncio
nest_asyncio.apply()

from ibkr_client import IBKRClient
from data_collector import DataCollector, collect_stocks
from config import DEFAULT_STOCKS, DATA_CONFIG, OUTPUT_CONFIG

logger = logging.getLogger(__name__)


def _format_time(seconds: float) -> str:
    """
    Format time duration in a human-readable format
    
    Args:
        seconds: Time duration in seconds
    
    Returns:
        Formatted time string (e.g., "2m 34.5s" or "15.3s")
    """
    if seconds < 60:
        return f"{seconds:.2f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = seconds % 60
        return f"{minutes}m {secs:.1f}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours}h {minutes}m {secs:.1f}s"


async def main(symbols: List[str] = None):
    """
    Main execution function
    
    Args:
        symbols: List of stock symbols to collect (uses DEFAULT_STOCKS if None)
    """
    # Start timer
    start_time = time.perf_counter()
    
    # Use default stocks if none provided
    if symbols is None or len(symbols) == 0:
        symbols = DEFAULT_STOCKS
        logger.info(f"Using default stock list: {symbols}")
    else:
        logger.info(f"Collecting data for: {symbols}")
    
    print("\n" + "="*80)
    print("IBKR DATA COLLECTION SYSTEM")
    print("="*80)
    print(f"Stocks to collect: {', '.join(symbols)}")
    print(f"Duration: {DATA_CONFIG['duration']}")
    print(f"Bar size: {DATA_CONFIG['bar_size']}")
    print(f"Output format: {OUTPUT_CONFIG['default_format']}")
    print("="*80 + "\n")
    
    try:
        # Create collector and fetch data
        async with DataCollector() as collector:
            print("Connecting to IBKR...")
            
            if not collector.client.is_connected():
                print("\n❌ Failed to connect to IBKR.")
                print("\nPlease ensure:")
                print("  1. TWS or IB Gateway is running")
                print("  2. API connections are enabled in TWS settings")
                print("  3. The correct port is configured in config.py")
                print(f"     Current: {collector.client.host}:{collector.client.port}")
                
                # Display elapsed time
                elapsed_time = time.perf_counter() - start_time
                print(f"\n⏱️  Time elapsed: {_format_time(elapsed_time)}")
                return
            
            print("✓ Connected to IBKR\n")
            
            # Collect data for all symbols
            print(f"Collecting data for {len(symbols)} stocks...\n")
            await collector.collect_multiple_stocks(symbols)
            
            # Display summary
            collector.display_summary()
            
            # Save data
            if collector.collected_data:
                print(f"\nSaving data to outputs folder...")
                saved_files = collector.save_all(format=OUTPUT_CONFIG['default_format'])
                
                print(f"\n✓ Successfully saved {len(saved_files)} files:")
                for path in saved_files:
                    print(f"  - {path.name}")
                
                # Calculate and display elapsed time
                elapsed_time = time.perf_counter() - start_time
                
                print("\n" + "="*80)
                print("DATA COLLECTION COMPLETE")
                print("="*80)
                print(f"⏱️  Total execution time: {_format_time(elapsed_time)}")
                print(f"📊 Average time per stock: {_format_time(elapsed_time / len(symbols))}")
                print("="*80 + "\n")
            else:
                print("\n⚠ No data was collected.")
                
                # Display elapsed time
                elapsed_time = time.perf_counter() - start_time
                print(f"⏱️  Time elapsed: {_format_time(elapsed_time)}\n")
    
    except KeyboardInterrupt:
        elapsed_time = time.perf_counter() - start_time
        print("\n\n⚠ Collection interrupted by user.")
        print(f"⏱️  Time elapsed before interruption: {_format_time(elapsed_time)}\n")
        logger.info("Collection interrupted by user")
    
    except Exception as e:
        elapsed_time = time.perf_counter() - start_time
        print(f"\n❌ Error during data collection: {e}")
        print(f"⏱️  Time elapsed before error: {_format_time(elapsed_time)}\n")
        logger.exception("Error during data collection")
        raise


async def quick_test():
    """
    Quick test function to verify IBKR connection
    """
    start_time = time.perf_counter()
    
    print("\n" + "="*80)
    print("IBKR CONNECTION TEST")
    print("="*80 + "\n")
    
    try:
        async with IBKRClient() as client:
            print(f"✓ Successfully connected to IBKR")
            print(f"  Host: {client.host}")
            print(f"  Port: {client.port}")
            print(f"  Client ID: {client.client_id}")
            
            accounts = client.get_managed_accounts()
            if accounts:
                print(f"  Accounts: {', '.join(accounts)}")
            
            print("\nTesting data retrieval for AAPL...")
            bars = await client.get_historical_data('AAPL', duration='1 D', bar_size='1 hour')
            
            if bars:
                print(f"✓ Successfully retrieved {len(bars)} bars for AAPL")
                print(f"  Latest close price: ${bars[-1].close:.2f}")
            else:
                print("⚠ No data retrieved")
            
            elapsed_time = time.perf_counter() - start_time
            
            print("\n" + "="*80)
            print("CONNECTION TEST COMPLETE")
            print("="*80)
            print(f"⏱️  Test duration: {_format_time(elapsed_time)}")
            print("="*80 + "\n")
    
    except Exception as e:
        elapsed_time = time.perf_counter() - start_time
        print(f"\n❌ Connection test failed: {e}")
        print("\nTroubleshooting tips:")
        print("  1. Ensure TWS or IB Gateway is running")
        print("  2. Check API settings in TWS: File > Global Configuration > API > Settings")
        print("  3. Enable 'ActiveX and Socket Clients'")
        print("  4. Verify the port number matches your TWS configuration")
        print("  5. Add 127.0.0.1 to 'Trusted IP Addresses' if required")
        print(f"\n⏱️  Time elapsed: {_format_time(elapsed_time)}\n")
        logger.exception("Connection test failed")


def parse_args():
    """Parse command line arguments"""
    args = sys.argv[1:]
    
    if '--test' in args:
        return 'test', []
    elif '--all' in args:
        return 'all', DEFAULT_STOCKS
    elif args:
        # Filter out any flags
        symbols = [arg for arg in args if not arg.startswith('--')]
        return 'custom', symbols
    else:
        return 'default', DEFAULT_STOCKS


if __name__ == "__main__":
    # Parse arguments
    mode, symbols = parse_args()
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Run appropriate function
    if mode == 'test':
        print("Running connection test...")
        asyncio.run(quick_test())
    else:
        asyncio.run(main(symbols))

