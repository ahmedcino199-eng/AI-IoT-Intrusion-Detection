import joblib
import pandas as pd
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Directory containing the trained model
MODEL_DIR = PROJECT_ROOT / "models"

def load_model(model_filename):
    """
    Load the trained machine learning model.
    """
    model_path = MODEL_DIR / model_filename

    if not model_path.exists():
        raise FileNotFoundError(
            f"Model file not found: {model_path}"
        )

    model = joblib.load(model_path)

    return model

def predict(model, data):
    """
    Predict the class of network traffic.
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("Input data must be a pandas DataFrame.")

    predictions = model.predict(data)
    if len(predictions) != len(data):
        raise ValueError(
            "The number of predictions does not match the input rows."
    )

    return predictions