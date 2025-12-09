# 🗄️ Database Setup Guide

## Overview

The AI Trading Agent uses **PostgreSQL** as the primary database with automatic fallback to **SQLite** for local development.

## Database Schema

### Tables Overview

```
📊 Market Data
├─ market_data          Historical OHLCV data
└─ signals              Trading signals generated

💼 Trading Operations
├─ orders               Order history and status
├─ positions            Current open positions
└─ trades               Completed round-trip trades

🧠 Strategy & ML
├─ ml_models            ML model metadata and versions
└─ signals              Strategy signals with features

📈 Performance & Analytics
├─ daily_performance    Daily performance snapshots
├─ equity_curve         Intraday capital tracking
└─ risk_events          Risk limit breaches

🔧 System & Monitoring
├─ system_logs          System event logs
├─ agent_state          Agent configuration state
└─ alerts               Alert history
```

## Quick Setup

### Option 1: PostgreSQL (Recommended for Production)

#### 1. Install PostgreSQL

**Mac (Homebrew)**:
```bash
brew install postgresql@15
brew services start postgresql@15
```

**Ubuntu/Debian**:
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
```

**Windows**:
Download from [postgresql.org](https://www.postgresql.org/download/windows/)

#### 2. Create Database

```bash
# Connect to PostgreSQL
psql postgres

# Create database and user
CREATE DATABASE trading_agent;
CREATE USER trader WITH PASSWORD 'your_password_here';
GRANT ALL PRIVILEGES ON DATABASE trading_agent TO trader;
\q
```

#### 3. Configure Environment

Edit `.env`:
```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=trading_agent
DB_USER=trader
DB_PASSWORD=your_password_here
```

#### 4. Run Setup Script

```bash
python setup_database.py
```

### Option 2: SQLite (Automatic Fallback)

If PostgreSQL is not available, the system automatically uses SQLite:

- **Location**: `data/trading_agent.db`
- **No setup required** - automatically created
- **Good for**: Development, testing, single-user
- **Limitations**: Slower for large datasets, no concurrent writes

## Schema Details

### Core Trading Tables

#### `orders`
```sql
id, order_id, broker_order_id, symbol, side, quantity,
filled_quantity, order_type, limit_price, stop_price,
filled_price, commission, status, created_at, submitted_at, filled_at
```

**Purpose**: Track all orders from creation to completion

#### `positions`
```sql
id, symbol, quantity, avg_price, current_price,
unrealized_pnl, realized_pnl, opened_at, last_updated, status
```

**Purpose**: Track current open positions

#### `trades`
```sql
id, symbol, side, quantity, entry_price, exit_price,
pnl, pnl_pct, commission, entry_time, exit_time,
duration_seconds, strategy, signal_strength
```

**Purpose**: Store completed round-trip trades for analysis

### Performance Tables

#### `daily_performance`
```sql
date, starting_capital, ending_capital, daily_return,
daily_pnl, num_trades, num_winners, num_losers,
gross_profit, gross_loss, max_drawdown, sharpe_ratio
```

**Purpose**: Daily performance snapshots

#### `equity_curve`
```sql
timestamp, capital, cash, position_value, num_positions
```

**Purpose**: Intraday capital tracking (every update cycle)

### Useful Views

#### `v_open_positions`
Real-time view of all open positions with PnL

#### `v_recent_trades`
Last 100 trades with outcome classification

#### `v_performance_summary`
Overall performance metrics (win rate, avg win/loss, etc.)

## Using the Database

### Python API

```python
from src.database import DatabaseManager

# Initialize
db = DatabaseManager()

# Save market data
db.save_market_data(df, symbol='AAPL', timeframe='5min')

# Load market data
df = db.load_market_data('AAPL', '5min', start_date, end_date)

# Save an order
db.save_order({
    'order_id': 'abc123',
    'symbol': 'AAPL',
    'side': 'buy',
    'quantity': 10,
    'status': 'filled',
    # ... other fields
})

# Get open positions
positions = db.get_open_positions()

# Save a trade
db.save_trade({
    'symbol': 'AAPL',
    'side': 'long',
    'quantity': 10,
    'entry_price': 150.0,
    'exit_price': 155.0,
    'pnl': 50.0,
    # ... other fields
})

# Get performance summary
summary = db.get_performance_summary()

# Log risk event
db.log_risk_event({
    'event_type': 'daily_loss',
    'severity': 'error',
    'message': 'Daily loss limit exceeded',
    'capital': 97000,
    'threshold_value': 3.0,
    'actual_value': 3.2,
    'action_taken': 'trading_halted'
})

# Close connection
db.close()
```

### Direct SQL Queries

```python
# Execute custom query
df = db.execute_query("""
    SELECT symbol, AVG(pnl) as avg_pnl, COUNT(*) as num_trades
    FROM trades
    WHERE exit_time >= :start_date
    GROUP BY symbol
    ORDER BY avg_pnl DESC
""", {'start_date': start_date})

# Execute statement
db.execute_statement("""
    UPDATE positions
    SET current_price = :price
    WHERE symbol = :symbol
""", {'symbol': 'AAPL', 'price': 155.0})
```

## Common Queries

### Get All Winning Trades
```sql
SELECT * FROM trades 
WHERE pnl > 0 
ORDER BY pnl DESC;
```

### Calculate Win Rate by Symbol
```sql
SELECT 
    symbol,
    COUNT(*) as total_trades,
    SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as wins,
    ROUND(SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END)::NUMERIC / COUNT(*) * 100, 2) as win_rate
