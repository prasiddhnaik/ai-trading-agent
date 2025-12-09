"""
Main Trading Agent - Orchestrates all components.

PROTOCOL 343 GUILTY SPARK OPERATIONAL MODE ACTIVATED.
This AI Trading Agent operates with precision and calculated risk management.
All systems are monitored. All trades are logged. All outcomes are analyzed.
"""

import sys
import time
from datetime import datetime, timedelta
import pandas as pd
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.utils import logger, config
from src.market_data import DataIngestor, DataStore, DataValidator
from src.features import FeaturePipeline
from src.strategy import RuleBasedStrategy, MLStrategy, SignalAggregator
from src.risk import PositionSizer, RiskFilter, PortfolioAllocator
from src.execution import OrderManager, PaperBroker, ExecutionEngine, OrderSide
from src.monitoring import AlertManager, PerformanceTracker
from src.backtest import run_backtest


class TradingAgent:
    """Main trading agent that coordinates all components."""
    
    def __init__(self):
        """Initialize the trading agent."""
        logger.info("="*60)
        logger.info("PROTOCOL 343 GUILTY SPARK - AI TRADING AGENT")
        logger.info("Initializing all subsystems...")
        logger.info("="*60)
        
        # Core configuration
        self.mode = config.trading_mode
        self.symbols = config.symbols
        self.capital = config.capital
        
        # Initialize components
        self._initialize_components()
        
        # State tracking
        self.running = False
        self.iteration = 0
        
        logger.info("Trading Agent initialized successfully")
        logger.info(f"Mode: {self.mode.upper()}")
        logger.info(f"Symbols: {', '.join(self.symbols)}")
        logger.info(f"Capital: ${self.capital:,.2f}")
        logger.info("="*60)
    
    def _initialize_components(self):
        """Initialize all trading subsystems."""
        
        # 1. Market Data Layer
        logger.info("Initializing Market Data Layer...")
        self.data_ingestor = DataIngestor()
        self.data_store = DataStore()
        self.data_validator = DataValidator()
        
        # 2. Feature Engineering
        logger.info("Initializing Feature Pipeline...")
        self.feature_pipeline = FeaturePipeline()
        
        # 3. Strategy Engine
        logger.info("Initializing Strategy Engine...")
        self.rule_strategy = RuleBasedStrategy()
        self.ml_strategy = MLStrategy(feature_pipeline=self.feature_pipeline)
        self.signal_aggregator = SignalAggregator(
            rule_strategy=self.rule_strategy,
            ml_strategy=self.ml_strategy
        )
        
        # 4. Risk Management
        logger.info("Initializing Risk Management...")
        self.position_sizer = PositionSizer(self.capital)
        self.risk_filter = RiskFilter()
        self.portfolio_allocator = PortfolioAllocator(self.capital)
        
        # 5. Execution Engine
        logger.info("Initializing Execution Engine...")
        self.order_manager = OrderManager()
        
        # Initialize broker based on mode
        if self.mode == 'paper':
            self.broker = PaperBroker(self.capital)
        elif self.mode == 'live':
            try:
                from src.execution import AlpacaBroker
                self.broker = AlpacaBroker()
            except Exception as e:
                logger.error(f"Failed to initialize live broker: {e}")
                logger.info("Falling back to paper trading")
                self.broker = PaperBroker(self.capital)
        else:
            self.broker = PaperBroker(self.capital)
        
        self.execution_engine = ExecutionEngine(self.broker)
        
        # 6. Monitoring
        logger.info("Initializing Monitoring System...")
        self.alert_manager = AlertManager()
        self.performance_tracker = PerformanceTracker(self.capital)
        
        # Connect to broker
        if not self.broker.connect():
            logger.error("Failed to connect to broker")
            raise RuntimeError("Broker connection failed")
    
    def train_ml_model(self, days_history: int = 365):
        """Train the ML model on historical data."""
        logger.info(f"Training ML model on {days_history} days of history...")
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_history)
        
        # Fetch and combine data for all symbols
        all_data = []
        for symbol in self.symbols:
            df = self.data_ingestor.fetch_historical(symbol, start_date, end_date)
            if not df.empty:
                all_data.append(df)
        
        if not all_data:
            logger.error("No data available for training")
            return
        
        combined_data = pd.concat(all_data)
        
        # Train model
        self.ml_strategy.train(combined_data)
        
        # Save model
        model_path = self.data_store.models_path / 'ml_strategy.pkl'
        self.ml_strategy.save_model(str(model_path))
        
        logger.info("ML model training complete")
    
    def run_backtest_mode(self):
        """Run in backtest mode."""
        logger.info("Running in BACKTEST mode")
        
        start_date = config.get('backtest.start_date', '2022-01-01')
        end_date = config.get('backtest.end_date', '2024-12-01')
        
        results = run_backtest(
            symbols=self.symbols,
            start_date=start_date,
            end_date=end_date,
            strategy=self.signal_aggregator
        )
        
        logger.info("Backtest complete")
        return results
    
    def run_live_mode(self):
        """Run in live/paper trading mode."""
        logger.info(f"Running in {self.mode.upper()} mode")
        logger.info("Press Ctrl+C to stop")
        
        self.running = True
        update_frequency = config.get('data.update_frequency_seconds', 60)
        
        try:
            while self.running:
                self.iteration += 1
                logger.info(f"\n{'='*60}")
                logger.info(f"Iteration {self.iteration} - {datetime.now()}")
                logger.info(f"{'='*60}")
                
                # Execute trading cycle
                self._trading_cycle()
                
                # Wait for next iteration
                logger.info(f"Waiting {update_frequency}s for next update...")
                time.sleep(update_frequency)
                
        except KeyboardInterrupt:
            logger.info("\nReceived stop signal. Shutting down gracefully...")
            self._shutdown()
        except Exception as e:
            logger.error(f"Critical error: {e}", exc_info=True)
            self.alert_manager.strategy_stopped_alert(str(e))
            self._shutdown()
    
    def _trading_cycle(self):
        """Execute one trading cycle."""
        
        # 1. Fetch latest data
        latest_data = self._fetch_latest_data()
        if not latest_data:
            logger.warning("No data available, skipping iteration")
            return
        
        # 2. Check risk limits
        account = self.broker.get_account_info()
        current_capital = account.get('portfolio_value', self.capital)
        
        allowed, reason = self.risk_filter.check_trade_allowed(current_capital, 0)
        if not allowed:
            logger.warning(f"Trading halted: {reason}")
            self.alert_manager.strategy_stopped_alert(reason)
            return
        
        # 3. Generate signals
        signals = {}
        prices = {}
        volatilities = {}
        
        for symbol, df in latest_data.items():
            if not df.empty:
                signal = df['final_signal'].iloc[-1]
                signals[symbol] = signal
                prices[symbol] = df['close'].iloc[-1]
                volatilities[symbol] = df.get('volatility_20', pd.Series([0.02])).iloc[-1]
                
                logger.info(f"{symbol}: Signal={signal:.3f}, Price=${prices[symbol]:.2f}")
        
        # 4. Allocate capital and size positions
        allocations = self.portfolio_allocator.allocate_capital(
            signals, prices, volatilities
        )
        
        # 5. Execute trades
        for symbol, allocation in allocations.items():
            self._execute_allocation(symbol, allocation, prices[symbol])
        
        # 6. Update performance tracking
        self.performance_tracker.update_equity(current_capital)
        
        # 7. Log current status
        self._log_status()
    
    def _fetch_latest_data(self) -> dict:
        """Fetch and process latest data for all symbols."""
        data = {}
        
        for symbol in self.symbols:
            try:
                # Fetch recent history (need enough for indicators)
                end_date = datetime.now()
                start_date = end_date - timedelta(days=30)
                
                df = self.data_ingestor.fetch_historical(symbol, start_date, end_date)
                
                if df.empty:
                    continue
                
                # Validate data
                df, report = self.data_validator.validate_ohlcv(df)
                
                if not report['valid']:
                    logger.warning(f"Data validation failed for {symbol}")
                    continue
                
                # Create features
                df = self.feature_pipeline.create_features(df)
                
                # Generate signals
                df = self.signal_aggregator.generate_signals(df)
                
                data[symbol] = df
                
            except Exception as e:
                logger.error(f"Error processing {symbol}: {e}")
        
        return data
    
    def _execute_allocation(self, symbol: str, allocation: dict, current_price: float):
        """Execute an allocation (buy/sell)."""
        
        # Get current position
        current_position = self.order_manager.get_position(symbol)
        current_qty = current_position.quantity if current_position else 0
        
        # Determine target quantity
        target_qty = allocation['quantity']
        if allocation['signal'] < 0:
            target_qty = -target_qty  # Short position
        
        # Calculate needed change
        qty_change = target_qty - current_qty
        
        if abs(qty_change) < 1:
            return  # No significant change needed
        
        # Create and execute order
        side = 'buy' if qty_change > 0 else 'sell'
        quantity = abs(qty_change)
        
        order = self.order_manager.create_order(
            symbol=symbol,
            side=side,
            quantity=quantity,
            order_type='market'
        )
        
        # Execute through broker
        success = self.execution_engine.execute_order(order, current_price)
        
        if success:
            logger.info(f"✅ Order executed: {side.upper()} {quantity} {symbol} @ ${current_price:.2f}")
            self.alert_manager.trade_executed_alert(symbol, side, quantity, current_price)
            
            # Update order manager
            from src.execution import OrderStatus
            self.order_manager.update_order_status(
                order.order_id,
                OrderStatus.FILLED,
                filled_quantity=quantity,
                filled_price=order.filled_price or current_price
            )
        else:
            logger.error(f"❌ Order failed: {side.upper()} {quantity} {symbol}")
    
    def _log_status(self):
        """Log current agent status."""
        account = self.broker.get_account_info()
        positions = self.order_manager.get_all_positions()
        
        logger.info("\n" + "-"*60)
        logger.info("CURRENT STATUS")
        logger.info("-"*60)
        logger.info(f"Capital: ${account.get('portfolio_value', 0):,.2f}")
        logger.info(f"Cash: ${account.get('cash', 0):,.2f}")
        logger.info(f"Open Positions: {len(positions)}")
        
        for symbol, position in positions.items():
            logger.info(f"  {symbol}: {position.side} {abs(position.quantity)} @ ${position.avg_price:.2f}")
        
        logger.info("-"*60)
    
    def _shutdown(self):
        """Gracefully shutdown the agent."""
        logger.info("Shutting down trading agent...")
        
        self.running = False
        
        # Print final performance
        self.performance_tracker.print_summary()
        
        # Send final alert
        metrics = self.performance_tracker.get_metrics()
        self.alert_manager.daily_summary_alert({
            'capital': metrics['current_capital'],
            'daily_pnl': metrics['current_capital'] - metrics['initial_capital'],
            'daily_pnl_pct': metrics['total_return'],
            'num_trades': metrics['num_trades'],
            'win_rate': metrics['win_rate'],
            'open_positions': len(self.order_manager.get_all_positions())
        })
        
        logger.info("Shutdown complete")


def main():
    """Main entry point."""
    
    # ASCII art for the Halo reference
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║  PROTOCOL 343 GUILTY SPARK - AI TRADING AGENT          ║
    ║  "Greetings! I am the Monitor of Installation 04."     ║
    ║  "I will ensure optimal trading performance."           ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    # Initialize agent
    agent = TradingAgent()
    
    # Run based on mode
    mode = config.trading_mode
    
    if mode == 'backtest':
        agent.run_backtest_mode()
    else:
        # Optionally train ML model first
        if config.get('strategy.ml.model_type') and config.get('strategy.mode') in ['ml', 'hybrid']:
            logger.info("Training ML model before live trading...")
            agent.train_ml_model(days_history=180)
        
        agent.run_live_mode()


if __name__ == "__main__":
    main()

