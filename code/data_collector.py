"""
data_collector.py - Data Collection and Processing Module

Handles data collection from IBKR and processing with Polars DataFrames.
Provides high-level interface for collecting and exporting stock data.
"""

import asyncio
import logging
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path

import polars as pl
from ib_async import util

from ibkr_client import IBKRClient
from config import (
    DEFAULT_STOCKS, 
    OUTPUT_CONFIG, 
    PROCESSING_CONFIG,
    get_output_path,
    STOCK_PARAMS,
    DATA_CONFIG
)

logger = logging.getLogger(__name__)


class DataCollector:
    """
    High-level data collector for IBKR market data
    
    Combines IBKR client with Polars data processing for efficient
    data collection, transformation, and storage.
    """
    
    def __init__(self, client: Optional[IBKRClient] = None):
        """
        Initialize data collector
        
        Args:
            client: IBKRClient instance (creates new one if None)
        """
        self.client = client
        self._owns_client = client is None
        self.collected_data: Dict[str, pl.DataFrame] = {}
        
        logger.info("DataCollector initialized")
    
    async def __aenter__(self):
        """Async context manager entry"""
        if self._owns_client:
            self.client = IBKRClient()
            await self.client.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self._owns_client and self.client:
            await self.client.disconnect()
    
    def _bars_to_polars(self, bars: List, symbol: str, use_lazy: bool = None) -> pl.DataFrame:
        """
        Convert IBKR bars to Polars DataFrame with smart LazyFrame optimization
        
        Args:
            bars: List of bar data from IBKR
            symbol: Stock symbol
            use_lazy: Use LazyFrame (True/False/None). None uses config 'auto' mode
        
        Returns:
            Polars DataFrame with bar data
        """
        if not bars:
            return pl.DataFrame()
        
        # Convert bars to list of dictionaries
        data = []
        for bar in bars:
            data.append({
                'date': bar.date,
                'open': bar.open,
                'high': bar.high,
                'low': bar.low,
                'close': bar.close,
                'volume': bar.volume,
                'average': bar.average,
                'barCount': bar.barCount,
            })
        
        # Determine if we should use lazy based on dataset size
        if use_lazy is None:
            lazy_config = PROCESSING_CONFIG.get('use_lazy_frames', 'auto')
            if lazy_config == 'auto':
                # Use lazy only if dataset is large enough to benefit
                threshold = PROCESSING_CONFIG.get('lazy_threshold_rows', 1000)
                use_lazy = len(data) >= threshold
            else:
                use_lazy = bool(lazy_config)
        
        # Create Polars LazyFrame for optimized execution (only for large datasets)
        if use_lazy:
            lf = pl.DataFrame(data).lazy()
            
            # Build optimized query plan
            lf = lf.with_columns(pl.lit(symbol).alias('symbol'))
            
            # Process datetime
            if PROCESSING_CONFIG['normalize_dates']:
                lf = lf.with_columns([
                    pl.col('date').cast(pl.Datetime)
                ])
            
            # Optimize data types - all in one pass for better performance
            if PROCESSING_CONFIG['optimize_dtypes']:
                lf = lf.with_columns([
                    pl.col('open').cast(pl.Float32),
                    pl.col('high').cast(pl.Float32),
                    pl.col('low').cast(pl.Float32),
                    pl.col('close').cast(pl.Float32),
                    pl.col('average').cast(pl.Float32),
                    pl.col('volume').cast(pl.Int64),
                    pl.col('barCount').cast(pl.Int32),
                ])
            
            # Calculate returns if requested
            if PROCESSING_CONFIG['calculate_returns']:
                lf = lf.with_columns([
                    ((pl.col('close') - pl.col('close').shift(1)) / pl.col('close').shift(1) * 100)
                    .alias('return_pct')
                ])
            
            # Execute optimized query plan
            df = lf.collect()
        else:
            # Fallback to eager execution
            df = pl.DataFrame(data)
            df = df.with_columns(pl.lit(symbol).alias('symbol'))
            
            if PROCESSING_CONFIG['normalize_dates']:
                df = df.with_columns([pl.col('date').cast(pl.Datetime)])
            
            if PROCESSING_CONFIG['optimize_dtypes']:
                df = df.with_columns([
                    pl.col('open').cast(pl.Float32),
                    pl.col('high').cast(pl.Float32),
                    pl.col('low').cast(pl.Float32),
                    pl.col('close').cast(pl.Float32),
                    pl.col('average').cast(pl.Float32),
                    pl.col('volume').cast(pl.Int64),
                    pl.col('barCount').cast(pl.Int32),
                ])
            
            if PROCESSING_CONFIG['calculate_returns']:
                df = df.with_columns([
                    ((pl.col('close') - pl.col('close').shift(1)) / pl.col('close').shift(1) * 100)
                    .alias('return_pct')
                ])
        
        logger.info(f"Converted {len(df)} bars to Polars DataFrame for {symbol}")
        return df
    
    async def collect_stock(
        self,
        symbol: str,
        duration: str = DATA_CONFIG['duration'],
        bar_size: str = DATA_CONFIG['bar_size'],
        **kwargs
    ) -> Optional[pl.DataFrame]:
        """
        Collect data for a single stock
        
        Args:
            symbol: Stock ticker symbol
            duration: Data duration
            bar_size: Bar size
            **kwargs: Additional arguments for get_historical_data
        
        Returns:
            Polars DataFrame or None if failed
        """
        if not self.client:
            logger.error("No IBKR client available")
            return None
        
        logger.info(f"Collecting data for {symbol}...")
        
        # Get historical data
        bars = await self.client.get_historical_data(
            symbol=symbol,
            exchange=STOCK_PARAMS['exchange'],
            currency=STOCK_PARAMS['currency'],
            duration=duration,
            bar_size=bar_size,
            **kwargs
        )
        
        if not bars:
            logger.warning(f"No data collected for {symbol}")
            return None
        
        # Convert to Polars DataFrame
        df = self._bars_to_polars(bars, symbol)
        
        # Store in collection
        self.collected_data[symbol] = df
        
        return df
    
    async def collect_multiple_stocks(
        self,
        symbols: List[str],
        duration: str = DATA_CONFIG['duration'],
        bar_size: str = DATA_CONFIG['bar_size'],
        **kwargs
    ) -> Dict[str, pl.DataFrame]:
        """
        Collect data for multiple stocks concurrently
        
        Args:
            symbols: List of stock symbols
            duration: Data duration
            bar_size: Bar size
            **kwargs: Additional arguments
        
        Returns:
            Dictionary mapping symbols to DataFrames
        """
        if not self.client:
            logger.error("No IBKR client available")
            return {}
        
        logger.info(f"Collecting data for {len(symbols)} stocks...")
        
        # Collect data concurrently
        tasks = []
        for symbol in symbols:
            task = self.collect_stock(symbol, duration, bar_size, **kwargs)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        data_dict = {}
        for symbol, result in zip(symbols, results):
            if isinstance(result, Exception):
                logger.error(f"Error collecting {symbol}: {result}")
            elif result is not None:
                data_dict[symbol] = result
        
        logger.info(f"Successfully collected data for {len(data_dict)}/{len(symbols)} stocks")
        return data_dict
    
    def combine_data(self, symbols: Optional[List[str]] = None, use_lazy: bool = None) -> pl.DataFrame:
        """
        Combine multiple stock DataFrames into one with smart LazyFrame optimization
        
        Args:
            symbols: List of symbols to combine (None for all collected)
            use_lazy: Use LazyFrame (True/False/None). None uses config 'auto' mode
        
        Returns:
            Combined Polars DataFrame
        """
        if symbols is None:
            symbols = list(self.collected_data.keys())
        
        dfs = [self.collected_data[sym] for sym in symbols if sym in self.collected_data]
        
        if not dfs:
            logger.warning("No data to combine")
            return pl.DataFrame()
        
        # Determine if we should use lazy
        if use_lazy is None:
            lazy_config = PROCESSING_CONFIG.get('use_lazy_frames', 'auto')
            if lazy_config == 'auto':
                # Calculate total rows
                total_rows = sum(len(df) for df in dfs)
                threshold = PROCESSING_CONFIG.get('lazy_threshold_rows', 1000)
                use_lazy = total_rows >= threshold
            else:
                use_lazy = bool(lazy_config)
        
        # Use LazyFrame concatenation for better performance with large datasets
        if use_lazy and len(dfs) > 1:
            lazy_frames = [df.lazy() for df in dfs]
            combined = pl.concat(lazy_frames).collect()
        else:
            combined = pl.concat(dfs)
        
        logger.info(f"Combined {len(dfs)} DataFrames into one ({len(combined)} rows)")
        
        return combined
    
    def save_to_csv(self, df: pl.DataFrame, symbol: str, path: Optional[Path] = None) -> Path:
        """
        Save DataFrame to CSV file
        
        Args:
            df: Polars DataFrame
            symbol: Stock symbol (for filename)
            path: Custom path (uses default if None)
        
        Returns:
            Path to saved file
        """
        if path is None:
            path = get_output_path(symbol, 'csv')
        
        df.write_csv(
            path,
            separator=OUTPUT_CONFIG['csv_separator']
        )
        
        logger.info(f"Saved {len(df)} rows to {path}")
        return path
    
    def save_to_parquet(self, df: pl.DataFrame, symbol: str, path: Optional[Path] = None) -> Path:
        """
        Save DataFrame to Parquet file
        
        Args:
            df: Polars DataFrame
            symbol: Stock symbol (for filename)
            path: Custom path (uses default if None)
        
        Returns:
            Path to saved file
        """
        if path is None:
            path = get_output_path(symbol, 'parquet')
        
        df.write_parquet(path)
        
        logger.info(f"Saved {len(df)} rows to {path}")
        return path
    
    def save_all(self, format: str = OUTPUT_CONFIG['default_format']) -> List[Path]:
        """
        Save all collected data to files
        
        Args:
            format: Output format ('csv' or 'parquet')
        
        Returns:
            List of paths to saved files
        """
        saved_paths = []
        
        for symbol, df in self.collected_data.items():
            if format == 'csv':
                path = self.save_to_csv(df, symbol)
            elif format == 'parquet':
                path = self.save_to_parquet(df, symbol)
            else:
                logger.error(f"Unsupported format: {format}")
                continue
            
            saved_paths.append(path)
        
        logger.info(f"Saved {len(saved_paths)} files")
        return saved_paths
    
    def get_summary(self, use_lazy: bool = None) -> pl.DataFrame:
        """
        Get summary statistics for all collected data with smart LazyFrame optimization
        
        Args:
            use_lazy: Use LazyFrame (True/False/None). None uses config 'auto' mode
        
        Returns:
            DataFrame with summary statistics
        """
        if not self.collected_data:
            return pl.DataFrame()
        
        # Determine if we should use lazy
        if use_lazy is None:
            lazy_config = PROCESSING_CONFIG.get('use_lazy_frames', 'auto')
            if lazy_config == 'auto':
                # Summary operations are simple, use eager for small datasets
                total_rows = sum(len(df) for df in self.collected_data.values())
                threshold = PROCESSING_CONFIG.get('lazy_threshold_rows', 1000)
                use_lazy = total_rows >= threshold
            else:
                use_lazy = bool(lazy_config)
        
        summaries = []
        
        for symbol, df in self.collected_data.items():
            if len(df) == 0:
                continue
            
            # Use LazyFrame for efficient aggregation operations (only for large datasets)
            if use_lazy:
                lf = df.lazy()
                agg_result = lf.select([
                    pl.lit(symbol).alias('symbol'),
                    pl.count().alias('rows'),
                    pl.col('date').min().alias('start_date'),
                    pl.col('date').max().alias('end_date'),
                    pl.col('close').mean().alias('avg_close'),
                    pl.col('close').min().alias('min_close'),
                    pl.col('close').max().alias('max_close'),
                    pl.col('volume').sum().alias('total_volume'),
                ]).collect()
                
                summaries.append(agg_result)
            else:
                summary = {
                    'symbol': symbol,
                    'rows': len(df),
                    'start_date': df['date'].min(),
                    'end_date': df['date'].max(),
                    'avg_close': df['close'].mean(),
                    'min_close': df['close'].min(),
                    'max_close': df['close'].max(),
                    'total_volume': df['volume'].sum(),
                }
                summaries.append(summary)
        
        # Combine results efficiently
        if use_lazy and summaries:
            return pl.concat(summaries) if isinstance(summaries[0], pl.DataFrame) else pl.DataFrame(summaries)
        
        return pl.DataFrame(summaries)
    
    def display_summary(self):
        """Print summary of collected data"""
        summary = self.get_summary()
        
        if len(summary) > 0:
            print("\n" + "="*80)
            print("DATA COLLECTION SUMMARY")
            print("="*80)
            print(summary)
            print("="*80 + "\n")
        else:
            print("No data collected yet.")
    
    def apply_transformations_lazy(self, df: pl.DataFrame, transformations: List[str]) -> pl.DataFrame:
        """
        Apply multiple transformations using LazyFrame for optimal performance
        
        Args:
            df: Input DataFrame
            transformations: List of transformation names to apply
                Supported: 'returns', 'log_returns', 'sma_20', 'ema_12', 'rsi', 'volatility'
        
        Returns:
            Transformed DataFrame
        """
        lf = df.lazy()
        
        for transform in transformations:
            if transform == 'returns':
                lf = lf.with_columns([
                    ((pl.col('close') - pl.col('close').shift(1)) / pl.col('close').shift(1))
                    .alias('returns')
                ])
            
            elif transform == 'log_returns':
                lf = lf.with_columns([
                    (pl.col('close') / pl.col('close').shift(1)).log()
                    .alias('log_returns')
                ])
            
            elif transform == 'sma_20':
                lf = lf.with_columns([
                    pl.col('close').rolling_mean(window_size=20)
                    .alias('sma_20')
                ])
            
            elif transform == 'ema_12':
                lf = lf.with_columns([
                    pl.col('close').ewm_mean(span=12)
                    .alias('ema_12')
                ])
            
            elif transform == 'rsi':
                # Relative Strength Index calculation
                lf = lf.with_columns([
                    (pl.col('close') - pl.col('close').shift(1)).alias('price_change')
                ])
                lf = lf.with_columns([
                    pl.when(pl.col('price_change') > 0)
                    .then(pl.col('price_change'))
                    .otherwise(0)
                    .alias('gain'),
                    pl.when(pl.col('price_change') < 0)
                    .then(-pl.col('price_change'))
                    .otherwise(0)
                    .alias('loss')
                ])
                lf = lf.with_columns([
                    pl.col('gain').rolling_mean(window_size=14).alias('avg_gain'),
                    pl.col('loss').rolling_mean(window_size=14).alias('avg_loss')
                ])
                lf = lf.with_columns([
                    (100 - (100 / (1 + pl.col('avg_gain') / pl.col('avg_loss'))))
                    .alias('rsi')
                ])
            
            elif transform == 'volatility':
                lf = lf.with_columns([
                    pl.col('close').pct_change().rolling_std(window_size=20)
                    .alias('volatility_20d')
                ])
        
        return lf.collect()
    
    def filter_and_aggregate_lazy(
        self, 
        df: pl.DataFrame, 
        filters: Optional[Dict] = None,
        group_by: Optional[str] = None,
        aggregations: Optional[Dict] = None
    ) -> pl.DataFrame:
        """
        Apply filters and aggregations using LazyFrame for optimal query planning
        
        Args:
            df: Input DataFrame
            filters: Dictionary of column: condition pairs
            group_by: Column to group by
            aggregations: Dictionary of aggregation operations
        
        Returns:
            Filtered and aggregated DataFrame
        """
        lf = df.lazy()
        
        # Apply filters
        if filters:
            for col, condition in filters.items():
                if isinstance(condition, tuple):
                    op, value = condition
                    if op == '>':
                        lf = lf.filter(pl.col(col) > value)
                    elif op == '<':
                        lf = lf.filter(pl.col(col) < value)
                    elif op == '==':
                        lf = lf.filter(pl.col(col) == value)
                    elif op == '>=':
                        lf = lf.filter(pl.col(col) >= value)
                    elif op == '<=':
                        lf = lf.filter(pl.col(col) <= value)
        
        # Apply groupby and aggregations
        if group_by and aggregations:
            agg_exprs = []
            for col, agg_func in aggregations.items():
                if agg_func == 'mean':
                    agg_exprs.append(pl.col(col).mean().alias(f'{col}_mean'))
                elif agg_func == 'sum':
                    agg_exprs.append(pl.col(col).sum().alias(f'{col}_sum'))
                elif agg_func == 'min':
                    agg_exprs.append(pl.col(col).min().alias(f'{col}_min'))
                elif agg_func == 'max':
                    agg_exprs.append(pl.col(col).max().alias(f'{col}_max'))
                elif agg_func == 'std':
                    agg_exprs.append(pl.col(col).std().alias(f'{col}_std'))
                elif agg_func == 'count':
                    agg_exprs.append(pl.col(col).count().alias(f'{col}_count'))
            
            if agg_exprs:
                lf = lf.group_by(group_by).agg(agg_exprs)
        
        return lf.collect()


# Convenience functions
async def collect_stocks(
    symbols: List[str] = DEFAULT_STOCKS,
    save_format: str = 'csv',
    **kwargs
) -> DataCollector:
    """
    Convenience function to collect and save stock data
    
    Args:
        symbols: List of stock symbols
        save_format: Output format ('csv' or 'parquet')
        **kwargs: Additional arguments
    
    Returns:
        DataCollector instance with collected data
    """
    async with DataCollector() as collector:
        await collector.collect_multiple_stocks(symbols, **kwargs)
        collector.display_summary()
        
        if collector.collected_data:
            collector.save_all(format=save_format)
        
        return collector

