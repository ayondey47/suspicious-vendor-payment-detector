import pytest
import pandas as pd
from src.scorer import assign_tier, score_payments


class TestAssignTier:
    def test_critical(self):
        assert assign_tier(80) == "Critical"
        assert assign_tier(100) == "Critical"
        assert assign_tier(80.0) == "Critical"

    def test_high(self):
        assert assign_tier(60) == "High"
        assert assign_tier(79) == "High"

    def test_medium(self):
        assert assign_tier(30) == "Medium"
        assert assign_tier(59) == "Medium"

    def test_low(self):
        assert assign_tier(0) == "Low"
        assert assign_tier(29) == "Low"

    def test_boundary_80(self):
        assert assign_tier(80) == "Critical"
        assert assign_tier(79) == "High"

    def test_boundary_60(self):
        assert assign_tier(60) == "High"
        assert assign_tier(59) == "Medium"

    def test_boundary_30(self):
        assert assign_tier(30) == "Medium"
        assert assign_tier(29) == "Low"


def make_payments(n=10) -> pd.DataFrame:
    return pd.DataFrame({
        "date": ["2024-01-15"] * n,
        "vendor_name": [f"Vendor{i}" for i in range(n)],
        "invoice_number": [f"INV{i:03d}" for i in range(n)],
        "amount": [float(100 * (i + 1)) for i in range(n)],
        "department": ["Finance"] * n,
        "approver": ["Jane"] * n,
        "payment_method": ["Wire"] * n
    })


class TestScorePayments:
    def test_returns_dataframe(self):
        df = make_payments()
        result = score_payments(df)
        assert isinstance(result, pd.DataFrame)

    def test_output_columns(self):
        df = make_payments()
        result = score_payments(df)
        assert "rule_score" in result.columns
        assert "ml_score" in result.columns
        assert "final_score" in result.columns
        assert "risk_tier" in result.columns

    def test_scores_in_valid_range(self):
        df = make_payments()
        result = score_payments(df)
        assert (result["rule_score"] >= 0).all()
        assert (result["rule_score"] <= 100).all()
        assert (result["ml_score"] >= 0).all()
        assert (result["ml_score"] <= 100).all()
        assert (result["final_score"] >= 0).all()
        assert (result["final_score"] <= 100).all()

    def test_tiers_are_valid_values(self):
        df = make_payments()
        result = score_payments(df)
        assert result["risk_tier"].isin(["Critical", "High", "Medium", "Low"]).all()

    def test_high_risk_inputs_score_high(self):
        df = pd.DataFrame({
            "date": ["2024-01-06"],  # Saturday
            "vendor_name": ["NewShell LLC"],
            "invoice_number": [""],  # missing invoice
            "amount": [50000.0],  # large round amount to new vendor
            "department": ["Finance"],
            "approver": ["Jane"],
            "payment_method": ["Wire"]
        })
        result = score_payments(df)
        assert result["final_score"].iloc[0] > 30  # at minimum Medium

    def test_single_row_does_not_crash(self):
        df = make_payments(n=1)
        result = score_payments(df)
        assert len(result) == 1

    def test_preserves_row_count(self):
        df = make_payments(n=20)
        result = score_payments(df)
        assert len(result) == 20
