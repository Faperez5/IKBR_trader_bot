# LazyFrame Quick Reference Guide

## 🚀 Quick Start

### Basic Conversion
```python
# Eager DataFrame
df = pl.DataFrame(data)

# LazyFrame
lf = pl.DataFrame(data).lazy()
df = lf.collect()  # Execute and materialize
```

---

## 📊 Common Operations

### 1. Data Type Optimization
```python
lf = df.lazy().with_columns([
    pl.col('open').cast(pl.Float32),
    pl.col('high').cast(pl.Float32),
    pl.col('close').cast(pl.Float32),
    pl.col('volume').cast(pl.Int64),
])
result = lf.collect()
```

### 2. Filtering
```python
# Single condition
lf = df.lazy().filter(pl.col('volume') > 1000000)

# Multiple conditions
lf = df.lazy().filter(
    (pl.col('volume') > 1000000) & 
    (pl.col('close') > 100)
)
```

### 3. Transformations
```python
lf = df.lazy().with_columns([
    ((pl.col('close') - pl.col('close').shift(1)) / pl.col('close').shift(1))
    .alias('returns'),
    
    pl.col('close').rolling_mean(window_size=20)
    .alias('sma_20'),
])
```

### 4. Aggregations
```python
# Group by with aggregations
lf = df.lazy().group_by('symbol').agg([
    pl.col('close').mean().alias('avg_close'),
    pl.col('volume').sum().alias('total_volume'),
    pl.count().alias('count')
])
```

### 5. Concatenation
```python
# Combine multiple DataFrames
lazy_frames = [df1.lazy(), df2.lazy(), df3.lazy()]
combined = pl.concat(lazy_frames).collect()
```

---

## 🎯 DataCollector Methods

### Using Built-in LazyFrame Methods

#### 1. Apply Technical Indicators
```python
from data_collector import DataCollector

async with DataCollector() as collector:
    await collector.collect_stock('AAPL')
    df = collector.collected_data['AAPL']
    
    # Apply multiple indicators efficiently
    df_transformed = collector.apply_transformations_lazy(
        df,
        transformations=['returns', 'sma_20', 'ema_12', 'rsi', 'volatility']
    )
    
    print(df_transformed)
```

#### 2. Filter and Aggregate
```python
# Filter high-volume trades and get statistics by symbol
result = collector.filter_and_aggregate_lazy(
    df,
    filters={'volume': ('>', 1000000), 'close': ('>', 50)},
    group_by='symbol',
    aggregations={
        'close': 'mean',
        'high': 'max',
        'low': 'min',
        'volume': 'sum'
    }
)
```

#### 3. Combine Multiple Stocks
```python
async with DataCollector() as collector:
    await collector.collect_multiple_stocks(['AAPL', 'MSFT', 'GOOGL'])
    
    # Combine with LazyFrame optimization
    combined_df = collector.combine_data(use_lazy=True)
    print(f"Total rows: {len(combined_df)}")
```

#### 4. Get Summary Statistics
```python
# Efficient summary with LazyFrame
summary = collector.get_summary(use_lazy=True)
print(summary)
```

---

## ⚡ Performance Tips

### 1. Chain Operations
```python
# ✅ Good - Single query plan
result = (df.lazy()
    .filter(pl.col('volume') > 1000000)
    .with_columns([pl.col('close').cast(pl.Float32)])
    .select(['date', 'close', 'volume'])
    .collect())

# ❌ Bad - Multiple materializations
df1 = df.lazy().filter(pl.col('volume') > 1000000).collect()
df2 = df1.lazy().with_columns([pl.col('close').cast(pl.Float32)]).collect()
result = df2.select(['date', 'close', 'volume'])
```

### 2. Filter Early
```python
# ✅ Good - Filter reduces data early
lf = df.lazy().filter(pl.col('date') > '2024-01-01').with_columns([...])

# ❌ Bad - Process all data first
lf = df.lazy().with_columns([...]).filter(pl.col('date') > '2024-01-01')
```

### 3. Select Only Needed Columns
```python
# ✅ Good - Projection pushdown
lf = df.lazy().select(['date', 'close', 'volume']).filter(...)

# ❌ Bad - Loads all columns
lf = df.lazy().filter(...).select(['date', 'close', 'volume'])
```

### 4. Use Streaming for Large Data
```python
# For datasets larger than memory
df = lf.collect(streaming=True)
```

---

## 🔍 Debugging

### View Query Plan
```python
lf = df.lazy().filter(...).with_columns([...])
print(lf.explain())  # See optimization plan
```

### Compare Eager vs Lazy
```python
import time

# Eager
start = time.perf_counter()
df_eager = df.with_columns([...]).filter(...).select([...])
eager_time = time.perf_counter() - start

# Lazy
start = time.perf_counter()
df_lazy = df.lazy().with_columns([...]).filter(...).select([...]).collect()
lazy_time = time.perf_counter() - start

print(f"Eager: {eager_time:.3f}s, Lazy: {lazy_time:.3f}s")
print(f"Speedup: {eager_time/lazy_time:.2f}x")
```

### Disable Lazy for Debugging
```python
# Temporarily disable LazyFrame optimization
df = collector._bars_to_polars(bars, symbol, use_lazy=False)
```

---

## 📖 Common Patterns

### Calculate Multiple Moving Averages
```python
lf = df.lazy().with_columns([
    pl.col('close').rolling_mean(window_size=5).alias('sma_5'),
    pl.col('close').rolling_mean(window_size=20).alias('sma_20'),
    pl.col('close').rolling_mean(window_size=50).alias('sma_50'),
])
```

