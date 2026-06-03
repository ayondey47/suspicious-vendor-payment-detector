import pandas as pd
from src.fuzzy import find_similar_vendors


def _duplicate_invoice_score(df: pd.DataFrame) -> pd.Series:
    """Same vendor + same invoice number appears more than once: +40."""
    has_inv = df["invoice_number"].astype(str).str.strip() != ""
    dup = df.duplicated(subset=["vendor_name", "invoice_number"], keep=False) & has_inv
    return dup.astype(float) * 40


def _near_duplicate_score(df: pd.DataFrame) -> pd.Series:
    """Same vendor, amount within 5%, within 7 days: +25."""
    scores = pd.Series(0.0, index=df.index)
    df_work = df.copy()
    df_work["date_dt"] = pd.to_datetime(df_work["date"], errors="coerce")
    df_work["amount_f"] = pd.to_numeric(df_work["amount"], errors="coerce").fillna(0)

    for idx, row in df_work.iterrows():
        if pd.isna(row["date_dt"]) or row["amount_f"] == 0:
            continue
        peers = df_work[
            (df_work["vendor_name"] == row["vendor_name"]) &
            (df_work.index != idx) &
            df_work["date_dt"].notna()
        ]
        if peers.empty:
            continue
        date_close = (peers["date_dt"] - row["date_dt"]).abs() <= pd.Timedelta(days=7)
        amount_close = ((peers["amount_f"] - row["amount_f"]).abs() / (row["amount_f"] + 1e-9)) < 0.05
        if (date_close & amount_close).any():
            scores.at[idx] = 25.0
    return scores


def _split_payment_score(df: pd.DataFrame) -> pd.Series:
    """Multiple payments to same vendor on same day, day total >= $5,000: +35."""
    df_work = df.copy()
    df_work["amount_f"] = pd.to_numeric(df_work["amount"], errors="coerce").fillna(0)
    daily_count = df_work.groupby(["date", "vendor_name"])["amount_f"].transform("count")
    daily_sum = df_work.groupby(["date", "vendor_name"])["amount_f"].transform("sum")
    flag = (daily_count >= 2) & (daily_sum >= 5000)
    scores = pd.Series(0.0, index=df.index)
    scores[flag] = 35.0
    return scores


def _round_amount_score(df: pd.DataFrame) -> pd.Series:
    """Amount divisible by 100: +10."""
    amount = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    return (amount % 100 == 0).astype(float) * 10


def _new_vendor_large_score(df: pd.DataFrame) -> pd.Series:
    """Vendor appears only once in dataset and amount > $10,000: +25."""
    amount = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    vendor_count = df.groupby("vendor_name")["vendor_name"].transform("count")
    return ((vendor_count == 1) & (amount > 10000)).astype(float) * 25


def _high_velocity_score(df: pd.DataFrame) -> pd.Series:
    """Vendor has more than 5 payments in dataset: +20."""
    vendor_count = df.groupby("vendor_name")["vendor_name"].transform("count")
    return (vendor_count > 5).astype(float) * 20


def _weekend_payment_score(df: pd.DataFrame) -> pd.Series:
    """Payment date falls on a Saturday or Sunday: +15."""
    dates = pd.to_datetime(df["date"], errors="coerce")
    return dates.dt.dayofweek.isin([5, 6]).astype(float) * 15


def _missing_invoice_score(df: pd.DataFrame) -> pd.Series:
    """No invoice number provided: +10."""
    missing = df["invoice_number"].astype(str).str.strip() == ""
    return missing.astype(float) * 10


def _fuzzy_vendor_score(df: pd.DataFrame) -> pd.Series:
    """Vendor name within edit distance 2 of another vendor in dataset: +30."""
    all_vendors = df["vendor_name"].unique().tolist()
    scores = pd.Series(0.0, index=df.index)
    cache = {}
    for idx, row in df.iterrows():
        vname = row["vendor_name"]
        if vname not in cache:
            cache[vname] = find_similar_vendors(vname, all_vendors, threshold=2)
        if cache[vname]:
            scores.at[idx] = 30.0
    return scores


def _sequential_invoice_score(df: pd.DataFrame) -> pd.Series:
    """Different vendors share sequential numeric invoice numbers (diff <= 2): +20."""
    scores = pd.Series(0.0, index=df.index)
    inv_numeric = pd.to_numeric(
        df["invoice_number"].astype(str).str.strip(), errors="coerce"
    )
    valid_mask = inv_numeric.notna()
    if valid_mask.sum() < 2:
        return scores

    valid_df = df[valid_mask].copy()
    valid_df["inv_num"] = inv_numeric[valid_mask].astype(int)

    pairs_flagged = set()
    rows = list(valid_df[["vendor_name", "inv_num"]].itertuples())
    for i, r1 in enumerate(rows):
        for r2 in rows[i + 1:]:
            if r1.vendor_name != r2.vendor_name and abs(r1.inv_num - r2.inv_num) <= 2:
                pairs_flagged.add(r1.Index)
                pairs_flagged.add(r2.Index)

    for idx in pairs_flagged:
        scores.at[idx] = 20.0
    return scores


def apply_rules(df: pd.DataFrame) -> pd.Series:
    """Combine all rule scores, capped at 100."""
    scores = pd.Series(0.0, index=df.index)
    scores += _duplicate_invoice_score(df)
    scores += _near_duplicate_score(df)
    scores += _split_payment_score(df)
    scores += _round_amount_score(df)
    scores += _new_vendor_large_score(df)
    scores += _high_velocity_score(df)
    scores += _weekend_payment_score(df)
    scores += _missing_invoice_score(df)
    scores += _fuzzy_vendor_score(df)
    scores += _sequential_invoice_score(df)
    return scores.clip(0, 100)
