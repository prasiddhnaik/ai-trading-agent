# 🤖 AI Trading Agent - Protocol 343 Guilty Spark

*"Greetings! I am the Monitor of Installation 04. I will ensure optimal trading performance."*

A sophisticated, production-ready algorithmic trading system that combines rule-based strategies with machine learning to automate trading decisions with comprehensive risk management.

## 🎯 Overview

This AI Trading Agent is a **complete, modular trading system** designed with 6 main subsystems that work together to execute profitable trades while managing risk:

```
┌─────────────────────────────────────────────────────────┐
│                   AI TRADING AGENT                      │
├─────────────────────────────────────────────────────────┤
│  1. Market Data Layer    → "What's happening?"          │
│  2. Feature Engineering  → "How do we describe it?"     │
│  3. Strategy Engine      → "What should we do?"         │
│  4. Risk Management      → "Can we afford it?"          │
│  5. Execution Engine     → "Place orders smartly"       │
│  6. Monitoring System    → "Is it working?"             │
└─────────────────────────────────────────────────────────┘
```

## ✨ Key Features

### 🔥 Core Capabilities

- **Multi-Strategy System**: Combines rule-based and ML strategies
- **Comprehensive Risk Management**: Position sizing, stop losses, drawdown limits
- **Multiple Trading Modes**: Backtest, paper trade, or live trade
- **Real-time Monitoring**: Alerts via Telegram, Discord, or console
- **Professional Backtesting**: Realistic simulation with slippage and commissions
- **Multiple Broker Support**: Alpaca, with extensible broker interface
- **Advanced Features**: Technical indicators, regime detection, ML predictions

### 📊 Technical Indicators

- Moving Averages (SMA, EMA)
- Momentum: RSI, MACD, Stochastic
- Volatility: Bollinger Bands, ATR
- Trend: ADX, Directional Indicators
- Volume: OBV, Volume Ratios
- Regime Detection: Trending vs Ranging, High vs Low Volatility

### 🧠 Machine Learning

- **Models**: XGBoost, LightGBM, Neural Networks
- **Features**: 30+ technical indicators and price patterns
- **Labels**: Classification (up/down/neutral) or regression (returns)
- **Ensemble**: Combine multiple models for robust predictions

### ⚡ Risk Management

- Max position size per asset (default 5%)
- Max total exposure (default 80%)
- Daily loss limits (default 3%)
- Maximum drawdown limits
- Per-trade stop losses and take profits
- Dynamic position sizing based on volatility

## 🚀 Quick Start

### Installation

```bash
# Clone or navigate to the project
cd /Users/prasiddhnaik/Desktop/trade

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment variables
cp .env.example .env
# Edit .env with your API keys
```

### Configuration

Edit `config.yaml` to customize:

```yaml
trading:
  mode: paper  # paper, backtest, live
  capital: 100000
  symbols:
    - AAPL
    - MSFT
    - GOOGL

strategy:
  mode: hybrid  # rule_based, ml, hybrid
  
risk:
  max_position_size_pct: 5.0
  max_daily_loss_pct: 3.0
```

### Running the Agent

**Backtest Mode** (Test on historical data):
```bash
python main.py
# Set mode: backtest in config.yaml
```

**Paper Trading Mode** (Live data, simulated trades):
```bash
python main.py
# Set mode: paper in config.yaml
```

**Live Trading Mode** (Real money - use with caution!):
```bash
python main.py
# Set mode: live in config.yaml
# Ensure proper API keys are configured
```

## 📁 Project Structure

