-- Purchase lifecycle funnel: of customers whose first order day leaves 90 days of follow-up,
-- how many order on a second and a third day within 90 days of the first. December 2009 is left out (left-censored).
with o as (
    select customer_id, day, row_number() over (partition by customer_id order by day) as k
    from {{ ref('customer_day') }}
    where orders > 0
),
f as (select customer_id, day as first_day from o where k = 1),
last_day as (select max(day) as d from {{ ref('customer_day') }})
select
    date_trunc('month', f.first_day)                                          as first_month,
    count(*)                                                                  as new_customers,
    count(*) filter (where exists (select 1 from o where o.customer_id = f.customer_id and o.k = 2 and o.day <= f.first_day + 90))
                                                                              as second_within_90,
    count(*) filter (where exists (select 1 from o where o.customer_id = f.customer_id and o.k = 3 and o.day <= f.first_day + 90))
                                                                              as third_within_90
from f, last_day
where f.first_day >= date '2010-01-01' and f.first_day <= last_day.d - 90
group by 1
order by 1
