"""
Database Setup Script

This script sets up the PostgreSQL database for the AI Trading Agent.
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.database import DatabaseManager
from src.utils import logger


def main():
    """Setup database."""
    
    print("="*60)
    print("AI TRADING AGENT - DATABASE SETUP")
    print("="*60)
    
    print("\n[1/3] Initializing database connection...")
    try:
        db = DatabaseManager()
        print("✅ Database connection established")
    except Exception as e:
        print(f"❌ Failed to connect to database: {e}")
        print("\n⚠️  Make sure PostgreSQL is running and credentials are correct in .env")
        print("   Or the system will fall back to SQLite automatically")
        return
    
    print("\n[2/3] Creating database schema...")
    schema_file = Path(__file__).parent / 'src' / 'database' / 'schema.sql'
    
    if not schema_file.exists():
        print(f"❌ Schema file not found: {schema_file}")
        return
    
    try:
        success = db.initialize_schema(str(schema_file))
        if success:
            print("✅ Database schema created successfully")
        else:
            print("❌ Failed to create schema (check logs)")
            return
    except Exception as e:
        print(f"❌ Error creating schema: {e}")
        return
    
    print("\n[3/3] Verifying database setup...")
    try:
        # Test basic operations
        db.set_agent_state('setup_complete', 'true')
        value = db.get_agent_state('setup_complete')
        
        if value == 'true':
            print("✅ Database verification successful")
        else:
            print("⚠️  Database verification partial")
            
    except Exception as e:
        print(f"⚠️  Verification warning: {e}")
    
    print("\n" + "="*60)
    print("DATABASE SETUP COMPLETE")
    print("="*60)
    
    print("\n📊 Database Tables Created:")
    tables = [
        "market_data         - Historical OHLCV data",
        "orders              - Order history",
        "positions           - Current positions",
        "trades              - Completed trades",
        "signals             - Strategy signals",
        "ml_models           - ML model metadata",
        "daily_performance   - Daily snapshots",
        "equity_curve        - Intraday tracking",
        "risk_events         - Risk limit breaches",
        "system_logs         - System events",
        "agent_state         - Agent configuration",
        "alerts              - Alert history"
    ]
    
    for table in tables:
        print(f"  • {table}")
    
    print("\n📈 Views Created:")
    views = [
        "v_open_positions      - Active positions summary",
        "v_recent_trades       - Recent trade history",
        "v_performance_summary - Overall performance metrics"
    ]
    
    for view in views:
        print(f"  • {view}")
    
    print("\n🔧 Next Steps:")
    print("1. Verify with: python -c \"from src.database import DatabaseManager; db = DatabaseManager()\"")
    print("2. Run the trading agent: python main.py")
    print("3. Monitor database: psql -d trading_agent")
    
    print("\n" + "="*60)
    
    db.close()


if __name__ == "__main__":
    main()

