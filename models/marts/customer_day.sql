-- Customer × day revenue from product lines of identified customers, overlap counted once.
select
    customer_id,
    invoice_date                                                   as day,
    sum(line_revenue) filter (where not is_cancellation)           as gross_revenue,
    coalesce(sum(line_revenue) filter (where is_cancellation), 0)  as cancelled_revenue,
    sum(line_revenue)                                              as net_revenue,
    count(distinct invoice) filter (where not is_cancellation)     as orders
from {{ ref('stg_invoice_lines') }}
where customer_id is not null
  and is_product
  and not is_sheet_overlap
  {% if var('drop_exact_repeats', false) %}and not is_exact_repeat{% endif %}
group by 1, 2
