"""Feature lists for modelling. Importable:

    from features import FEATURE_SETS, CATEGORICAL, TARGET, numeric_columns

Decisions (see reports/decisions.md):
  - IPv, LLC, Tot size and Variance are excluded: each is fully determined by another column
    (IPv = LLC = 1 - ARP; Tot size = AVG; Variance = Std squared). ARP, AVG and Std are kept.
  - Number is optional (Option C): two feature sets, with and without it.
  - Protocol Type is categorical (one-hot encoded in Stage 6, fitted on training data only).

Run as a script from the project root to check the lists against the cleaned data:
    python src/preprocessing/features.py
"""
from pathlib import Path

import pandas as pd

TARGET = "Label"
FAMILY = "Family"  # 8-class column, built with label_mapping.py

ALL_FEATURES = [
    "Header_Length", "Protocol Type", "Time_To_Live", "Rate",
    "fin_flag_number", "syn_flag_number", "rst_flag_number", "psh_flag_number",
    "ack_flag_number", "ece_flag_number", "cwr_flag_number",
    "ack_count", "syn_count", "fin_count", "rst_count",
    "HTTP", "HTTPS", "DNS", "Telnet", "SMTP", "SSH", "IRC",
    "TCP", "UDP", "DHCP", "ARP", "ICMP", "IGMP", "IPv", "LLC",
    "Tot sum", "Min", "Max", "AVG", "Std", "Tot size", "IAT", "Number", "Variance",
]
REDUNDANT = ["IPv", "LLC", "Tot size", "Variance"]
CATEGORICAL = ["Protocol Type"]

FEATURES_WITH_NUMBER = [c for c in ALL_FEATURES if c not in REDUNDANT]
FEATURES_WITHOUT_NUMBER = [c for c in FEATURES_WITH_NUMBER if c != "Number"]
FEATURE_SETS = {
    "with_number": FEATURES_WITH_NUMBER,
    "without_number": FEATURES_WITHOUT_NUMBER,
}


def numeric_columns(features):
    """The features that are scaled (everything except the categorical ones)."""
    return [c for c in features if c not in CATEGORICAL]


if __name__ == "__main__":
    sample = pd.read_parquet(sorted(Path("data/interim/cleaned").glob("*.parquet"))[-1])
    assert list(sample.columns) == ALL_FEATURES + [TARGET], "lists do not match the cleaned files"
    assert set(REDUNDANT) <= set(ALL_FEATURES) and set(CATEGORICAL) <= set(ALL_FEATURES)

    schema = pd.DataFrame({
        "feature": ALL_FEATURES,
        "role": ["categorical" if c in CATEGORICAL else "numeric" for c in ALL_FEATURES],
        "excluded_redundant": [c in REDUNDANT for c in ALL_FEATURES],
        "in_with_number": [c in FEATURES_WITH_NUMBER for c in ALL_FEATURES],
        "in_without_number": [c in FEATURES_WITHOUT_NUMBER for c in ALL_FEATURES],
    })
    schema.to_csv("reports/feature_sets.csv", index=False, lineterminator="\n")

    print(f"All features in the cleaned data: {len(ALL_FEATURES)}")
    print(f"Excluded as redundant: {REDUNDANT}")
    print(f"with_number:    {len(FEATURES_WITH_NUMBER)} features "
          f"({len(numeric_columns(FEATURES_WITH_NUMBER))} numeric + {len(CATEGORICAL)} categorical)")
    print(f"without_number: {len(FEATURES_WITHOUT_NUMBER)} features "
          f"({len(numeric_columns(FEATURES_WITHOUT_NUMBER))} numeric + {len(CATEGORICAL)} categorical)")
    print("Checks passed. Saved to reports/feature_sets.csv")