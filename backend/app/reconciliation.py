import pandas as pd
from pydantic import BaseModel, Field

class ReconciliationRow(BaseModel):
    transaction_ref: str = Field(min_length=1,max_length=64)
    amount: float = Field(gt=0,le=10_000_000)

class ReconciliationRequest(BaseModel):
    source: list[ReconciliationRow] = Field(max_length=10000)
    ledger: list[ReconciliationRow] = Field(max_length=10000)
    tolerance: float = Field(default=0.01,ge=0,le=10)

def compare_records(source:list[ReconciliationRow],ledger:list[ReconciliationRow],tolerance:float=0.01)->dict:
    columns=["transaction_ref","amount"]
    left=pd.DataFrame([x.model_dump() for x in source],columns=columns).rename(columns={"amount":"source_amount"})
    right=pd.DataFrame([x.model_dump() for x in ledger],columns=columns).rename(columns={"amount":"ledger_amount"})
    if not left.empty and left.transaction_ref.duplicated().any(): raise ValueError("Source contains duplicate transaction references")
    if not right.empty and right.transaction_ref.duplicated().any(): raise ValueError("Ledger contains duplicate transaction references")
    merged=left.merge(right,on="transaction_ref",how="outer",indicator=True)
    in_both=merged["_merge"]=="both"
    diff=(merged.loc[in_both,"source_amount"]-merged.loc[in_both,"ledger_amount"]).abs()
    mismatched=int((diff>tolerance).sum());matched=int((diff<=tolerance).sum())
    missing_ledger=int((merged["_merge"]=="left_only").sum())
    missing_source=int((merged["_merge"]=="right_only").sum())
    return {"source_count":len(left),"ledger_count":len(right),"matched_count":matched,
      "missing_in_ledger":missing_ledger,"missing_in_source":missing_source,
      "mismatched_count":mismatched,"absolute_variance":round(float(diff.sum()),2),
      "tolerance":tolerance,"status":"matched" if not (missing_ledger or missing_source or mismatched) else "review_required"}
