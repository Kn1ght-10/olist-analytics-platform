select
    p.product_id,
    coalesce(t.product_category_name_english, p.product_category_name, 'unknown') as product_category,
    cast(p.product_weight_g as double)   as product_weight_g,
    cast(p.product_length_cm as double)  as product_length_cm,
    cast(p.product_height_cm as double)  as product_height_cm,
    cast(p.product_width_cm as double)   as product_width_cm
from {{ source('raw', 'products') }} p
left join {{ source('raw', 'category_translation') }} t
    on p.product_category_name = t.product_category_name
