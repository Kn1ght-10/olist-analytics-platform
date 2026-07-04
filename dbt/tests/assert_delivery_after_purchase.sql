-- a delivered order can never be delivered before it was purchased
select order_id
from {{ ref('stg_orders') }}
where delivered_at is not null
  and delivered_at < purchased_at
