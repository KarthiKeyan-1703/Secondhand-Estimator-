import os
import logging
import pandas as pd
import joblib

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_FILE = os.path.join(BASE_DIR, 'ml', 'model', 'estimator_rf_model.joblib')

class MLPredictor:
    """Loads the trained Random Forest model and returns resale price predictions."""

    def __init__(self):
        self.model = None
        self._load_model()

    def _load_model(self):
        if os.path.exists(MODEL_FILE):
            try:
                self.model = joblib.load(MODEL_FILE)
                logger.info("Loaded Random Forest model.")
            except Exception as e:
                logger.warning(f"Failed to load ML model: {e}")
                self.model = None
        else:
            logger.info("No trained ML model found at ml/model/estimator_rf_model.joblib")
            self.model = None

    def predict_price(self, feature_dict):
        """
        Predict resale price using trained Random Forest Regressor.
        Returns float prediction or None if model unavailable.
        """
        if self.model is None:
            # Re-attempt load in case model was recently trained
            self._load_model()
            if self.model is None:
                return None

        try:
            category = str(feature_dict.get('category', 'mobile')).lower()
            warranty = 'yes' if 'yes' in str(feature_dict.get('warranty', '')).lower() else 'no'
            usage = str(feature_dict.get('usage', 'Normal')).title()
            age = float(feature_dict.get('age', 1.5))
            original_price = float(feature_dict.get('original_price', 30000))
            condition_score = float(feature_dict.get('condition_score', 75))
            market_median = float(feature_dict.get('market_median', 20000))

            input_df = pd.DataFrame([{
                'category': category,
                'warranty': warranty,
                'usage': usage,
                'age': age,
                'original_price': original_price,
                'condition_score': condition_score,
                'market_median': market_median
            }])

            prediction = self.model.predict(input_df)[0]
            return float(round(prediction, 2))

        except Exception as e:
            logger.error(f"ML prediction error: {e}")
            return None


ml_predictor = MLPredictor()
