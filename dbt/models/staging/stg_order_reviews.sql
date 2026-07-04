with ranked as (
    select
        review_id,
        order_id,
        cast(review_score as integer)              as review_score,
        cast(review_creation_date as timestamp)    as review_created_at,
        cast(review_answer_timestamp as timestamp) as review_answered_at,
        row_number() over (
            partition by order_id
            order by review_answer_timestamp desc, review_id
        ) as rn
    from {{ source('raw', 'order_reviews') }}
)

-- one review per order: keep the latest answered review
select review_id, order_id, review_score, review_created_at, review_answered_at
from ranked
where rn = 1
