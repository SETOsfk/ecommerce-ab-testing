select * from {{ ref('repeat_funnel') }} where not (new_customers >= second_within_90 and second_within_90 >= third_within_90)
