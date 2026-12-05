-- One row per (test start, eligible customer): the population a customer-level A/B test would randomise.
-- Eligible = at least one order in the 182 days before the start. In-test and pre-period metrics side by side.
with starts as (
    select cast(s as date) as start_date
    from range(timestamp '{{ var("first_start") }}', timestamp '{{ var("last_start") }}' + interval 1 day, interval 7 day) t(s)
),
cd as (select * from {{ ref('customer_day') }}),
data_end as (select max(day) as last_day from cd),
eligible as (
    select distinct s.start_date, cd.customer_id
    from starts s
    join cd on cd.day >= s.start_date - 182 and cd.day < s.start_date and cd.orders > 0
)
select
    e.start_date,
    e.customer_id,
    e.start_date >= date '{{ var("frozen_from") }}'                                              as is_frozen,
    coalesce(sum(cd.net_revenue) filter (where cd.day >= e.start_date and cd.day < e.start_date + 14), 0) as rev_14,
    coalesce(sum(cd.net_revenue) filter (where cd.day >= e.start_date and cd.day < e.start_date + 28), 0) as rev_28,
    case when e.start_date + 56 <= (select last_day from data_end) + 1 then
        coalesce(sum(cd.net_revenue) filter (where cd.day >= e.start_date and cd.day < e.start_date + 56), 0) end as rev_56,
    coalesce(sum(cd.orders) filter (where cd.day >= e.start_date and cd.day < e.start_date + 28), 0) > 0   as purchased_28,
    coalesce(sum(cd.cancelled_revenue) filter (where cd.day >= e.start_date and cd.day < e.start_date + 28), 0) as cancelled_28,
    coalesce(sum(cd.net_revenue) filter (where cd.day >= e.start_date - 28 and cd.day < e.start_date), 0) as pre_rev_28,
    coalesce(sum(cd.net_revenue) filter (where cd.day >= e.start_date - 91 and cd.day < e.start_date), 0) as pre_rev_91,
    coalesce(sum(cd.net_revenue) filter (where cd.day >= e.start_date - 182 and cd.day < e.start_date), 0) as pre_rev_182,
    coalesce(sum(cd.orders) filter (where cd.day >= e.start_date - 28 and cd.day < e.start_date), 0)      as pre_orders_28,
    coalesce(sum(cd.orders) filter (where cd.day >= e.start_date - 91 and cd.day < e.start_date), 0)      as pre_orders_91,
    coalesce(sum(cd.orders) filter (where cd.day >= e.start_date - 182 and cd.day < e.start_date), 0)     as pre_orders_182,
    e.start_date - max(cd.day) filter (where cd.day < e.start_date and cd.orders > 0)            as days_since_last_order
from eligible e
join cd on cd.customer_id = e.customer_id and cd.day >= e.start_date - 182 and cd.day < e.start_date + 56
group by 1, 2
