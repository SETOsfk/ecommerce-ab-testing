-- One row per line of the workbook, typed and flagged. Nothing is dropped here.
with src as (
    select * from read_parquet('{{ var("raw_parquet") }}')
),
typed as (
    select
        sheet || ':' || excel_row                       as line_id,
        sheet,
        excel_row,
        invoice,
        upper(left(invoice, 1)) = 'C'                   as is_cancellation,
        upper(left(invoice, 1)) = 'A'                   as is_bad_debt_adjustment,
        stockcode                                       as stock_code,
        regexp_matches(stockcode, '^[0-9]{5}')          as is_product,
        description,
        quantity,
        invoicedate                                     as invoiced_at,
        cast(invoicedate as date)                       as invoice_date,
        price,
        quantity * price                                as line_revenue,
        customer_id,
        country
    from src
)
select
    *,
    -- second and later copies of an identical line inside one invoice (kept by default; see decisions.md)
    row_number() over (
        partition by sheet, invoice, stock_code, description, quantity, invoiced_at, price, customer_id
        order by excel_row) > 1 as is_exact_repeat,
    -- the two yearly sheets overlap: a line also present in the other sheet is counted once
    sheet = 'Year 2010-2011' and exists (
        select 1 from typed o
        where o.sheet = 'Year 2009-2010'
          and o.invoice = typed.invoice and o.stock_code = typed.stock_code
          and o.quantity = typed.quantity and o.invoiced_at = typed.invoiced_at
          and o.price = typed.price
    ) as is_sheet_overlap
from typed
