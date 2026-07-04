-- (order_id, item_number) must be unique in stg_order_items
select order_id, item_number, count(*) as n
from {{ ref('stg_order_items') }}
group by 1, 2
having count(*) > 1
