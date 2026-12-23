import argparse
from app.database import SessionLocal,Base,engine
from app.ingestion import ingest_csv

def main():
    parser=argparse.ArgumentParser();parser.add_argument("path");args=parser.parse_args()
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        print(ingest_csv(db,args.path))
if __name__=="__main__":main()
