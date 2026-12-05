select start_date, customer_id, count(*) as n from {{ ref('experiment_panel') }} group by 1, 2 having count(*) > 1
