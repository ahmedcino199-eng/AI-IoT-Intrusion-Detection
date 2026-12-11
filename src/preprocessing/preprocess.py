import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.model_selection import train_test_split

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Merged01.csv"
PROCESSED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "Merged01_clean.csv"

def load_data():
    """Load the raw CICIoT2023 dataset."""
    print("Loading dataset...")

    df = pd.read_csv(RAW_DATA_PATH)

    print(f"Dataset loaded successfully: {df.shape[0]} rows, {df.shape[1]} columns")

    return df

def handle_infinite_values(df):
    """Replace infinite values with NaN."""
    print("\nChecking infinite values...")

    df.replace([np.inf, -np.inf], np.nan, inplace=True)

    print("Infinite values replaced with NaN.")
    remaining = np.isinf(df.select_dtypes(include="number")).sum().sum()
    print(f"Remaining infinite values: {remaining}")

    return df

def remove_redundant_features(df):
    """Remove duplicate feature columns."""
    print("\nRemoving redundant features...")

    df.drop(columns=["AVG", "LLC"], inplace=True)

    print("Removed: AVG, LLC")
    print(f"Remaining columns: {df.shape[1]}")

    return df

def check_missing_values(df):
    """Display missing values in each column."""
    print("\nChecking missing values...")

    missing = df.isnull().sum()
    missing = missing[missing > 0]

    if missing.empty:
        print("No missing values found.")
    else:
        print(missing)

    return df

def separate_features_target(df):
    """Separate input features from target labels."""
    X = df.drop(columns=["Label"])
    y = df["Label"]

    print("\nFeatures and target separated.")
    print(f"Features: {X.shape[1]}")
    print(f"Target: {y.name}")

    return X, y

def split_data(X, y):
    """Split data into training and testing sets."""
    print("\nSplitting dataset...")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    print(f"Training samples: {len(X_train)}")
    print(f"Testing samples: {len(X_test)}")

    return X_train, X_test, y_train, y_test

def handle_missing_values(X_train, X_test):
    """Fill missing values using training-set medians."""
    print("\nHandling missing values...")

    medians = X_train.median()

    X_train = X_train.fillna(medians)
    X_test = X_test.fillna(medians)

    print("Missing values filled using training medians.")
    print(f"Missing values in training: {X_train.isnull().sum().sum()}")
    print(f"Missing values in testing: {X_test.isnull().sum().sum()}")

    return X_train, X_test

def check_class_distribution(y_train, y_test):
    """Display class distribution in training and testing sets."""
    print("\nTraining class distribution:")
    print(y_train.value_counts())

    print("\nTesting class distribution:")
    print(y_test.value_counts())

def remove_ambiguous_records(df):
    """Remove feature combinations associated with multiple labels."""

    print("\nChecking ambiguous records...")

    feature_cols = [col for col in df.columns if col != "Label"]

    ambiguous = (
        df.groupby(feature_cols, dropna=False)["Label"]
        .transform("nunique") > 1
    )

    print(f"Ambiguous records found: {ambiguous.sum()}")

    df = df.loc[~ambiguous].copy()

    print(f"Remaining records: {len(df)}")

    return df


if __name__ == "__main__":
    df = load_data()
    df = handle_infinite_values(df)
    df = remove_redundant_features(df)
    df = check_missing_values(df)
    df = remove_ambiguous_records(df)

    X, y = separate_features_target(df)

    X_train, X_test, y_train, y_test = split_data(X, y)

    X_train, X_test = handle_missing_values(X_train, X_test)

    check_class_distribution(y_train, y_test)