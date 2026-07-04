with customer_orders as (
    select
        o.customer_unique_id,
        c.cohort_month,
        date_diff('month', c.cohort_month, o.purchase_month) as month_index
    from {{ ref('int_orders_enriched') }} o
    inner join {{ ref('dim_customers') }} c using (customer_unique_id)
    where o.order_status not in ('canceled', 'unavailable')
),

cohort_sizes as (
    select cohort_month, count(distinct customer_unique_id) as cohort_size
    from customer_orders
    where month_index = 0
    group by 1
)

select
    co.cohort_month,
    co.month_index,
    cs.cohort_size,
    count(distinct co.customer_unique_id)                                as active_customers,
    count(distinct co.customer_unique_id) * 1.0 / nullif(cs.cohort_size, 0) as retention_rate
from customer_orders co
inner join cohort_sizes cs using (cohort_month)
group by 1, 2, 3