FROM trades
GROUP BY symbol
ORDER BY win_rate DESC;
```

### Get Daily Returns
```sql
SELECT 
    date,
    daily_return,
    num_trades,
    CASE 
        WHEN daily_return > 0 THEN 'profit'
        ELSE 'loss'
    END as outcome
FROM daily_performance
ORDER BY date DESC
LIMIT 30;
```

### Find Best/Worst Trading Days
```sql
-- Best days
SELECT date, daily_pnl, daily_return, num_trades
FROM daily_performance
ORDER BY daily_pnl DESC
LIMIT 10;

-- Worst days
SELECT date, daily_pnl, daily_return, num_trades
FROM daily_performance
ORDER BY daily_pnl ASC
LIMIT 10;
```

### Analyze Strategy Performance
```sql
SELECT 
    strategy,
    COUNT(*) as num_trades,
    AVG(pnl) as avg_pnl,
    SUM(pnl) as total_pnl,
    AVG(signal_strength) as avg_signal
FROM trades
WHERE strategy IS NOT NULL
GROUP BY strategy
ORDER BY total_pnl DESC;
```

## Database Maintenance

### Backup Database

**PostgreSQL**:
```bash
pg_dump trading_agent > backup_$(date +%Y%m%d).sql
```

**SQLite**:
```bash
cp data/trading_agent.db data/trading_agent_backup_$(date +%Y%m%d).db
```

### Restore Database

**PostgreSQL**:
```bash
psql trading_agent < backup_20241209.sql
```

**SQLite**:
```bash
cp data/trading_agent_backup_20241209.db data/trading_agent.db
```

### Clean Old Data

Run the cleanup function:
```python
from src.database import DatabaseManager

db = DatabaseManager()
db.cleanup_old_data()  # Removes logs older than 30 days
```

Or manually:
```sql
-- Remove old logs
DELETE FROM system_logs 
WHERE created_at < NOW() - INTERVAL '30 days';

-- Remove old equity curve data
DELETE FROM equity_curve 
WHERE created_at < NOW() - INTERVAL '90 days';
```

## Performance Optimization

### Indexes

The schema includes indexes on frequently queried columns:
- `market_data`: symbol, timestamp
- `orders`: symbol, status, created_at
- `trades`: symbol, entry_time, exit_time
- `signals`: symbol, timestamp, strategy

### Connection Pooling

The DatabaseManager uses connection pooling:
- Pool size: 5 connections
- Max overflow: 10 additional connections
- Pre-ping: Validates connections before use

### Query Tips

1. **Use parameterized queries** to prevent SQL injection
2. **Limit results** when fetching large datasets
3. **Use views** for complex, repeated queries
4. **Batch inserts** when saving multiple records

## Monitoring

### Check Database Size

**PostgreSQL**:
```sql
SELECT pg_size_pretty(pg_database_size('trading_agent'));
```

**SQLite**:
```bash
ls -lh data/trading_agent.db
```

### Check Table Sizes

```sql
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

### Monitor Active Connections

```sql
SELECT count(*) FROM pg_stat_activity 
WHERE datname = 'trading_agent';
```

## Troubleshooting

### Connection Refused

```bash
# Check if PostgreSQL is running
brew services list  # Mac
sudo systemctl status postgresql  # Linux

# Start PostgreSQL
brew services start postgresql@15  # Mac
sudo systemctl start postgresql  # Linux
```

### Authentication Failed

1. Check credentials in `.env`
2. Verify user exists: `psql -U trader -d trading_agent`
3. Reset password:
```sql
ALTER USER trader WITH PASSWORD 'new_password';
```

### Schema Already Exists

If re-running setup:
```sql
DROP SCHEMA public CASCADE;
CREATE SCHEMA public;
```

Or drop specific tables:
```sql
DROP TABLE IF EXISTS orders, positions, trades CASCADE;
```

### SQLite Locked

If using SQLite and getting "database is locked":
1. Close all connections
2. Check for hanging processes
3. Delete `.db-journal` file if exists

## Integration with Trading Agent

The database automatically integrates with all components:

### Market Data Layer
- Stores OHLCV data
- Faster retrieval than file-based storage

### Strategy Engine
- Logs all signals generated
- Enables signal backtesting

### Execution Engine
- Tracks order lifecycle
- Maintains position state

### Risk Management
- Logs risk events
- Tracks breaches

### Performance Tracking
- Stores equity curve
- Calculates metrics

## Best Practices

1. **Backup Regularly**: Daily backups before live trading
2. **Monitor Size**: Keep database size manageable
3. **Clean Old Data**: Remove unnecessary logs
4. **Use Transactions**: Ensure data consistency
5. **Index Wisely**: Add indexes for frequent queries
6. **Test Queries**: Verify performance on large datasets

## Next Steps

1. ✅ Run `python setup_database.py`
2. ✅ Verify connection works
3. ✅ Run trading agent to populate data
4. ✅ Query database to analyze performance
5. ✅ Set up regular backups

---

**Database is the heart of the trading system - it preserves all your trading history and enables deep analysis!**

📊 **Happy querying!**

