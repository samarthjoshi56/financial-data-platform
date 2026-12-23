{{ config(materialized='table', partition_by={"field":"transaction_date","data_type":"date"}, cluster_by=["currency","merchant_id"]) }}

select
    date(event_timestamp) as transaction_date,
    currency,
    merchant_id,
    merchant_category,
    count(*) as transaction_count,
    countif(transaction_status = 'approved') as approved_count,
    countif(transaction_status = 'declined') as declined_count,
    sum(amount) as gross_volume,
    sum(if(transaction_status = 'approved', amount, 0)) as approved_volume,
    current_timestamp() as model_loaded_at
from {{ ref('stg_transactions') }}
group by 1,2,3,4