```
trade/
├── main.py                      # Main orchestration
├── config.yaml                  # Configuration
├── requirements.txt             # Dependencies
├── .env.example                # Environment template
│
├── src/
│   ├── market_data/            # Data ingestion & storage
│   │   ├── data_ingestor.py   # Fetch from APIs
│   │   ├── data_store.py      # Persist data
│   │   └── data_validator.py  # Quality checks
│   │
│   ├── features/               # Feature engineering
│   │   ├── technical_indicators.py
│   │   └── feature_pipeline.py
│   │
│   ├── strategy/               # Trading strategies
│   │   ├── rule_based.py      # Technical rules
│   │   ├── ml_strategy.py     # ML predictions
│   │   └── signal_aggregator.py
│   │
│   ├── risk/                   # Risk management
│   │   └── position_sizer.py  # Size & filter trades
│   │
│   ├── execution/              # Order execution
│   │   ├── order_manager.py   # Track orders
│   │   └── broker_interface.py # Broker APIs
│   │
│   ├── monitoring/             # Monitoring & alerts
│   │   ├── alerts.py
│   │   └── performance_tracker.py
│   │
│   ├── backtest/               # Backtesting engine
│   │   └── backtester.py
│   │
│   └── utils/                  # Utilities
│       ├── config_loader.py
│       └── logger.py
│
├── data/                       # Data storage
│   ├── raw/                   # Raw market data
│   ├── processed/             # Processed features
│   └── models/                # Trained ML models
│
└── logs/                      # Log files
```

## 🎓 How It Works

### 1. Market Data Layer

**Purpose**: Fetch and validate market data

```python
from src.market_data import DataIngestor

ingestor = DataIngestor()
df = ingestor.fetch_historical('AAPL', start_date, end_date)
```

**Features**:
- Multiple data sources (Yahoo Finance, Alpaca)
- Automatic fallback to backup sources
- Data validation and cleaning
- Missing data handling

### 2. Feature Engineering

**Purpose**: Transform raw data into predictive features

```python
from src.features import FeaturePipeline

pipeline = FeaturePipeline()
df_features = pipeline.create_features(df)
```

**Creates**:
- 30+ technical indicators
- Return metrics (1, 5, 15, 30 period)
- Volatility measures
- Regime indicators
- Time-based features

### 3. Strategy Engine

**Purpose**: Generate trading signals

**Rule-Based Strategy**:
```python
from src.strategy import RuleBasedStrategy

strategy = RuleBasedStrategy()
df = strategy.generate_signals(df)  # Adds 'signal' column (-1 to 1)
```

**ML Strategy**:
```python
from src.strategy import MLStrategy

ml_strategy = MLStrategy()
ml_strategy.train(historical_data)
df = ml_strategy.generate_signals(df)
```

**Signal Aggregation**:
```python
from src.strategy import SignalAggregator

aggregator = SignalAggregator(rule_strategy, ml_strategy)
df = aggregator.generate_signals(df)  # Combines both
```

### 4. Risk Management

**Purpose**: Size positions and enforce risk limits

```python
from src.risk import PositionSizer, RiskFilter

# Calculate position size
sizer = PositionSizer(capital=100000)
position = sizer.calculate_position_size(
    symbol='AAPL',
    signal=0.8,
    current_price=150,
    volatility=0.02
)

# Check risk limits
risk_filter = RiskFilter()
allowed, reason = risk_filter.check_trade_allowed(capital, trade_value)
```

### 5. Execution Engine

**Purpose**: Execute orders through broker

```python
from src.execution import OrderManager, PaperBroker, ExecutionEngine

# Create order
order_manager = OrderManager()
order = order_manager.create_order('AAPL', 'buy', 10)

# Execute through broker
broker = PaperBroker()
execution = ExecutionEngine(broker)
execution.execute_order(order, current_price=150)
```

### 6. Monitoring System

**Purpose**: Track performance and send alerts

```python
from src.monitoring import AlertManager, PerformanceTracker

# Send alerts
alerts = AlertManager()
alerts.trade_executed_alert('AAPL', 'buy', 10, 150)

# Track performance
tracker = PerformanceTracker(initial_capital=100000)
tracker.record_trade(trade_info)
metrics = tracker.get_metrics()
```

