-- every panel row must have an order in the 182 days before its start
select * from {{ ref('experiment_panel') }} where pre_orders_182 = 0 or days_since_last_order > 182
