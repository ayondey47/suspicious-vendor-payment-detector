import pandas as pd
import numpy as np


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["date_dt"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)

    # Temporal
    df["is_weekend"] = df["date_dt"].dt.dayofweek.isin([5, 6]).astype(int)
    df["day_of_week"] = df["date_dt"].dt.dayofweek.fillna(-1).astype(int)
    df["month"] = df["date_dt"].dt.month.fillna(0).astype(int)

    # Amount
    df["is_round_amount"] = (df["amount"] % 100 == 0).astype(int)
    df["log_amount"] = np.log1p(df["amount"])
    df["is_large"] = (df["amount"] > 10000).astype(int)

    # Invoice
    df["has_invoice"] = (df["invoice_number"].astype(str).str.strip().str.len() > 0).astype(int)
    df["invoice_len"] = df["invoice_number"].astype(str).str.len()

    # Vendor velocity
    vendor_count = df.groupby("vendor_name")["invoice_number"].transform("count")
    df["vendor_payment_count"] = vendor_count
    df["is_new_vendor"] = (vendor_count == 1).astype(int)

    # Daily payment count per vendor
    df["daily_vendor_count"] = df.groupby(["date", "vendor_name"])["amount"].transform("count")

    df.drop(columns=["date_dt"], inplace=True)
    return df
