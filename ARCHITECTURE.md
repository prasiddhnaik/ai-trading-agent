# 🏗️ System Architecture

## Overview

The AI Trading Agent is built as a **modular, event-driven system** with 6 main subsystems that communicate through well-defined interfaces.

```
┌─────────────────────────────────────────────────────────────────┐
│                        TRADING AGENT                             │
│                     (main.py orchestrator)                       │
└─────────────────────────────────────────────────────────────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        │                        │                        │
        ▼                        ▼                        ▼
┌───────────────┐        ┌──────────────┐        ┌──────────────┐
│  Market Data  │───────▶│  Features    │───────▶│  Strategy    │
│     Layer     │        │  Pipeline    │        │   Engine     │
└───────────────┘        └──────────────┘        └──────────────┘
        │                                                 │
        │                                                 ▼
        │                                         ┌──────────────┐
        │                                         │     Risk     │
        │                                         │  Management  │
        │                                         └──────────────┘
        │                                                 │
        │                                                 ▼
        │                                         ┌──────────────┐
        │                                         │  Execution   │
        │                                         │    Engine    │
        │                                         └──────────────┘
        │                                                 │
        ▼                                                 ▼
┌───────────────────────────────────────────────────────────────┐
│                    Monitoring & Alerting                       │
└───────────────────────────────────────────────────────────────┘
```

## 1. Market Data Layer

**Location**: `src/market_data/`

**Purpose**: Responsible for fetching, storing, and validating market data.

### Components

#### DataIngestor (`data_ingestor.py`)
- **Role**: Fetches OHLCV data from multiple sources
- **Data Sources**:
  - Yahoo Finance (free, primary)
  - Alpaca (paper/live trading)
  - Extensible to add more (Binance, IB, etc.)
- **Features**:
  - Automatic fallback between sources
  - Rate limit handling
  - Historical and live data fetching

#### DataStore (`data_store.py`)
- **Role**: Persists data to disk
- **Storage Format**: Parquet (efficient, compressed)
- **Capabilities**:
  - Save/load raw OHLCV data
  - Save/load processed features
  - Save/load trained models
  - Incremental updates (append new data)

#### DataValidator (`data_validator.py`)
- **Role**: Ensures data quality
- **Checks**:
  - OHLC relationship validity (high ≥ low, etc.)
  - Missing data detection
  - Price spike detection (potential errors)
  - Volume consistency
- **Actions**:
  - Remove invalid rows
  - Interpolate missing values
  - Generate quality reports

### Data Flow

```
External API → DataIngestor → DataValidator → DataStore → Features
                    │                                         
                    └─────────────► Strategy (live data)
```

## 2. Feature Engineering Layer

**Location**: `src/features/`

**Purpose**: Transforms raw OHLCV into predictive features.

### Components

#### TechnicalIndicators (`technical_indicators.py`)
- **30+ Indicators**:
  - **Trend**: SMA, EMA, MACD
  - **Momentum**: RSI, Stochastic
  - **Volatility**: Bollinger Bands, ATR
  - **Volume**: OBV, Volume Ratios
  - **Strength**: ADX, DI+, DI-

#### FeaturePipeline (`feature_pipeline.py`)
- **Role**: Orchestrates feature creation
- **Process**:
  1. Compute technical indicators
  2. Calculate returns (multiple horizons)
  3. Add volatility measures
  4. Detect market regimes
  5. Add time-based features
  6. Normalize (optional)

#### LabelGenerator
- **Role**: Creates labels for ML training
- **Label Types**:
  - **Classification**: Up/Down/Neutral
  - **Regression**: Future returns
  - **Ranking**: Quintile of returns

### Feature Categories

```python
# Price Features
- open, high, low, close, volume

# Moving Averages (Trend)
- sma_20, sma_50, sma_200
- ema_12, ema_26

# Momentum
- rsi_14, macd, macd_signal, macd_hist
- stoch_k, stoch_d

# Volatility
- bb_upper, bb_middle, bb_lower, bb_position
- atr_14, volatility_10/20/50

# Volume
- obv, volume_ma_20, volume_ratio

# Regime
- regime_trending, regime_high_volatility
- regime_high_volume

# Returns
- returns_1, returns_5, returns_15, returns_30
- log_returns_1, log_returns_5

# Time
- hour, day_of_week, month
- market_open, market_close
```

## 3. Strategy Engine

**Location**: `src/strategy/`

**Purpose**: Generates trading signals based on features.

### Architecture

```
┌─────────────────┐     ┌─────────────────┐
│  Rule-Based     │     │   ML Strategy   │
│   Strategy      │     │                 │
└────────┬────────┘     └────────┬────────┘
         │                       │
         └──────┬────────────────┘
                ▼
        ┌──────────────┐
        │    Signal    │
        │  Aggregator  │
        └──────────────┘
                │
                ▼
         final_signal (-1 to 1)
```

### Rule-Based Strategy (`rule_based.py`)

