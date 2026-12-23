"""Create deterministic processor and ledger CSV feeds with controlled defects."""
import argparse, csv, random
from pathlib import Path
from datetime import datetime, timedelta, timezone
FIELDS = ["source_record_id", "transaction_ref", "amount", "currency", "event_time", "merchant_id", "status"]
def generate(output_dir="data/feeds", count=100, seed=42):
    rng=random.Random(seed); root=Path(output_dir); root.mkdir(parents=True, exist_ok=True); now=datetime.now(timezone.utc)
    processor=[]; ledger=[]
    for i in range(count):
        ref=f"txn_{seed}_{i+1:06d}"; amount=round(rng.uniform(5,900),2)
        base={"transaction_ref":ref,"amount":amount,"currency":"USD","event_time":(now-timedelta(minutes=rng.randrange(0,10000))).isoformat(),"merchant_id":f"merchant_{rng.randrange(1,16):03d}","status":"settled"}
        processor.append({"source_record_id":f"proc_{i+1:06d}",**base})
        if i % 37 == 0: continue
        ledger_row={**base,"source_record_id":f"ledg_{i+1:06d}"}
        if i % 29 == 0: ledger_row["amount"]=round(amount+3.25,2)
        if i % 41 == 0: ledger_row["currency"]="EUR"
        ledger.append(ledger_row)
    for name, rows in (("processor.csv",processor),("ledger.csv",ledger)):
        with (root/name).open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=FIELDS);writer.writeheader();writer.writerows(rows)
    return {"processor":str(root/"processor.csv"),"ledger":str(root/"ledger.csv"),"count":count}
if __name__ == "__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--output-dir",default="data/feeds");parser.add_argument("--count",type=int,default=100);parser.add_argument("--seed",type=int,default=42)
    args=parser.parse_args();print(generate(args.output_dir,args.count,args.seed))
