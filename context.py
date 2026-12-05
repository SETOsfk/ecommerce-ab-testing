"""Product context for the dashboard (no design decision depends on it): cohort retention and the repeat-purchase funnel.
Writes results.json["context"]."""
import json
from pathlib import Path

from abtest import connect


def full_months(cohort):
    """Calendar months from the cohort month up to November 2011, the last complete month."""
    return (2011 - cohort.year) * 12 + 11 - cohort.month + 1


def main():
    con = connect()
    coh = con.execute("select cohort, customers, is_left_censored, months_since_first, share_active from cohort_retention order by 1, 4").df()
    fun = con.execute("select * from repeat_funnel").df()
    month = con.execute("""
        select date_trunc('month', day) as month, count(distinct customer_id) as active_customers, sum(net_revenue) as net_revenue
        from customer_day where orders > 0 or net_revenue <> 0 group by 1 order by 1""").df()
    tot = fun[["new_customers", "second_within_90", "third_within_90"]].sum()
    ctx = {
        # dense rows (a month with no buyer is 0, not missing); December 2011 is cut off because the data ends on the 9th
        "cohorts": [{"cohort": str(c.date())[:7], "customers": int(g.customers.iloc[0]), "left_censored": bool(g.is_left_censored.iloc[0]),
                     "share": [round(float(v), 4) for v in g.set_index("months_since_first").share_active
                               .reindex(range(full_months(c)), fill_value=0)]}
                    for c, g in coh.groupby("cohort") if full_months(c) > 0],
        "funnel_total": {k: int(v) for k, v in tot.items()},
        "funnel_by_month": [{"month": str(r.first_month.date())[:7], "new": int(r.new_customers), "second": int(r.second_within_90),
                             "third": int(r.third_within_90)} for r in fun.itertuples()],
        "monthly": [{"month": str(r.month.date())[:7], "active_customers": int(r.active_customers), "net_revenue": round(float(r.net_revenue), 2)}
                    for r in month.itertuples()],
    }
    out = Path("results.json")
    res = json.loads(out.read_text())
    res["context"] = ctx
    out.write_text(json.dumps(res, indent=2, default=float))
    t = ctx["funnel_total"]
    print(f"funnel: {t['new_customers']} new -> 2nd within 90d {t['second_within_90'] / t['new_customers']:.1%} -> 3rd {t['third_within_90'] / t['new_customers']:.1%}")
    for c in ctx["cohorts"][:4] + ctx["cohorts"][-3:]:
        print(c["cohort"], c["customers"], c["left_censored"], c["share"][:7])


if __name__ == "__main__":
    main()