**Signal Components** (weighted):
```python
signal = (
    0.30 * ma_crossover +      # Trend following
    0.25 * rsi_signal +         # Mean reversion
    0.20 * macd_signal +        # Momentum
    0.15 * bb_signal +          # Volatility
    0.10 * volume_filter        # Confirmation
)
```

**Variants**:
- `TrendFollowingStrategy`: Only trades in trending markets
- `MeanReversionStrategy`: Only trades in ranging markets

### ML Strategy (`ml_strategy.py`)

**Workflow**:
```
Historical Data → Features → Labels → Train Model → Predictions
                     ↓                      ↓
              Select Features         Save Model
```

**Models Supported**:
- XGBoost (default, best for tabular data)
- LightGBM (faster, similar performance)
- Neural Networks (experimental)

**Prediction**:
```python
# Model outputs probability distribution
[P(down), P(neutral), P(up)]

# Convert to signal
signal = P(up) - P(down)

# Apply confidence filter
if max(P) < threshold:
    signal *= 0.3  # Reduce low-confidence signals
```

### Signal Aggregator (`signal_aggregator.py`)

**Combines Strategies**:
```python
final_signal = (
    weight_rule * rule_signal +
    weight_ml * ml_signal
)

# Apply regime filters
if high_volatility:
    final_signal *= 0.7

if high_volume:
    final_signal *= 1.2

# Smooth to reduce noise
final_signal = rolling_mean(final_signal, 3)
```

## 4. Risk Management Layer

**Location**: `src/risk/`

**Purpose**: Ensures trades don't violate risk constraints.

### Position Sizer (`position_sizer.py`)

**Calculation**:
```python
# 1. Base size (% of capital)
base_size = capital * max_position_pct

# 2. Adjust for signal strength
adjusted_size = base_size * abs(signal)

# 3. Adjust for volatility (risk parity)
target_vol = 0.02  # 2% target
vol_adjusted = adjusted_size * (target_vol / volatility)

# 4. Convert to shares
quantity = int(vol_adjusted / price)

# 5. Check exposure limits
if total_exposure + quantity * price > max_exposure:
    quantity = reduce_to_fit()
```

**Kelly Criterion** (optional):
```python
kelly = (win_rate * avg_win - (1-win_rate) * avg_loss) / avg_win
position_size = capital * kelly * 0.5  # Half-Kelly for safety
```

### Risk Filter

**Checks Before Each Trade**:
```python
# Daily loss limit
if daily_loss > -3%:
    halt_trading()

# Maximum drawdown
if (peak - current) / peak > 15%:
    halt_trading()

# Position size
if position > 5% of capital:
    reject_trade()
```

**Stop Loss / Take Profit**:
```python
stop_loss = entry_price * (1 - 0.02)     # 2% stop
take_profit = entry_price * (1 + 0.06)   # 6% target (3:1 R:R)
```

## 5. Execution Engine

**Location**: `src/execution/`

**Purpose**: Manages orders and interfaces with brokers.

### Order Manager (`order_manager.py`)

**Order Lifecycle**:
```
Create → Submit → Pending → Filled → Update Position
           │                  │
           ├─→ Rejected ──────┘
           └─→ Cancelled ─────┘
```

**Position Tracking**:
```python
class Position:
    - quantity (+ for long, - for short)
    - avg_price
    - unrealized_pnl
    - realized_pnl
    
    def update_pnl(current_price):
        if long:
            unrealized = (current - avg) * quantity
        else:
            unrealized = (avg - current) * quantity
```

### Broker Interface (`broker_interface.py`)

**Abstract Interface**:
```python
class BrokerInterface(ABC):
    @abstractmethod
    def connect()
    def submit_order(order)
    def cancel_order(order_id)
    def get_account_info()
    def get_positions()
```

**Implementations**:
- **PaperBroker**: Simulated trading
- **AlpacaBroker**: Alpaca API integration
- **Extensible**: Add your own (IB, TD Ameritrade, etc.)

### Execution Engine

**Features**:
- Slippage modeling (conservative/moderate/aggressive)
- Spread checking
- Order type selection (market/limit)
- Partial fill handling

## 6. Monitoring & Control

**Location**: `src/monitoring/`

**Purpose**: Track performance and send alerts.

### Alert Manager (`alerts.py`)

**Channels**:
- Console (always on)
- Telegram (optional)
- Discord (optional)
- Email (extensible)

**Alert Types**:
```python
- daily_loss_limit_alert()
- position_size_breach_alert()
- data_feed_down_alert()
- strategy_stopped_alert()
- high_pnl_alert()
- trade_executed_alert()
- daily_summary_alert()
```

### Performance Tracker (`performance_tracker.py`)

**Tracks**:
```python
# Return Metrics
- Total Return %
- Sharpe Ratio
- Sortino Ratio

# Trade Stats
- Win Rate
- Average Win/Loss
- Profit Factor
- Risk/Reward Ratio

# Risk Metrics
- Maximum Drawdown
- Volatility
- VAR/CVAR

# Efficiency
- Expectancy
- Recovery Factor
```

