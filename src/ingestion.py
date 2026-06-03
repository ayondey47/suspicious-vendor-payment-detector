import pandas as pd
import io

EXPECTED_COLUMNS = ["date", "vendor_name", "invoice_number", "amount",
                    "department", "approver", "payment_method"]
REQUIRED_COLUMNS = {"date", "vendor_name", "amount"}


def detect_format(df: pd.DataFrame) -> bool:
    """Returns True if df already has the expected columns (case-insensitive)."""
    cols = {c.lower().strip() for c in df.columns}
    return REQUIRED_COLUMNS.issubset(cols)


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [c.lower().strip() for c in df.columns]
    return df


def fill_missing_columns(df: pd.DataFrame) -> pd.DataFrame:
    for col in EXPECTED_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    return df


def clean_payments(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["invoice_number"] = df["invoice_number"].fillna("").astype(str).str.strip()
    df["vendor_name"] = df["vendor_name"].fillna("Unknown").astype(str).str.strip()
    df["department"] = df["department"].fillna("").astype(str).str.strip()
    df["approver"] = df["approver"].fillna("").astype(str).str.strip()
    df["payment_method"] = df["payment_method"].fillna("").astype(str).str.strip()
    df["date"] = df["date"].dt.strftime("%Y-%m-%d").fillna("")
    return df


def parse_upload(file_bytes: bytes, column_mapping: dict = None) -> pd.DataFrame:
    """
    Parse a CSV upload into the standard vendor payment format.
    column_mapping: {expected_col: actual_col_in_file}
    """
    df = pd.read_csv(io.BytesIO(file_bytes))
    df = normalize_columns(df)

    if column_mapping:
        rename_map = {v.lower().strip(): k for k, v in column_mapping.items() if v}
        df = df.rename(columns=rename_map)

    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            raise ValueError(f"Missing required column: {col}")

    df = fill_missing_columns(df)
    df = clean_payments(df)

    return df[EXPECTED_COLUMNS]


def validate_dataframe(df: pd.DataFrame) -> list:
    """Return list of validation warnings."""
    warnings = []
    if df["amount"].le(0).any():
        warnings.append(f"{df['amount'].le(0).sum()} rows have zero or negative amounts.")
    if df["date"].str.strip().eq("").any():
        warnings.append(f"{df['date'].str.strip().eq('').sum()} rows have missing dates.")
    if df["vendor_name"].str.strip().eq("").any():
        warnings.append(f"{df['vendor_name'].str.strip().eq('').sum()} rows have missing vendor names.")
    return warnings
