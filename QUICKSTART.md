# 🚀 Quick Start Guide

Get your AI Trading Agent up and running in 5 minutes!

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Configure Environment (Optional for Paper Trading)

```bash
cp .env.example .env
```

For **paper trading only**, you don't need API keys. The system will use free Yahoo Finance data.

For **Alpaca integration** (paper or live trading with Alpaca):
```bash
# Edit .env file
ALPACA_API_KEY=your_key_here
ALPACA_SECRET_KEY=your_secret_here
ALPACA_BASE_URL=https://paper-api.alpaca.markets
```

## Step 3: Choose Your Mode

### Option A: Backtest (Recommended First Step)

Test strategies on historical data:

```bash
# Edit config.yaml
trading:
  mode: backtest

# Run
python main.py
```

**What happens:**
- Fetches 2+ years of historical data
- Runs your strategy on past data
- Shows performance metrics
- No real money involved

### Option B: Paper Trading

Trade with live data but simulated money:

```bash
# Edit config.yaml
trading:
  mode: paper
  capital: 100000

# Run
python main.py
```

**What happens:**
- Fetches real-time market data
- Generates live trading signals
- Executes simulated trades
- Tracks performance
- No real money involved

### Option C: Live Trading ⚠️

**WARNING: Only do this after extensive backtesting and paper trading!**

```bash
# Edit config.yaml
trading:
  mode: live
  capital: 1000  # Start SMALL!

# Run
python main.py
```

## Step 4: Customize Your Strategy

Edit `config.yaml` to customize:

```yaml
# Choose trading symbols
trading:
  symbols:
    - AAPL
    - MSFT
    - GOOGL

# Choose strategy type
strategy:
  mode: hybrid  # rule_based, ml, or hybrid
  
  signal_weights:
    rule_based: 0.3
    ml_model: 0.7

# Adjust risk parameters
risk:
  max_position_size_pct: 5.0
  max_daily_loss_pct: 3.0
```

## Step 5: Run Examples

Learn by running example scripts:

### Fetch Data
```bash
python examples/fetch_and_store_data.py
```

### Run Backtest
```bash
python examples/simple_backtest.py
```

### Train ML Model
```bash
python examples/train_ml_model.py
```

## Understanding the Output

When you run the agent, you'll see:

```
╔══════════════════════════════════════════════════════════╗
║  PROTOCOL 343 GUILTY SPARK - AI TRADING AGENT          ║
╚══════════════════════════════════════════════════════════╝

[INFO] Trading Agent initialized successfully
[INFO] Mode: PAPER
[INFO] Symbols: AAPL, MSFT, GOOGL
[INFO] Capital: $100,000.00

============================================================
Iteration 1 - 2024-12-09 10:30:00
============================================================

[INFO] AAPL: Signal=0.750, Price=$175.23
[INFO] MSFT: Signal=0.620, Price=$380.45
[INFO] GOOGL: Signal=-0.340, Price=$140.12

[INFO] ✅ Order executed: BUY 10 AAPL @ $175.23

------------------------------------------------------------
CURRENT STATUS
------------------------------------------------------------
Capital: $100,000.00
Cash: $98,247.70
Open Positions: 1
  AAPL: long 10 @ $175.23
------------------------------------------------------------
```

## Performance Summary

After running, you'll see performance metrics:

```
==================================================
PERFORMANCE SUMMARY
==================================================
Initial Capital:    $  100,000.00
Current Capital:    $  105,250.00
Total Return:             5.25%
Max Drawdown:             2.10%
--------------------------------------------------
Total Trades:                 25
Winning Trades:               16
Losing Trades:                 9
Win Rate:                  64.00%
--------------------------------------------------
Avg Win:            $    523.50
Avg Loss:           $    210.75
Risk/Reward:               2.48
Profit Factor:             2.85
Sharpe Ratio:              1.75
==================================================
```

## Troubleshooting

### "No module named 'src'"

Make sure you're in the project directory:
```bash
cd /Users/prasiddhnaik/Desktop/trade
python main.py
```

### "Failed to connect to broker"

For paper trading, you don't need broker credentials. Check if you're in 'paper' mode in config.yaml.

### "No data available"

The free Yahoo Finance API has rate limits. Wait a few minutes and try again, or fetch data for fewer symbols.

### "Daily loss limit hit"

This is a safety feature! Your strategy hit the 3% daily loss limit. The system automatically halts trading to protect your capital.

## Next Steps

1. **Read the full README.md** for detailed documentation
2. **Run backtests** on different time periods
3. **Adjust parameters** in config.yaml
4. **Monitor performance** in logs/trading_agent.log
5. **Set up alerts** (Telegram/Discord) for notifications
6. **Create custom strategies** by extending the base classes

## Safety Reminders

- ✅ Always backtest first
- ✅ Start with paper trading
- ✅ Use small amounts in live trading
- ✅ Monitor closely
- ✅ Understand the risks

## Need Help?

Check the full README.md for:
- Detailed architecture explanation
- Advanced configuration options
- Custom strategy development
- Risk management guidelines
- API documentation

---

**Remember: This is an educational project. Trade responsibly!**

🚀 **Good luck, and may your Sharpe ratio be high!**