## 📈 Backtesting

Run comprehensive backtests to evaluate strategies:

```python
from src.backtest import run_backtest
from src.strategy import SignalAggregator, RuleBasedStrategy

strategy = SignalAggregator(RuleBasedStrategy())

results = run_backtest(
    symbols=['AAPL', 'MSFT'],
    start_date='2022-01-01',
    end_date='2024-12-01',
    strategy=strategy
)

print(f"Total Return: {results['total_return_pct']:.2f}%")
print(f"Sharpe Ratio: {results['metrics']['sharpe_ratio']:.2f}")
print(f"Max Drawdown: {results['metrics']['max_drawdown']:.2f}%")
```

**Backtest Features**:
- Realistic slippage and commissions
- Proper position tracking
- Risk limit enforcement
- Comprehensive performance metrics

## 🎯 Strategy Configuration

### Rule-Based Strategy

Customize in `config.yaml`:

```yaml
strategy:
  rule_based:
    fast_ma_period: 20
    slow_ma_period: 50
    rsi_period: 14
    rsi_oversold: 30
    rsi_overbought: 70
```

**Signal Components**:
- Moving Average Crossover (30%)
- RSI Mean Reversion (25%)
- MACD Momentum (20%)
- Bollinger Bands (15%)
- Volume Confirmation (10%)

### ML Strategy

```yaml
strategy:
  ml:
    model_type: xgboost  # xgboost, lightgbm, neural_net
    features:
      - returns_1
      - rsi
      - macd
      - bb_position
      - volume_ratio
      - volatility
    prediction_threshold: 0.6
    retrain_frequency_days: 7
```

**Training Process**:
1. Fetch historical data
2. Generate features
3. Create labels (classification or regression)
4. Train model (XGBoost, LightGBM, or Neural Net)
5. Save for inference

### Hybrid Mode

Combines both strategies:

```yaml
strategy:
  mode: hybrid
  signal_weights:
    rule_based: 0.3
    ml_model: 0.7
```

## 🛡️ Risk Management Configuration

```yaml
risk:
  max_position_size_pct: 5.0      # Max 5% per position
  max_total_exposure_pct: 80.0    # Max 80% deployed
  max_daily_loss_pct: 3.0         # Stop at -3% daily
  max_drawdown_pct: 15.0          # Stop at -15% drawdown
  stop_loss_pct: 2.0              # Per-trade stop loss
  take_profit_pct: 6.0            # Per-trade take profit (3:1 R:R)
```

**Safety Features**:
- ✅ Automatic trading halt on limit breach
- ✅ Position size validation
- ✅ Exposure tracking
- ✅ Stop loss and take profit enforcement
- ✅ Daily and total drawdown limits

## 📊 Performance Metrics

The system tracks comprehensive metrics:

### Return Metrics
- Total Return %
- Average Trade Return
- Best/Worst Trade
- Sharpe Ratio

### Trade Statistics
- Number of Trades
- Win Rate
- Average Win/Loss
- Risk/Reward Ratio
- Profit Factor

### Risk Metrics
- Maximum Drawdown
- Volatility
- Exposure Time
- Expectancy

## 🔔 Alert System

Configure alerts in `config.yaml`:

```yaml
monitoring:
  alert_channels:
    - console
    - telegram
    # - discord
  
  alerts:
    daily_loss_limit: true
    position_size_breach: true
    data_feed_down: true
    high_pnl_moves: true
```

**Alert Types**:
- 🚨 Trading halted (risk limits)
- ✅ Trade executed
- ⚠️ Position size breach
- 📉 Significant PnL moves
- 🛑 Data feed issues
- 📊 Daily summary

## 🔧 Advanced Usage

### Custom Strategy

Create your own strategy:

```python
from src.strategy.rule_based import RuleBasedStrategy

class MyStrategy(RuleBasedStrategy):
    def generate_signals(self, df):
        df = df.copy()
        
        # Your custom logic here
        df['signal'] = ...
        
        return df
```

