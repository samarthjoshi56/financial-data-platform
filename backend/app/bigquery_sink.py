"""Optional BigQuery sink. Install requirements-warehouse.txt and configure ADC.

The API never reads credentials from request data. Grant the service identity only
the BigQuery job-user and target-dataset data-editor permissions it needs.
"""
import os
from google.cloud import bigquery

def load_csv_to_bigquery(uri:str,table_id:str,write_disposition:str="WRITE_APPEND"):
    if write_disposition not in {"WRITE_APPEND","WRITE_TRUNCATE","WRITE_EMPTY"}:
        raise ValueError("Unsupported BigQuery write disposition")
    client=bigquery.Client()
    config=bigquery.LoadJobConfig(source_format=bigquery.SourceFormat.CSV,skip_leading_rows=1,
      autodetect=False,write_disposition=write_disposition)
    job=client.load_table_from_uri(uri,table_id,job_config=config)
    job.result()
    return {"job_id":job.job_id,"output_rows":job.output_rows,"destination":table_id}
