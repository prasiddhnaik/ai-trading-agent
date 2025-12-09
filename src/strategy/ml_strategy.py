"""
Machine Learning Strategy - Uses trained models for predictions.
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any
import pickle
from pathlib import Path

from ..utils import logger, config
from ..features import FeaturePipeline, LabelGenerator


class MLStrategy:
    """Machine learning based trading strategy."""
    
    def __init__(self, model=None, feature_pipeline: Optional[FeaturePipeline] = None):
        """
        Initialize ML strategy.
        
        Args:
            model: Trained model (optional, can be loaded later)
            feature_pipeline: Feature pipeline instance
        """
        self.model = model
        self.feature_pipeline = feature_pipeline or FeaturePipeline()
        self.feature_names = config.get('strategy.ml.features', [])
        self.prediction_threshold = config.get('strategy.ml.prediction_threshold', 0.6)
        self.model_type = config.get('strategy.ml.model_type', 'xgboost')
        
        logger.info(f"MLStrategy initialized with model_type={self.model_type}")
    
    def train(self, df: pd.DataFrame, horizon: int = 5):
        """
        Train the ML model.
        
        Args:
            df: DataFrame with OHLCV data
            horizon: Prediction horizon (bars ahead)
        """
        logger.info("Training ML model...")
        
        # Create features
        df_features = self.feature_pipeline.create_features(df, fit_scaler=True)
        
        # Create labels
        df_labeled = LabelGenerator.create_classification_labels(
            df_features, 
            horizon=horizon,
            threshold=0.005  # 0.5% threshold
        )
        
        if len(df_labeled) < 100:
            logger.error("Not enough data for training")
            return
        
        # Select features
        X = self.feature_pipeline.select_features(df_labeled, self.feature_names)
        y = df_labeled['label']
        
        # Train model
        if self.model_type == 'xgboost':
            self.model = self._train_xgboost(X, y)
        elif self.model_type == 'lightgbm':
            self.model = self._train_lightgbm(X, y)
        elif self.model_type == 'neural_net':
            self.model = self._train_neural_net(X, y)
        else:
            logger.error(f"Unknown model type: {self.model_type}")
            return
        
        logger.info(f"Model training complete. Features: {list(X.columns)}")
    
    def _train_xgboost(self, X: pd.DataFrame, y: pd.Series):
        """Train XGBoost model."""
        try:
            import xgboost as xgb
        except ImportError:
            logger.error("xgboost not installed")
            return None
        
        # Convert labels to 0, 1, 2 (xgboost requirement)
        y_encoded = y + 1  # -1 -> 0, 0 -> 1, 1 -> 2
        
        model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            objective='multi:softprob',
            eval_metric='mlogloss',
            random_state=42
        )
        
        model.fit(X, y_encoded)
        logger.info(f"XGBoost model trained on {len(X)} samples")
        
        return model
    
    def _train_lightgbm(self, X: pd.DataFrame, y: pd.Series):
        """Train LightGBM model."""
        try:
            import lightgbm as lgb
        except ImportError:
            logger.error("lightgbm not installed")
            return None
        
        # Convert labels
        y_encoded = y + 1
        
        model = lgb.LGBMClassifier(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            random_state=42
        )
        
        model.fit(X, y_encoded)
        logger.info(f"LightGBM model trained on {len(X)} samples")
        
        return model
    
    def _train_neural_net(self, X: pd.DataFrame, y: pd.Series):
        """Train simple neural network."""
        try:
            from sklearn.neural_network import MLPClassifier
        except ImportError:
            logger.error("scikit-learn not installed")
            return None
        
        y_encoded = y + 1
        
        model = MLPClassifier(
            hidden_layer_sizes=(100, 50),
            activation='relu',
            max_iter=200,
            random_state=42
        )
        
        model.fit(X, y_encoded)
        logger.info(f"Neural network trained on {len(X)} samples")
        
        return model
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate trading signals using the trained model.
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with 'signal' column
        """
        if self.model is None:
            logger.warning("No trained model available")
            df['signal'] = 0.0
            return df
        
        # Create features
        df_features = self.feature_pipeline.create_features(df, fit_scaler=False)
        
        # Select features
        X = self.feature_pipeline.select_features(df_features, self.feature_names)
        
        if X.empty:
            logger.warning("No features available for prediction")
            df['signal'] = 0.0
            return df
        
        # Predict probabilities
        try:
            proba = self.model.predict_proba(X)
            
            # proba shape: (n_samples, n_classes) where classes are [0, 1, 2]
            # 0 = down, 1 = neutral, 2 = up
            
            # Convert to signal: -1 to 1
            # Signal = prob(up) - prob(down)
            signal = proba[:, 2] - proba[:, 0]
            
            # Apply confidence threshold
            confidence = np.max(proba, axis=1)
            low_confidence = confidence < self.prediction_threshold
            signal[low_confidence] *= 0.3  # Reduce signal strength for low confidence
            
            df_features['signal'] = signal
            
            # Merge back to original df
            df = df.join(df_features[['signal']], how='left')
            df['signal'] = df['signal'].fillna(0)
            
            logger.debug(f"Generated ML signals: mean={df['signal'].mean():.3f}")
            
        except Exception as e:
            logger.error(f"Error generating ML signals: {e}")
            df['signal'] = 0.0
        
        return df
    
    def save_model(self, filepath: str):
        """Save trained model."""
        if self.model is None:
            logger.warning("No model to save")
            return
        
        try:
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            with open(filepath, 'wb') as f:
                pickle.dump({
                    'model': self.model,
                    'scaler': self.feature_pipeline.scaler,
                    'feature_names': self.feature_names
                }, f)
            logger.info(f"Model saved to {filepath}")
        except Exception as e:
            logger.error(f"Error saving model: {e}")
    
    def load_model(self, filepath: str):
        """Load trained model."""
        try:
            with open(filepath, 'rb') as f:
                data = pickle.load(f)
            
            self.model = data['model']
            self.feature_pipeline.scaler = data['scaler']
            self.feature_names = data['feature_names']
            
            logger.info(f"Model loaded from {filepath}")
        except Exception as e:
            logger.error(f"Error loading model: {e}")


class EnsembleStrategy:
    """Ensemble of multiple ML models."""
    
    def __init__(self, models: list):
        """
        Initialize ensemble strategy.
        
        Args:
            models: List of trained MLStrategy instances
        """
        self.models = models
        logger.info(f"EnsembleStrategy initialized with {len(models)} models")
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate signals by averaging predictions from all models."""
        signals = []
        
        for model in self.models:
            df_pred = model.generate_signals(df.copy())
            signals.append(df_pred['signal'])
        
        # Average signals
        df['signal'] = np.mean(signals, axis=0)
        
        logger.debug(f"Generated ensemble signals: mean={df['signal'].mean():.3f}")
        return df

