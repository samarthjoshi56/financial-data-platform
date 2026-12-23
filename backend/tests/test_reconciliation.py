import pytest
from app.reconciliation import ReconciliationRow,compare_records

def test_reconciliation_matches_and_detects_differences():
    source=[ReconciliationRow(transaction_ref="a",amount=10),ReconciliationRow(transaction_ref="b",amount=20)]
    ledger=[ReconciliationRow(transaction_ref="a",amount=10),ReconciliationRow(transaction_ref="b",amount=19),ReconciliationRow(transaction_ref="c",amount=5)]
    result=compare_records(source,ledger,tolerance=0.01)
    assert result["matched_count"]==1
    assert result["mismatched_count"]==1
    assert result["missing_in_source"]==1
    assert result["status"]=="review_required"

def test_reconciliation_rejects_duplicate_keys():
    rows=[ReconciliationRow(transaction_ref="a",amount=1),ReconciliationRow(transaction_ref="a",amount=2)]
    with pytest.raises(ValueError): compare_records(rows,[])

def test_reconciliation_handles_empty_sources():
    result=compare_records([],[])
    assert result["status"]=="matched"
    assert result["source_count"]==0 and result["ledger_count"]==0
