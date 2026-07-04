with orders as (
    select * from {{ ref('stg_orders') }}
),

items as (
    select
        order_id,
        count(*)                                as item_count,
        sum(item_price)                         as items_value,
        sum(freight_value)                      as freight_value
    from {{ ref('stg_order_items') }}
    group by 1
),

payments as (
    select
        order_id,
        sum(payment_value)                      as payment_value,
        max(payment_installments)               as max_installments,
        arg_max(payment_type, payment_value)    as primary_payment_type
    from {{ ref('stg_order_payments') }}
    group by 1
),

reviews as (
    select order_id, review_score
    from {{ ref('stg_order_reviews') }}
)

select
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    c.customer_state,
    o.order_status,
    o.purchased_at,
    o.delivered_at,
    o.estimated_delivery_at,
    date_trunc('day', o.purchased_at)                          as purchase_date,
    date_trunc('month', o.purchased_at)                        as purchase_month,
    coalesce(i.item_count, 0)                                  as item_count,
    coalesce(i.items_value, 0)                                 as items_value,
    coalesce(i.freight_value, 0)                               as freight_value,
    coalesce(p.payment_value, 0)                               as payment_value,
    p.primary_payment_type,
    p.max_installments,
    r.review_score,
    datediff('day', o.purchased_at, o.delivered_at)            as delivery_days,
    datediff('day', o.estimated_delivery_at, o.delivered_at)   as delivery_vs_estimate_days,
    case
        when o.delivered_at is null then null
        when o.delivered_at > o.estimated_delivery_at then true
        else false
    end                                                        as is_late
from orders o
left join {{ ref('stg_customers') }} c using (customer_id)
left join items i using (order_id)
left join payments p using (order_id)
left join reviews r using (order_id)
