"""Data-quality audit on the dbt staging model -> reports/data_quality.md + audit.json."""
import json

import duckdb

con = duckdb.connect("data/warehouse.duckdb", read_only=True)
q = lambda sql: con.execute(sql).fetchall()
one = lambda sql: q(sql)[0]

L = "stg_invoice_lines"
total_lines, total_gross = one(f"select count(*), sum(line_revenue) filter (where not is_cancellation) from {L}")
res = {"total_lines": total_lines, "total_gross_revenue": round(total_gross, 2)}

res["sheets"] = [dict(zip(["sheet", "lines", "first", "last"], (s, n, str(a), str(b))))
                 for s, n, a, b in q(f"select sheet, count(*), min(invoiced_at), max(invoiced_at) from {L} group by 1 order by 1")]

def row(name, where, decision):
    n, rev = one(f"select count(*), coalesce(sum(line_revenue), 0) from {L} where {where}")
    return {"issue": name, "lines": n, "share_of_lines": n / total_lines, "revenue": round(rev, 2), "decision": decision}

rows = [
    row("Line repeated in both yearly sheets (overlap)", "is_sheet_overlap", "counted once (2009-2010 copy kept)"),
    row("No customer ID", "customer_id is null", "out of the experiment population; share reported"),
    row("Cancellation line (invoice starts with C)", "is_cancellation", "kept: net revenue = orders minus cancellations"),
    row("Bad-debt adjustment (invoice starts with A)", "is_bad_debt_adjustment", "excluded (not a sale)"),
    row("Non-product stock code (postage, fees, manual, samples...)", "not is_product", "excluded from revenue metrics"),
    row("Price = 0", "price = 0", "kept (no revenue effect)"),
    row("Price < 0", "price < 0", "excluded (only bad-debt adjustments)"),
    row("Negative quantity without a C invoice", "quantity < 0 and not is_cancellation", "no customer ID -> already outside the population"),
    row("Missing description", "description is null", "kept (stock code is the key)"),
]
dup_lines, dup_rev = one(f"""
    select coalesce(sum(n - 1), 0), coalesce(sum((n - 1) * rev), 0) from (
        select count(*) n, any_value(line_revenue) rev from {L} where not is_sheet_overlap
        group by invoice, stock_code, description, quantity, invoiced_at, price, customer_id having count(*) > 1)""")
rows.append({"issue": "Exact repeat of a line within the same invoice", "lines": dup_lines,
             "share_of_lines": dup_lines / total_lines, "revenue": round(dup_rev, 2),
             "decision": "kept for now; sensitivity check (could be two scans of one item)"})
res["issues"] = rows

res["top_non_product_codes"] = [dict(zip(["stock_code", "lines", "revenue"], (c, n, round(r, 2)))) for c, n, r in q(
    f"select stock_code, count(*), sum(line_revenue) from {L} where not is_product group by 1 order by abs(sum(line_revenue)) desc limit 8")]
res["largest_lines"] = [dict(zip(["invoice", "invoiced_at", "customer_id", "stock_code", "quantity", "price", "revenue"],
                                 (i, str(t), c, s, qn, p, round(r, 2)))) for i, t, c, s, qn, p, r in q(
    f"select invoice, invoiced_at, customer_id, stock_code, quantity, price, line_revenue from {L} where not is_sheet_overlap order by abs(line_revenue) desc limit 6")]

clean = "customer_id is not null and is_product and not is_sheet_overlap"
n_cust, rev_cust = one(f"select count(distinct customer_id), sum(line_revenue) from {L} where {clean}")
rev_all = one(f"select sum(line_revenue) from {L} where is_product and not is_sheet_overlap")[0]
res["population"] = {"customers": n_cust, "net_product_revenue_identified": round(rev_cust, 2),
                     "share_of_net_product_revenue": rev_cust / rev_all}
res["multi_country_customers"] = one(f"select count(*) from (select customer_id from {L} where customer_id is not null group by 1 having count(distinct country) > 1)")[0]

json.dump(res, open("audit.json", "w"), indent=2, default=str)

md = ["# Data quality — Online Retail II", "",
      f"{total_lines:,} lines in the workbook (UCI states 1,067,371). Every count comes from `audit.py` on the dbt staging model.", "",
      "| Sheet | Lines | First invoice | Last invoice |", "|---|---|---|---|"]
md += [f"| {s['sheet']} | {s['lines']:,} | {s['first']} | {s['last']} |" for s in res["sheets"]]
md += ["", "| Issue | Lines | Share of lines | Revenue (£) | Decision |", "|---|---|---|---|---|"]
md += [f"| {r['issue']} | {r['lines']:,} | {r['share_of_lines']:.1%} | {r['revenue']:,.0f} | {r['decision']} |" for r in rows]
p = res["population"]
md += ["", f"Experiment population after the rules above: {p['customers']:,} customers, carrying {p['share_of_net_product_revenue']:.1%} of net product revenue. "
       f"{res['multi_country_customers']} customer IDs appear with more than one country.", "",
       "Largest single lines (absolute revenue):", "", "| Invoice | Time | Customer | Stock code | Qty | Price | Revenue (£) |", "|---|---|---|---|---|---|---|"]
md += [f"| {r['invoice']} | {r['invoiced_at']} | {r['customer_id']} | {r['stock_code']} | {r['quantity']:,} | {r['price']} | {r['revenue']:,.0f} |" for r in res["largest_lines"]]
open("reports/data_quality.md", "w").write("\n".join(md) + "\n")
print("\n".join(md))
