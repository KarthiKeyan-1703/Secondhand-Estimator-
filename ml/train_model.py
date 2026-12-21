import os
import sys
import logging
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder, MinMaxScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, 'data', 'training_data.csv')
MODEL_DIR = os.path.join(BASE_DIR, 'ml', 'model')
MODEL_FILE = os.path.join(MODEL_DIR, 'estimator_rf_model.joblib')

def train():
    logger.info("Starting model training...")
    if not os.path.exists(CSV_PATH):
        logger.error(f"Training data not found at {CSV_PATH}")
        sys.exit(1)

    df = pd.read_csv(CSV_PATH)
    logger.info(f"Loaded {df.shape[0]} rows ({df.shape[1]} columns)")

    categorical_features = ['category', 'warranty', 'usage']
    numeric_features = ['age', 'original_price', 'condition_score', 'market_median']
    target = 'sold_price'

    X = df[categorical_features + numeric_features]
    y = df[target]

    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore'), categorical_features),
            ('num', MinMaxScaler(), numeric_features)
        ]
    )

    pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('regressor', RandomForestRegressor(n_estimators=100, random_state=42, max_depth=10))
    ])

    if len(df) >= 10:
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        pipeline.fit(X_train, y_train)

        y_pred = pipeline.predict(X_test)
        r2 = r2_score(y_test, y_pred)
        mae = mean_absolute_error(y_test, y_pred)

        logger.info(f"Eval -> R2: {r2:.4f}, MAE: ₹{mae:,.2f}")
    else:
        pipeline.fit(X, y)
        logger.info("Dataset too small for split; trained on all rows.")

    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(pipeline, MODEL_FILE)
    logger.info(f"Saved model to {MODEL_FILE}")

if __name__ == '__main__':
    train()