### Custom Broker

Implement a new broker:

```python
from src.execution.broker_interface import BrokerInterface

class MyBroker(BrokerInterface):
    def connect(self):
        # Connect to your broker
        pass
    
    def submit_order(self, order):
        # Submit order
        pass
    
    # ... implement other methods
```

### ML Model Training

Train and save custom models:

```python
from src.strategy import MLStrategy
from src.features import FeaturePipeline

pipeline = FeaturePipeline()
strategy = MLStrategy(feature_pipeline=pipeline)

# Train on historical data
strategy.train(historical_df, horizon=5)

# Save model
strategy.save_model('data/models/my_model.pkl')

# Load later
strategy.load_model('data/models/my_model.pkl')
```

## ⚠️ Important Warnings

### Before Live Trading

1. **Test Thoroughly**: Run extensive backtests
2. **Paper Trade First**: Validate with paper trading for weeks
3. **Start Small**: Begin with minimal capital
4. **Monitor Closely**: Watch the system carefully
5. **Have Kill Switches**: Know how to stop trading immediately

### Risk Disclaimers

- ⚠️ **Past performance ≠ future returns**
- ⚠️ **Trading involves risk of loss**
- ⚠️ **You can lose more than you invest** (with leverage)
- ⚠️ **This is NOT financial advice**
- ⚠️ **Markets are adversarial and non-stationary**
- ⚠️ **Follow all legal/regulatory requirements**

### Best Practices

1. **Always use stop losses**
2. **Never risk more than you can afford to lose**
3. **Diversify across symbols**
4. **Monitor data feed health**
5. **Keep detailed logs**
6. **Review performance regularly**
7. **Adjust strategies as markets change**

## 🔍 Troubleshooting

### Data Feed Issues

```python
# Check data source health
from src.market_data import DataIngestor

ingestor = DataIngestor()
is_healthy = ingestor.is_healthy()
```

### ML Model Not Loading

```bash
# Retrain the model
python main.py
# Ensure strategy.mode is 'ml' or 'hybrid'
```

### Risk Limits Halting Trading

Check `logs/trading_agent.log` for details:
```bash
tail -f logs/trading_agent.log
```

Reset daily limits:
```python
from src.risk import RiskFilter

risk_filter = RiskFilter()
risk_filter.reset_daily_limits(current_capital)
```

## 📚 References & Resources

### Technical Analysis
- [TA-Lib Documentation](https://ta-lib.org/)
- [pandas-ta](https://github.com/twopirllc/pandas-ta)

### Machine Learning for Trading
- *Advances in Financial Machine Learning* by Marcos López de Prado
- *Machine Learning for Algorithmic Trading* by Stefan Jansen

### Backtesting
- [Backtrader Documentation](https://www.backtrader.com/)
- [VectorBT Documentation](https://vectorbt.dev/)

### Risk Management
- [Position Sizing Techniques](https://www.investopedia.com/terms/p/positionsizing.asp)
- [Kelly Criterion](https://www.investopedia.com/articles/trading/04/091504.asp)

## 🤝 Contributing

This is a personal project, but feel free to:
- Report bugs
- Suggest features
- Share your results (with caution about revealing strategies)

## 📄 License

This project is for educational purposes. Use at your own risk.

## 🎮 Easter Egg

*"I am 343 Guilty Spark. I am the Monitor of Installation 04. And I have the solution to your trading problems."*

The "Protocol 343 Guilty Spark" theme is a playful reference to Halo's AI character. Like Guilty Spark, this AI agent:
- Operates autonomously
- Makes calculated decisions
- Monitors and protects (your capital)
- Speaks in precise, analytical terms
- Has access to vast knowledge (market data)

---

**Remember**: *"This is not financial advice. Markets are adversarial. Trade responsibly."*

**Good luck, Reclaimer.** 🚀

