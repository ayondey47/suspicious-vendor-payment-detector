import pytest
import pandas as pd
from src.rules import (
    _duplicate_invoice_score, _split_payment_score, _round_amount_score,
    _new_vendor_large_score, _high_velocity_score, _weekend_payment_score,
    _missing_invoice_score, apply_rules
)


def make_df(**kwargs) -> pd.DataFrame:
    defaults = {
        "date": ["2024-01-15"],
        "vendor_name": ["Acme Corp"],
        "invoice_number": ["INV001"],
        "amount": [500.0],
        "department": ["Finance"],
        "approver": ["Jane"],
        "payment_method": ["Wire"]
    }
    defaults.update(kwargs)
    return pd.DataFrame(defaults)


class TestDuplicateInvoiceScore:
    def test_no_duplicate(self):
        df = pd.DataFrame({
            "vendor_name": ["Acme", "Beta"],
            "invoice_number": ["INV001", "INV002"],
            "amount": [100, 200], "date": ["2024-01-01", "2024-01-02"],
            "department": ["", ""], "approver": ["", ""], "payment_method": ["", ""]
        })
        scores = _duplicate_invoice_score(df)
        assert (scores == 0).all()

    def test_exact_duplicate(self):
        df = pd.DataFrame({
            "vendor_name": ["Acme", "Acme"],
            "invoice_number": ["INV001", "INV001"],
            "amount": [500, 500], "date": ["2024-01-01", "2024-01-02"],
            "department": ["", ""], "approver": ["", ""], "payment_method": ["", ""]
        })
        scores = _duplicate_invoice_score(df)
        assert (scores == 40).all()

    def test_empty_invoice_not_flagged(self):
        df = pd.DataFrame({
            "vendor_name": ["Acme", "Acme"],
            "invoice_number": ["", ""],
            "amount": [500, 500], "date": ["2024-01-01", "2024-01-02"],
            "department": ["", ""], "approver": ["", ""], "payment_method": ["", ""]
        })
        scores = _duplicate_invoice_score(df)
        assert (scores == 0).all()


class TestSplitPaymentScore:
    def test_single_payment_not_flagged(self):
        df = make_df(amount=[5000.0])
        scores = _split_payment_score(df)
        assert scores.iloc[0] == 0.0

    def test_two_same_day_payments_over_threshold(self):
        df = pd.DataFrame({
            "date": ["2024-01-15", "2024-01-15"],
            "vendor_name": ["Acme", "Acme"],
            "invoice_number": ["INV001", "INV002"],
            "amount": [3000.0, 3000.0],
            "department": ["", ""], "approver": ["", ""], "payment_method": ["", ""]
        })
        scores = _split_payment_score(df)
        assert (scores == 35.0).all()

    def test_two_same_day_payments_below_threshold(self):
        df = pd.DataFrame({
            "date": ["2024-01-15", "2024-01-15"],
            "vendor_name": ["Acme", "Acme"],
            "invoice_number": ["INV001", "INV002"],
            "amount": [100.0, 100.0],  # sum = 200, below 5000
            "department": ["", ""], "approver": ["", ""], "payment_method": ["", ""]
        })
        scores = _split_payment_score(df)
        assert (scores == 0.0).all()


class TestRoundAmountScore:
    def test_round_amount(self):
        df = make_df(amount=[1000.0])
        scores = _round_amount_score(df)
        assert scores.iloc[0] == 10.0

    def test_non_round_amount(self):
        df = make_df(amount=[1234.56])
        scores = _round_amount_score(df)
        assert scores.iloc[0] == 0.0

    def test_boundary_100(self):
        df = make_df(amount=[100.0])
        scores = _round_amount_score(df)
        assert scores.iloc[0] == 10.0

    def test_boundary_99(self):
        df = make_df(amount=[99.0])
        scores = _round_amount_score(df)
        assert scores.iloc[0] == 0.0


class TestNewVendorLargeScore:
    def test_new_vendor_large_amount(self):
        df = make_df(amount=[15000.0])
        scores = _new_vendor_large_score(df)
        assert scores.iloc[0] == 25.0

    def test_new_vendor_small_amount(self):
        df = make_df(amount=[500.0])
        scores = _new_vendor_large_score(df)
        assert scores.iloc[0] == 0.0

    def test_repeat_vendor_large_amount(self):
        df = pd.DataFrame({
            "vendor_name": ["Acme", "Acme"],
            "amount": [15000.0, 12000.0], "invoice_number": ["A", "B"],
            "date": ["2024-01-01", "2024-01-02"],
            "department": ["", ""], "approver": ["", ""], "payment_method": ["", ""]
        })
        scores = _new_vendor_large_score(df)
        assert (scores == 0).all()


class TestHighVelocityScore:
    def test_below_threshold(self):
        df = make_df()
        scores = _high_velocity_score(df)
        assert scores.iloc[0] == 0.0

    def test_at_threshold(self):
        rows = [{"date": f"2024-01-0{i}", "vendor_name": "Acme", "invoice_number": f"INV00{i}",
                 "amount": 100, "department": "", "approver": "", "payment_method": ""}
                for i in range(1, 7)]  # 6 rows
        df = pd.DataFrame(rows)
        scores = _high_velocity_score(df)
        assert (scores == 20.0).all()


class TestWeekendPaymentScore:
    def test_saturday(self):
        df = make_df(date=["2024-01-06"])  # Saturday
        scores = _weekend_payment_score(df)
        assert scores.iloc[0] == 15.0

    def test_sunday(self):
        df = make_df(date=["2024-01-07"])  # Sunday
        scores = _weekend_payment_score(df)
        assert scores.iloc[0] == 15.0

    def test_weekday(self):
        df = make_df(date=["2024-01-08"])  # Monday
        scores = _weekend_payment_score(df)
        assert scores.iloc[0] == 0.0


class TestMissingInvoiceScore:
    def test_no_invoice(self):
        df = make_df(invoice_number=[""])
        scores = _missing_invoice_score(df)
        assert scores.iloc[0] == 10.0

    def test_has_invoice(self):
        df = make_df(invoice_number=["INV001"])
        scores = _missing_invoice_score(df)
        assert scores.iloc[0] == 0.0


class TestApplyRules:
    def test_scores_in_range(self):
        df = pd.DataFrame({
            "date": ["2024-01-15"] * 5,
            "vendor_name": ["Acme", "Beta", "Gamma", "Delta", "Epsilon"],
            "invoice_number": ["INV001", "INV001", "", "INV004", "INV005"],
            "amount": [50000, 3000, 200, 1000, 500],
            "department": ["Finance"] * 5, "approver": ["Jane"] * 5,
            "payment_method": ["Wire"] * 5
        })
        scores = apply_rules(df)
        assert (scores >= 0).all()
        assert (scores <= 100).all()

    def test_returns_series_with_same_index(self):
        df = make_df()
        scores = apply_rules(df)
        assert list(scores.index) == list(df.index)
