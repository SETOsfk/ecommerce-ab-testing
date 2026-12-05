-- Monthly cohorts by first order month: share of each cohort that orders again N months later.
-- The December 2009 cohort is left-censored: it also holds customers who first ordered before the data starts.
with orders as (
    select customer_id, date_trunc('month', day) as month
    from {{ ref('customer_day') }}
    where orders > 0
    group by 1, 2
),
firsts as (select customer_id, min(month) as cohort from orders group by 1),
sizes as (select cohort, count(*) as customers from firsts group by 1)
select
    f.cohort,
    s.customers,
    f.cohort = date '2009-12-01'                     as is_left_censored,
    date_diff('month', f.cohort, o.month)            as months_since_first,
    count(distinct o.customer_id)                    as active,
    count(distinct o.customer_id) / s.customers      as share_active
from firsts f
join orders o using (customer_id)
join sizes s using (cohort)
group by 1, 2, 3, 4
