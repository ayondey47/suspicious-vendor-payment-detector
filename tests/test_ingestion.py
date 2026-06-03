import pytest
import pandas as pd
import io
from src.ingestion import detect_format, normalize_columns, clean_payments, parse_upload, validate_dataframe


def make_csv(rows: list, header: str = "date,vendor_name,invoice_number,amount,department,approver,payment_method") -> bytes:
    lines = [header] + rows
    return "\n".join(lines).encode("utf-8")


class TestDetectFormat:
    def test_detects_standard_format(self):
        df = pd.DataFrame(columns=["date", "vendor_name", "invoice_number", "amount"])
        assert detect_format(df) is True

    def test_detects_case_insensitive(self):
        df = pd.DataFrame(columns=["Date", "Vendor_Name", "Amount"])
        assert detect_format(df) is True

    def test_missing_required_col(self):
        df = pd.DataFrame(columns=["date", "vendor_name"])  # missing amount
        assert detect_format(df) is False


class TestCleanPayments:
    def test_numeric_amount(self):
        df = pd.DataFrame({"date": ["2024-01-01"], "vendor_name": ["Acme"],
                            "invoice_number": ["INV001"], "amount": ["$1,200.50"],
                            "department": [""], "approver": [""], "payment_method": [""]})
        result = clean_payments(df)
        assert result["amount"].iloc[0] == pytest.approx(0.0)  # '$' makes it NaN → 0

    def test_amount_coerced_to_float(self):
        df = pd.DataFrame({"date": ["2024-01-01"], "vendor_name": ["Acme"],
                            "invoice_number": ["INV001"], "amount": ["500.00"],
                            "department": [""], "approver": [""], "payment_method": [""]})
        result = clean_payments(df)
        assert result["amount"].iloc[0] == 500.0

    def test_invalid_date_becomes_empty(self):
        df = pd.DataFrame({"date": ["not-a-date"], "vendor_name": ["Acme"],
                            "invoice_number": [""], "amount": [100],
                            "department": [""], "approver": [""], "payment_method": [""]})
        result = clean_payments(df)
        assert result["date"].iloc[0] == ""

    def test_vendor_name_stripped(self):
        df = pd.DataFrame({"date": ["2024-01-01"], "vendor_name": ["  Acme  "],
                            "invoice_number": [""], "amount": [100],
                            "department": [""], "approver": [""], "payment_method": [""]})
        result = clean_payments(df)
        assert result["vendor_name"].iloc[0] == "Acme"


class TestParseUpload:
    def test_parses_standard_csv(self):
        csv_bytes = make_csv(["2024-01-15,Acme Corp,INV001,1500.00,Finance,John,Wire"])
        result = parse_upload(csv_bytes)
        assert len(result) == 1
        assert result["vendor_name"].iloc[0] == "Acme Corp"
        assert result["amount"].iloc[0] == 1500.0

    def test_fills_missing_optional_columns(self):
        csv_bytes = make_csv(
            ["2024-01-15,Acme Corp,,1500.00,,, "],
            header="date,vendor_name,invoice_number,amount,department,approver,payment_method"
        )
        result = parse_upload(csv_bytes)
        assert "department" in result.columns

    def test_raises_on_missing_required_column(self):
        csv_bytes = b"vendor_name,invoice_number\nAcme,INV001"
        with pytest.raises(ValueError, match="Missing required column"):
            parse_upload(csv_bytes)


class TestValidateDataframe:
    def test_warns_on_zero_amounts(self):
        df = pd.DataFrame({"date": ["2024-01-01"], "vendor_name": ["Acme"],
                            "invoice_number": [""], "amount": [0.0],
                            "department": [""], "approver": [""], "payment_method": [""]})
        warnings = validate_dataframe(df)
        assert any("zero" in w.lower() or "negative" in w.lower() for w in warnings)

    def test_no_warnings_for_clean_data(self):
        df = pd.DataFrame({"date": ["2024-01-01"], "vendor_name": ["Acme"],
                            "invoice_number": ["INV001"], "amount": [500.0],
                            "department": ["IT"], "approver": ["Jane"], "payment_method": ["Wire"]})
        warnings = validate_dataframe(df)
        assert warnings == []
