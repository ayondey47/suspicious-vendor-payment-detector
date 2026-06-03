import pandas as pd
from sklearn.ensemble import IsolationForest

FEATURE_COLS = [
    "log_amount", "is_round_amount", "is_weekend", "has_invoice",
    "vendor_payment_count", "daily_vendor_count", "is_new_vendor", "is_large"
]


def train_and_score(df: pd.DataFrame) -> pd.Series:
    """Train Isolation Forest on payment features and return 0–100 anomaly scores."""
    try:
        feature_df = df[FEATURE_COLS].copy().fillna(0)

        if len(feature_df) < 5:
            return pd.Series(50.0, index=df.index)

        clf = IsolationForest(n_estimators=100, contamination=0.1, random_state=42)
        clf.fit(feature_df)

        raw = clf.decision_function(feature_df)
        inverted = -raw

        min_s, max_s = inverted.min(), inverted.max()
        if max_s == min_s:
            return pd.Series(50.0, index=df.index)

        normalized = (inverted - min_s) / (max_s - min_s) * 100
        return pd.Series(normalized, index=df.index).clip(0, 100)
    except Exception:
        return pd.Series(50.0, index=df.index)