**Equity Curve**:
```python
equity_curve = [
    {'timestamp': t1, 'capital': 100000},
    {'timestamp': t2, 'capital': 101250},
    {'timestamp': t3, 'capital': 99800},
    ...
]
```

## 7. Backtesting Engine

**Location**: `src/backtest/`

**Purpose**: Simulate strategy on historical data.

### Backtester (`backtester.py`)

**Process**:
```
1. Load Historical Data
   ↓
2. For Each Timestamp:
   ├─ Generate Signals
   ├─ Check Risk Limits
   ├─ Size Positions
   ├─ Execute Trades (simulated)
   └─ Update Positions & Capital
   ↓
3. Generate Performance Report
```

**Realism Features**:
- Commission costs (0.1% default)
- Slippage (0.05% default)
- Proper position tracking
- Risk limit enforcement
- No lookahead bias

**Output**:
```python
results = {
    'metrics': {...},
    'trades': [...],
    'equity_curve': DataFrame,
    'final_capital': float,
    'total_return_pct': float
}
```

## Data Flow Example

### End-to-End Trade Execution

```
1. MARKET DATA
   YFinance API → fetch AAPL 5min bars → validate → store

2. FEATURES
   OHLCV → compute indicators → create features → normalize

3. STRATEGY
   features → rule_based_signal (0.7) + ml_signal (0.8)
   → aggregated_signal (0.75)

4. RISK MANAGEMENT
   signal=0.75, price=$150, volatility=0.02
   → calculate position: 10 shares
   → check limits: ✓ pass

5. EXECUTION
   create_order(AAPL, BUY, 10)
   → apply slippage: $150.15
   → submit to broker
   → update position

6. MONITORING
   → log trade
   → send alert: "✅ Bought 10 AAPL @ $150.15"
   → update performance metrics
```

## Configuration System

### Config Hierarchy

```
config.yaml (defaults)
    ↓
.env (sensitive data)
    ↓
Runtime overrides
```

### Key Configuration Sections

```yaml
trading:
  - mode, capital, symbols

strategy:
  - mode, weights, parameters

risk:
  - limits, stop loss, take profit

execution:
  - order types, slippage model

data:
  - sources, timeframe, history

monitoring:
  - alerts, channels, frequency
```

## Error Handling & Resilience

### Fault Tolerance

```python
# Data source fallback
primary_source.fetch() 
  → fails → backup_source.fetch()

# Order rejection handling
submit_order()
  → rejected → log error + alert
  → continue (don't crash)

# Risk limit breaches
check_limits()
  → failed → halt trading
  → send alert → safe state
```

### Logging

```python
# Structured logging
logger.info("Trade executed", extra={
    'symbol': 'AAPL',
    'side': 'buy',
    'quantity': 10,
    'price': 150.15
})

# Levels: DEBUG, INFO, WARNING, ERROR
# Outputs: console + file (rotated)
```

## Performance Considerations

### Optimization Points

1. **Data Fetching**: Cache frequently accessed data
2. **Feature Computation**: Vectorized operations (NumPy)
3. **Strategy Evaluation**: Parallel processing for multiple symbols
4. **Backtesting**: Progress tracking, early stopping on failures

### Scalability

- **Symbols**: Can handle 50+ symbols (limited by API rate limits)
- **Frequency**: Works for 1min to 1day timeframes
- **History**: Efficiently processes years of data
- **Models**: Supports ensemble of multiple ML models

## Testing Strategy

### Recommended Testing Workflow

```
1. Unit Tests (Python functions)
   ↓
2. Integration Tests (Component interaction)
   ↓
3. Backtest (Historical simulation)
   ↓
4. Paper Trade (Live data, no money)
   ↓
5. Live Trade (Small capital)
   ↓
6. Scale Up (Gradually increase)
```

## Security Considerations

### API Key Management
- Store in `.env` (not in git)
- Never log API keys
- Use paper trading keys for development

### Risk Controls
- Hard-coded maximum position sizes
- Automatic trading halts
- Manual override capability

## Extension Points

### Adding New Components

1. **New Data Source**: Extend `DataSource` class
2. **New Strategy**: Extend `RuleBasedStrategy`
3. **New Broker**: Implement `BrokerInterface`
4. **New Alert Channel**: Extend `AlertChannel`
5. **New ML Model**: Add to `MLStrategy._train_*` methods

### Example: Custom Strategy

```python
from src.strategy import RuleBasedStrategy

class MyCustomStrategy(RuleBasedStrategy):
    def generate_signals(self, df):
        # Your logic here
        df['signal'] = your_calculation()
        return df
```

## Monitoring in Production

### Health Checks
- Data feed status
- Broker connection
- Open positions
- Cash balance
- Daily PnL

### Alerts
- Critical: Trading halted, data feed down
- Warning: Position size breach, low confidence
- Info: Trade executed, daily summary

### Dashboards (Future Enhancement)
- Real-time equity curve
- Position heatmap
- Signal history
- Performance metrics

---

This architecture provides a solid foundation for algorithmic trading while remaining modular and extensible. Each component can be improved or replaced independently without affecting the others.

