{{ config(materialized='view') }}

select
    cast(transaction_ref as string) as transaction_id,
    cast(token_ref as string) as synthetic_token_id,
    cast(merchant_id as string) as merchant_id,
    cast(merchant_name as string) as merchant_name,
    cast(category as string) as merchant_category,
    cast(amount as numeric) as amount,
    upper(cast(currency as string)) as currency,
    lower(cast(status as string)) as transaction_status,
    cast(event_time as timestamp) as event_timestamp,
    cast(batch_id as string) as batch_id
from {{ source('raw', 'transactions') }}
where transaction_ref is not null
