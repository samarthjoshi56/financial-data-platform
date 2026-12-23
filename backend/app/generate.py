import argparse, csv, random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from app.seed import MERCHANTS, STATUSES

def generate_csv(output:str="data/synthetic_transactions.csv",count:int=1000,seed:int=20261223):
    rng=random.Random(seed); path=Path(output); path.parent.mkdir(parents=True,exist_ok=True)
    now=datetime.now(timezone.utc)
    fields=["transaction_ref","token_ref","merchant_id","merchant_name","category","amount","currency","status","event_time","batch_id"]
    with path.open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for i in range(count):
            mid,name,category=rng.choice(MERCHANTS)
            writer.writerow({"transaction_ref":f"txn_synth_{seed}_{i+1:07d}","token_ref":f"tok_synth_{rng.randrange(1,5000):05d}",
              "merchant_id":mid,"merchant_name":name,"category":category,"amount":f"{rng.uniform(2,750):.2f}",
              "currency":"USD","status":rng.choice(STATUSES),"event_time":(now-timedelta(minutes=rng.randrange(0,60*24*90))).isoformat(),
              "batch_id":f"batch_{seed}"})
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",default="data/synthetic_transactions.csv");p.add_argument("--count",type=int,default=1000);p.add_argument("--seed",type=int,default=20261223)
    a=p.parse_args();print(generate_csv(a.output,a.count,a.seed))
