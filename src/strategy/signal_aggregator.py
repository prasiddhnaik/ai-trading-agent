"""
Signal Aggregator - Combines signals from multiple sources.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional

from ..utils import logger, config
from .rule_based import RuleBasedStrategy
from .ml_strategy import MLStrategy


class SignalAggregator:
    """Aggregates signals from rule-based and ML strategies."""
    
    def __init__(self, 
                 rule_strategy: Optional[RuleBasedStrategy] = None,
                 ml_strategy: Optional[MLStrategy] = None):
        """
        Initialize signal aggregator.
        
        Args:
            rule_strategy: Rule-based strategy instance
            ml_strategy: ML strategy instance
        """
        self.rule_strategy = rule_strategy
        self.ml_strategy = ml_strategy
        
        # Get weights from config
        weights = config.get('strategy.signal_weights', {})
        self.rule_weight = weights.get('rule_based', 0.3)
        self.ml_weight = weights.get('ml_model', 0.7)
        
        # Normalize weights
        total_weight = self.rule_weight + self.ml_weight
        if total_weight > 0:
            self.rule_weight /= total_weight
            self.ml_weight /= total_weight
        
        self.strategy_mode = config.get('strategy.mode', 'hybrid')
        
        logger.info(f"SignalAggregator initialized in {self.strategy_mode} mode")
        logger.info(f"Weights - Rule: {self.rule_weight:.2f}, ML: {self.ml_weight:.2f}")
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate aggregated signals.
        
        Args:
            df: DataFrame with features
            
        Returns:
            DataFrame with 'final_signal' column
        """
        df = df.copy()
        
        signals = {}
        
        # Rule-based signal
        if self.strategy_mode in ['rule_based', 'hybrid'] and self.rule_strategy:
            df_rule = self.rule_strategy.generate_signals(df.copy())
            signals['rule'] = df_rule['signal']
            logger.debug(f"Rule signal: mean={signals['rule'].mean():.3f}")
        
        # ML signal
        if self.strategy_mode in ['ml', 'hybrid'] and self.ml_strategy:
            df_ml = self.ml_strategy.generate_signals(df.copy())
            signals['ml'] = df_ml['signal']
            logger.debug(f"ML signal: mean={signals['ml'].mean():.3f}")
        
        # Aggregate signals
        if self.strategy_mode == 'rule_based':
            df['final_signal'] = signals.get('rule', 0)
        elif self.strategy_mode == 'ml':
            df['final_signal'] = signals.get('ml', 0)
        else:  # hybrid
            rule_signal = signals.get('rule', 0)
            ml_signal = signals.get('ml', 0)
            df['final_signal'] = (
                self.rule_weight * rule_signal + 
                self.ml_weight * ml_signal
            )
        
        # Apply regime filters
        df = self._apply_regime_filters(df)
        
        # Smooth signals to reduce noise
        df['final_signal'] = self._smooth_signal(df['final_signal'])
        
        # Clip to [-1, 1]
        df['final_signal'] = df['final_signal'].clip(-1, 1)
        
        logger.debug(f"Final signal: mean={df['final_signal'].mean():.3f}, "
                    f"std={df['final_signal'].std():.3f}")
        
        return df
    
    def _apply_regime_filters(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply regime-based filters to signals."""
        
        # Reduce signal strength in high volatility
        if 'regime_high_volatility' in df.columns:
            high_vol = df['regime_high_volatility'] == 1
            df.loc[high_vol, 'final_signal'] *= 0.7
        
        # Boost signal in high volume (more reliable)
        if 'regime_high_volume' in df.columns:
            high_vol = df['regime_high_volume'] == 1
            df.loc[high_vol, 'final_signal'] *= 1.2
        
        return df
    
    def _smooth_signal(self, signal: pd.Series, window: int = 3) -> pd.Series:
        """Smooth signals using rolling average."""
        return signal.rolling(window=window, center=True).mean().fillna(signal)
    
    def get_trade_recommendation(self, signal: float, current_position: str = 'flat') -> Dict:
        """
        Convert signal to trade recommendation.
        
        Args:
            signal: Signal value (-1 to 1)
            current_position: Current position ('long', 'short', 'flat')
            
        Returns:
            Dict with trade recommendation
        """
        recommendation = {
            'action': 'hold',
            'signal': signal,
            'confidence': abs(signal),
            'target_position': 'flat'
        }
        
        # Define thresholds
        strong_buy_threshold = 0.5
        weak_buy_threshold = 0.2
        strong_sell_threshold = -0.5
        weak_sell_threshold = -0.2
        
        # Determine target position
        if signal > strong_buy_threshold:
            recommendation['target_position'] = 'long'
            recommendation['confidence'] = 'high'
        elif signal > weak_buy_threshold:
            recommendation['target_position'] = 'long'
            recommendation['confidence'] = 'medium'
        elif signal < strong_sell_threshold:
            recommendation['target_position'] = 'short'
            recommendation['confidence'] = 'high'
        elif signal < weak_sell_threshold:
            recommendation['target_position'] = 'short'
            recommendation['confidence'] = 'medium'
        else:
            recommendation['target_position'] = 'flat'
            recommendation['confidence'] = 'low'
        
        # Determine action based on current position
        if recommendation['target_position'] != current_position:
            if current_position == 'flat':
                if recommendation['target_position'] == 'long':
                    recommendation['action'] = 'buy'
                elif recommendation['target_position'] == 'short':
                    recommendation['action'] = 'sell'
            elif current_position == 'long':
                if recommendation['target_position'] == 'short':
                    recommendation['action'] = 'reverse_to_short'
                elif recommendation['target_position'] == 'flat':
                    recommendation['action'] = 'close_long'
            elif current_position == 'short':
                if recommendation['target_position'] == 'long':
                    recommendation['action'] = 'reverse_to_long'
                elif recommendation['target_position'] == 'flat':
                    recommendation['action'] = 'close_short'
        
        return recommendation

