"""
Database Manager - Handles all database operations for the trading agent.
"""

import os
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
import pandas as pd
from sqlalchemy import create_engine, text, MetaData, Table
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from contextlib import contextmanager

from ..utils import logger, config


class DatabaseManager:
    """Manages database connections and operations."""
    
    def __init__(self):
        """Initialize database manager."""
        self.db_config = config.db_config
        self.engine = None
        self.session_maker = None
        self._initialize_connection()
        
        logger.info("DatabaseManager initialized")
    
    def _initialize_connection(self):
        """Initialize database connection."""
        try:
            # Build connection string
            conn_string = (
                f"postgresql://{self.db_config['user']}:{self.db_config['password']}"
                f"@{self.db_config['host']}:{self.db_config['port']}"
                f"/{self.db_config['database']}"
            )
            
            # Create engine with connection pooling
            self.engine = create_engine(
                conn_string,
                poolclass=QueuePool,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True,  # Verify connections before using
                echo=False  # Set to True for SQL debugging
            )
            
            # Create session maker
            self.session_maker = sessionmaker(bind=self.engine)
            
            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            
            logger.info("Database connection established")
            
        except Exception as e:
            logger.error(f"Failed to initialize database connection: {e}")
            logger.warning("Falling back to SQLite for local storage")
            
            # Fallback to SQLite
            sqlite_path = os.path.join(os.path.dirname(__file__), '../../data/trading_agent.db')
            os.makedirs(os.path.dirname(sqlite_path), exist_ok=True)
            
            self.engine = create_engine(f'sqlite:///{sqlite_path}')
            self.session_maker = sessionmaker(bind=self.engine)
    
    @contextmanager
    def get_session(self) -> Session:
        """Get a database session with automatic commit/rollback."""
        session = self.session_maker()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def execute_query(self, query: str, params: Dict = None) -> pd.DataFrame:
        """
        Execute a SQL query and return results as DataFrame.
        
        Args:
            query: SQL query string
            params: Query parameters
            
        Returns:
            DataFrame with results
        """
        try:
            with self.engine.connect() as conn:
                df = pd.read_sql(text(query), conn, params=params or {})
            return df
        except Exception as e:
            logger.error(f"Error executing query: {e}")
            return pd.DataFrame()
    
    def execute_statement(self, statement: str, params: Dict = None) -> bool:
        """
        Execute a SQL statement (INSERT, UPDATE, DELETE).
        
        Args:
            statement: SQL statement
            params: Statement parameters
            
        Returns:
            True if successful
        """
        try:
            with self.engine.connect() as conn:
                conn.execute(text(statement), params or {})
                conn.commit()
            return True
        except Exception as e:
            logger.error(f"Error executing statement: {e}")
            return False
    
    # ============================================================
    # MARKET DATA OPERATIONS
    # ============================================================
    
    def save_market_data(self, df: pd.DataFrame, symbol: str, timeframe: str):
        """Save market data to database."""
        try:
            df_copy = df.copy()
            df_copy['symbol'] = symbol
            df_copy['timeframe'] = timeframe
            df_copy.reset_index(inplace=True)
            df_copy.rename(columns={'index': 'timestamp'}, inplace=True)
            
            # Use to_sql with if_exists='append' to avoid duplicates
            df_copy.to_sql(
                'market_data',
                self.engine,
                if_exists='append',
                index=False,
                method='multi',
                chunksize=1000
            )
            
            logger.info(f"Saved {len(df_copy)} rows of market data for {symbol}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving market data: {e}")
            return False
    
    def load_market_data(self, symbol: str, timeframe: str, 
                        start_date: Optional[datetime] = None,
                        end_date: Optional[datetime] = None) -> pd.DataFrame:
        """Load market data from database."""
        query = """
            SELECT timestamp, open, high, low, close, volume
            FROM market_data
            WHERE symbol = :symbol AND timeframe = :timeframe
        """
        
        params = {'symbol': symbol, 'timeframe': timeframe}
        
        if start_date:
            query += " AND timestamp >= :start_date"
            params['start_date'] = start_date
        
        if end_date:
            query += " AND timestamp <= :end_date"
            params['end_date'] = end_date
        
        query += " ORDER BY timestamp"
        
        df = self.execute_query(query, params)
        
        if not df.empty:
            df.set_index('timestamp', inplace=True)
        
        return df
    
    # ============================================================
    # ORDER OPERATIONS
    # ============================================================
    
    def save_order(self, order: Dict):
        """Save an order to database."""
        query = """
            INSERT INTO orders (
                order_id, broker_order_id, symbol, side, quantity, 
                filled_quantity, order_type, limit_price, stop_price, 
                filled_price, commission, status, created_at, 
                submitted_at, filled_at
            ) VALUES (
                :order_id, :broker_order_id, :symbol, :side, :quantity,
                :filled_quantity, :order_type, :limit_price, :stop_price,
                :filled_price, :commission, :status, :created_at,
                :submitted_at, :filled_at
            )
            ON CONFLICT (order_id) DO UPDATE SET
                filled_quantity = :filled_quantity,
                filled_price = :filled_price,
                status = :status,
                filled_at = :filled_at,
                updated_at = CURRENT_TIMESTAMP
        """
        
        return self.execute_statement(query, order)
    
    def get_orders(self, symbol: Optional[str] = None, 
                   status: Optional[str] = None,
                   limit: int = 100) -> pd.DataFrame:
        """Get orders from database."""
        query = "SELECT * FROM orders WHERE 1=1"
        params = {}
        
        if symbol:
            query += " AND symbol = :symbol"
            params['symbol'] = symbol
        
        if status:
            query += " AND status = :status"
            params['status'] = status
        
        query += " ORDER BY created_at DESC LIMIT :limit"
        params['limit'] = limit
        
        return self.execute_query(query, params)
    
    # ============================================================
    # POSITION OPERATIONS
    # ============================================================
    
    def save_position(self, position: Dict):
        """Save or update a position."""
        query = """
            INSERT INTO positions (
                symbol, quantity, avg_price, current_price,
                unrealized_pnl, realized_pnl, opened_at, status
            ) VALUES (
                :symbol, :quantity, :avg_price, :current_price,
                :unrealized_pnl, :realized_pnl, :opened_at, :status
            )
            ON CONFLICT (symbol) DO UPDATE SET
                quantity = :quantity,
                avg_price = :avg_price,
                current_price = :current_price,
                unrealized_pnl = :unrealized_pnl,
                realized_pnl = :realized_pnl,
                status = :status,
                last_updated = CURRENT_TIMESTAMP
        """
        
        return self.execute_statement(query, position)
    
    def get_open_positions(self) -> pd.DataFrame:
        """Get all open positions."""
        query = "SELECT * FROM v_open_positions"
        return self.execute_query(query)
    
    def close_position(self, symbol: str):
        """Mark a position as closed."""
        query = """
            UPDATE positions 
            SET status = 'closed', last_updated = CURRENT_TIMESTAMP
            WHERE symbol = :symbol
        """
        return self.execute_statement(query, {'symbol': symbol})
    
    # ============================================================
    # TRADE OPERATIONS
    # ============================================================
    
    def save_trade(self, trade: Dict):
        """Save a completed trade."""
        query = """
            INSERT INTO trades (
                symbol, side, quantity, entry_price, exit_price,
                pnl, pnl_pct, commission, entry_time, exit_time,
                duration_seconds, strategy, signal_strength
            ) VALUES (
                :symbol, :side, :quantity, :entry_price, :exit_price,
                :pnl, :pnl_pct, :commission, :entry_time, :exit_time,
                :duration_seconds, :strategy, :signal_strength
            )
        """
        
        return self.execute_statement(query, trade)
    
    def get_trades(self, symbol: Optional[str] = None,
                   start_date: Optional[datetime] = None,
                   end_date: Optional[datetime] = None,
                   limit: int = 100) -> pd.DataFrame:
        """Get trades from database."""
        query = "SELECT * FROM trades WHERE 1=1"
        params = {}
        
        if symbol:
            query += " AND symbol = :symbol"
            params['symbol'] = symbol
        
        if start_date:
            query += " AND exit_time >= :start_date"
            params['start_date'] = start_date
        
        if end_date:
            query += " AND exit_time <= :end_date"
            params['end_date'] = end_date
        
        query += " ORDER BY exit_time DESC LIMIT :limit"
        params['limit'] = limit
        
        return self.execute_query(query, params)
    
    def get_performance_summary(self) -> Dict:
        """Get overall performance summary."""
        query = "SELECT * FROM v_performance_summary"
        df = self.execute_query(query)
        
        if not df.empty:
            return df.iloc[0].to_dict()
        return {}
    
    # ============================================================
    # SIGNAL OPERATIONS
    # ============================================================
    
    def save_signal(self, signal: Dict):
        """Save a trading signal."""
        query = """
            INSERT INTO signals (
                symbol, timestamp, strategy, signal, 
                confidence, features
            ) VALUES (
                :symbol, :timestamp, :strategy, :signal,
                :confidence, :features::jsonb
            )
        """
        
        return self.execute_statement(query, signal)
    
    def get_recent_signals(self, symbol: str, limit: int = 50) -> pd.DataFrame:
        """Get recent signals for a symbol."""
        query = """
            SELECT * FROM signals
            WHERE symbol = :symbol
            ORDER BY timestamp DESC
            LIMIT :limit
        """
        
        return self.execute_query(query, {'symbol': symbol, 'limit': limit})
    
    # ============================================================
    # PERFORMANCE TRACKING
    # ============================================================
    
    def save_daily_performance(self, performance: Dict):
        """Save daily performance snapshot."""
        query = """
            INSERT INTO daily_performance (
                date, starting_capital, ending_capital, daily_return,
                daily_pnl, num_trades, num_winners, num_losers,
                gross_profit, gross_loss, max_drawdown, sharpe_ratio
            ) VALUES (
                :date, :starting_capital, :ending_capital, :daily_return,
                :daily_pnl, :num_trades, :num_winners, :num_losers,
                :gross_profit, :gross_loss, :max_drawdown, :sharpe_ratio
            )
            ON CONFLICT (date) DO UPDATE SET
                ending_capital = :ending_capital,
                daily_return = :daily_return,
                daily_pnl = :daily_pnl,
                num_trades = :num_trades,
                num_winners = :num_winners,
                num_losers = :num_losers,
                gross_profit = :gross_profit,
                gross_loss = :gross_loss,
                max_drawdown = :max_drawdown,
                sharpe_ratio = :sharpe_ratio
        """
        
        return self.execute_statement(query, performance)
    
    def save_equity_point(self, capital: float, cash: float, position_value: float, num_positions: int):
        """Save an equity curve data point."""
        query = """
            INSERT INTO equity_curve (
                timestamp, capital, cash, position_value, num_positions
            ) VALUES (
                CURRENT_TIMESTAMP, :capital, :cash, :position_value, :num_positions
            )
        """
        
        params = {
            'capital': capital,
            'cash': cash,
            'position_value': position_value,
            'num_positions': num_positions
        }
        
        return self.execute_statement(query, params)
    
    def get_equity_curve(self, days: int = 30) -> pd.DataFrame:
        """Get equity curve data."""
        query = """
            SELECT timestamp, capital, cash, position_value, num_positions
            FROM equity_curve
            WHERE timestamp >= CURRENT_TIMESTAMP - INTERVAL ':days days'
            ORDER BY timestamp
        """
        
        return self.execute_query(query, {'days': days})
    
    # ============================================================
    # RISK & MONITORING
    # ============================================================
    
    def log_risk_event(self, event: Dict):
        """Log a risk event."""
        query = """
            INSERT INTO risk_events (
                event_type, severity, message, capital,
                threshold_value, actual_value, action_taken
            ) VALUES (
                :event_type, :severity, :message, :capital,
                :threshold_value, :actual_value, :action_taken
            )
        """
        
        return self.execute_statement(query, event)
    
    def log_alert(self, alert: Dict):
        """Log an alert that was sent."""
        query = """
            INSERT INTO alerts (
                alert_type, channel, message, level,
                sent_successfully, error_message
            ) VALUES (
                :alert_type, :channel, :message, :level,
                :sent_successfully, :error_message
            )
        """
        
        return self.execute_statement(query, alert)
    
    def log_system_event(self, level: str, component: str, 
                        message: str, details: Dict = None):
        """Log a system event."""
        query = """
            INSERT INTO system_logs (level, component, message, details)
            VALUES (:level, :component, :message, :details::jsonb)
        """
        
        import json
        params = {
            'level': level,
            'component': component,
            'message': message,
            'details': json.dumps(details) if details else None
        }
        
        return self.execute_statement(query, params)
    
    # ============================================================
    # UTILITY METHODS
    # ============================================================
    
    def initialize_schema(self, schema_file: str = None):
        """Initialize database schema from SQL file."""
        if schema_file is None:
            schema_file = os.path.join(os.path.dirname(__file__), 'schema.sql')
        
        try:
            with open(schema_file, 'r') as f:
                schema_sql = f.read()
            
            with self.engine.connect() as conn:
                # Execute each statement separately
                for statement in schema_sql.split(';'):
                    if statement.strip():
                        conn.execute(text(statement))
                conn.commit()
            
            logger.info("Database schema initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing schema: {e}")
            return False
    
    def cleanup_old_data(self):
        """Clean up old data from database."""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT cleanup_old_logs()"))
                conn.commit()
            
            logger.info("Database cleanup completed")
            return True
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
            return False
    
    def get_agent_state(self, key: str) -> Optional[str]:
        """Get agent state value."""
        query = "SELECT state_value FROM agent_state WHERE state_key = :key"
        df = self.execute_query(query, {'key': key})
        
        if not df.empty:
            return df.iloc[0]['state_value']
        return None
    
    def set_agent_state(self, key: str, value: str):
        """Set agent state value."""
        query = """
            INSERT INTO agent_state (state_key, state_value)
            VALUES (:key, :value)
            ON CONFLICT (state_key) DO UPDATE SET
                state_value = :value,
                updated_at = CURRENT_TIMESTAMP
        """
        
        return self.execute_statement(query, {'key': key, 'value': value})
    
    def close(self):
        """Close database connections."""
        if self.engine:
            self.engine.dispose()
            logger.info("Database connections closed")