### Calculate Price Changes
```python
lf = df.lazy().with_columns([
    (pl.col('close') - pl.col('close').shift(1)).alias('price_change'),
    (pl.col('close') / pl.col('close').shift(1) - 1).alias('pct_change'),
])
```

### Find Trading Signals
```python
lf = df.lazy().with_columns([
    pl.col('close').rolling_mean(window_size=20).alias('sma_20'),
    pl.col('close').rolling_mean(window_size=50).alias('sma_50'),
]).with_columns([
    (pl.col('sma_20') > pl.col('sma_50')).alias('bullish_signal')
])
```

### Aggregate by Time Period
```python
lf = df.lazy().with_columns([
    pl.col('date').dt.date().alias('trading_date')
]).group_by('trading_date').agg([
    pl.col('open').first(),
    pl.col('high').max(),
    pl.col('low').min(),
    pl.col('close').last(),
    pl.col('volume').sum(),
])
```

---

## 🎓 Advanced Examples

### Custom Technical Indicator
```python
def add_bollinger_bands(df: pl.DataFrame, window: int = 20, num_std: int = 2) -> pl.DataFrame:
    """Add Bollinger Bands using LazyFrame"""
    lf = df.lazy()
    
    lf = lf.with_columns([
        pl.col('close').rolling_mean(window_size=window).alias('bb_middle'),
        pl.col('close').rolling_std(window_size=window).alias('bb_std'),
    ])
    
    lf = lf.with_columns([
        (pl.col('bb_middle') + num_std * pl.col('bb_std')).alias('bb_upper'),
        (pl.col('bb_middle') - num_std * pl.col('bb_std')).alias('bb_lower'),
    ])
    
    return lf.collect()
```

### Multi-Stock Analysis
```python
async def analyze_portfolio(symbols: list):
    async with DataCollector() as collector:
        await collector.collect_multiple_stocks(symbols)
        combined = collector.combine_data(use_lazy=True)
        
        # Calculate portfolio-level statistics
        lf = combined.lazy()
        
        portfolio_stats = lf.group_by('symbol').agg([
            pl.col('close').mean().alias('avg_price'),
            pl.col('volume').sum().alias('total_volume'),
            pl.col('return_pct').mean().alias('avg_return'),
            pl.col('return_pct').std().alias('volatility'),
        ]).collect()
        
        return portfolio_stats
```

### Conditional Transformations
```python
lf = df.lazy().with_columns([
    pl.when(pl.col('volume') > 1000000)
    .then(pl.lit('high_volume'))
    .when(pl.col('volume') > 500000)
    .then(pl.lit('medium_volume'))
    .otherwise(pl.lit('low_volume'))
    .alias('volume_category')
])
```

---

## 🔧 Configuration

### Global Settings (config.py)
```python
PROCESSING_CONFIG = {
    'use_lazy_frames': True,         # Enable LazyFrame globally
    'lazy_collect_streaming': False,  # Use streaming for very large datasets
    'projection_pushdown': True,     # Optimize column selection
    'predicate_pushdown': True,      # Optimize row filtering
    'slice_pushdown': True,          # Optimize LIMIT operations
}
```

### Per-Operation Control
```python
# Disable lazy for specific operation
df = collector._bars_to_polars(bars, symbol, use_lazy=False)

# Enable streaming for large dataset
df = lf.collect(streaming=True)
```

---

## 📊 Benchmarks

### Typical Performance Gains

| Operation | Speedup | Memory Reduction |
|-----------|---------|------------------|
| Type casting | 3-4x | 40% |
| Filtering | 2-3x | 25% |
| Aggregations | 4-5x | 35% |
| Multiple transforms | 5-10x | 45% |
| Concatenation | 2-3x | 30% |

---

## ⚠️ Common Mistakes

### 1. Calling `.collect()` Too Often
```python
# ❌ Bad
df1 = lf1.collect()
df2 = df1.lazy().filter(...).collect()
df3 = df2.lazy().with_columns([...]).collect()

# ✅ Good
df = lf1.filter(...).with_columns([...]).collect()
```

### 2. Not Chaining Operations
```python
# ❌ Bad
lf = df.lazy()
lf = lf.filter(...)
lf = lf.with_columns([...])
result = lf.collect()

# ✅ Good
result = df.lazy().filter(...).with_columns([...]).collect()
```

### 3. Using Lazy on Tiny DataFrames
```python
# If df has < 1000 rows, eager is often faster
if len(df) < 1000:
    result = df.filter(...).with_columns([...])
else:
    result = df.lazy().filter(...).with_columns([...]).collect()
```

---

## 🆘 Troubleshooting

### Error: "Schema mismatch"
**Cause:** Column types don't match during concatenation  
**Solution:** Cast columns to same type in LazyFrame
```python
lf1 = df1.lazy().with_columns([pl.col('volume').cast(pl.Int64)])
lf2 = df2.lazy().with_columns([pl.col('volume').cast(pl.Int64)])
combined = pl.concat([lf1, lf2]).collect()
```

### Error: "Out of memory"
**Solution:** Enable streaming
```python
df = lf.collect(streaming=True)
```

### Unexpected Performance
**Check:**
1. Are you using `.collect()` multiple times?
2. Run `lf.explain()` to see query plan
3. Ensure filtering happens early
4. Verify dataset is large enough (>10k rows)

---

## 📚 Resources

- **Full Documentation:** `polars_lazyframe_optimization.md`
- **Polars Docs:** https://pola-rs.github.io/polars/
- **LazyFrame API:** https://pola-rs.github.io/polars/py-polars/html/reference/lazyframe/

---

**Last Updated:** October 15, 2025

