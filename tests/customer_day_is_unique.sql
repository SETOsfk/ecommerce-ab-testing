select customer_id, day, count(*) as n from {{ ref('customer_day') }} group by 1, 2 having count(*) > 1
