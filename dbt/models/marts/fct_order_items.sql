select
    oi.order_id,
    oi.item_number,
    oi.product_id,
    pr.product_category,
    oi.seller_id,
    s.seller_state,
    o.purchased_at,
    o.order_status,
    oi.item_price,
    oi.freight_value
from {{ ref('stg_order_items') }} oi
left join {{ ref('stg_products') }} pr using (product_id)
left join {{ ref('stg_sellers') }} s using (seller_id)
left join {{ ref('stg_orders') }} o using (order_id)
