import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
from risk_engine import analyze_csv

def test_duplicate_invoice_and_missing_approval_are_flagged():
    csv_text = """transaction_id,transaction_date,vendor,amount,department,invoice_id,approved_by
T1,2026-11-02,Vendor A,120000,IT,INV1,Manager
T2,2026-11-03,Vendor B,5000,HR,INV1,
"""
    result = analyze_csv(csv_text)
    assert len(result["records"]) == 2
    assert any("Duplicate invoice ID" in reason for reason in result["records"][0]["risk_reasons"])
    assert "Approval information missing" in result["records"][1]["risk_reasons"]

def test_missing_required_column_fails():
    with pytest.raises(ValueError, match="Missing required columns"):
        analyze_csv("transaction_id,vendor,amount\nT1,A,10\n")

def test_invalid_amount_fails():
    csv_text = """transaction_id,transaction_date,vendor,amount,department
T1,2026-11-02,A,abc,IT
"""
    with pytest.raises(ValueError, match="Invalid amount"):
        analyze_csv(csv_text)

def test_invalid_date_fails():
    csv_text = """transaction_id,transaction_date,vendor,amount,department
T1,not-a-date,A,100,IT
"""
    with pytest.raises(ValueError, match="Invalid transaction_date"):
        analyze_csv(csv_text)
