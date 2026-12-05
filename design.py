"""Design choices on the development starts only (weekly, June-December 2010).

The 2011 starts are frozen: this script never reads them. Writes results.json["dev"].
Every A/B number here comes from random 50/50 splits of real customers (A/A) or from
effects injected on purpose; there is no real experiment in the data.
"""
import json
from pathlib import Path

import numpy as np

from abtest import (WEEKLY_LOOKS, Z_ALPHA, connect, cuped, first_crossing, load_daily, load_panel, mde_rel,
                    obf_bounds, regress_out, split_masks, winsorize, winsorize_cols, z_stats)

rng = np.random.default_rng(2026)
AA_REPS, POWER_REPS = 400, 200
LIFTS = [0.1, 0.2, 0.3, 0.4, 0.5]
CAPS = [None, 0.999, 0.99, 0.95]
REV_COVS = ["pre_rev_28", "pre_rev_91", "pre_rev_182"]
MULTI_REV = ["pre_rev_182", "pre_rev_28", "pre_orders_182", "days_since_last_order"]
BIN_COVS = ["pre_orders_28", "pre_orders_91", "pre_orders_182"]
MULTI_BIN = ["pre_orders_182", "pre_orders_28", "days_since_last_order"]
OBF = obf_bounds(len(WEEKLY_LOOKS))


def welch_z(a, b):
    return (b.mean() - a.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


def r2(y, X):
    return 1 - regress_out(y, X).var() / y.var()


def analyse(y, x, t, metric):
    """z and relative lift for one split; metric in raw / cuped / cap99 / cuped_cap99."""
    if metric.startswith("cuped"):
        q = 0.99 if metric.endswith("cap99") else None
        v = cuped(winsorize(y, q), winsorize(x, q))
    else:
        v = winsorize(y, 0.99 if metric == "cap99" else None)
    base = winsorize(y, 0.99 if "cap99" in metric else None)[~t].mean()
    return welch_z(v[~t], v[t]), (v[t].mean() - v[~t].mean()) / base


def one_start(g, cum):
    y, x = g.rev_28.to_numpy(float), g.pre_rev_182.to_numpy(float)
    assert np.allclose(cum[:, -1], y), "daily paths do not add up to rev_28"
    b, xb = g.purchased_28.to_numpy(float), g.pre_orders_182.to_numpy(float)
    X = g[MULTI_REV].fillna(183).to_numpy(float)
    Xb = g[MULTI_BIN].fillna(183).to_numpy(float)
    row = {"start": str(g.start_date.iloc[0].date()), "eligible": len(g), "purchase_rate_28": b.mean(),
           "mean_rev_28": y.mean(), "cv_rev_28": y.std(ddof=1) / y.mean(), "share_negative_rev_28": (y < 0).mean(),
           "mde_rev_14": mde_rel(g.rev_14.to_numpy(float)), "mde_rev_28": mde_rel(y), "mde_purchase_28": mde_rel(b)}
    if g.rev_56.notna().all():
        row["mde_rev_56"] = mde_rel(g.rev_56.to_numpy(float))
    for c in REV_COVS:
        row[f"rho2_rev_{c}"] = np.corrcoef(y, g[c])[0, 1] ** 2
    row["r2_rev_multi"] = r2(y, X)
    for c in BIN_COVS:
        row[f"rho2_bin_{c}"] = np.corrcoef(b, g[c])[0, 1] ** 2
    row["r2_bin_multi"] = r2(b, Xb)
    row["mde_purchase_28_cuped"] = mde_rel(cuped(b, xb)) if b.std() else None
    for q in CAPS:
        k = "none" if q is None else str(q)
        row[f"mde_rev_28_cap_{k}"] = mde_rel(winsorize(y, q))
        row[f"mde_rev_28_cuped_cap_{k}"] = mde_rel(cuped(winsorize(y, q), winsorize(x, q)))

    # A/A: four stopping rules on 28 daily cumulative paths, raw and CUPED
    masks = split_masks(rng, len(y), AA_REPS)
    for name, paths in (("raw", cum), ("cuped", cuped(cum, x))):
        Z = z_stats(paths, masks)
        row[f"aa_{name}_fixed"] = np.mean(np.abs(Z[:, -1]) > Z_ALPHA)
        row[f"aa_{name}_daily_peek"] = np.mean((np.abs(Z) > Z_ALPHA).any(1))
        row[f"aa_{name}_weekly_peek"] = np.mean((np.abs(Z[:, WEEKLY_LOOKS - 1]) > Z_ALPHA).any(1))
        row[f"aa_{name}_obf_weekly"] = first_crossing(Z[:, WEEKLY_LOOKS - 1], OBF)[0].mean()
    row["aa_cap99_fixed"] = np.mean(np.abs(z_stats(winsorize(y, 0.99), masks)) > Z_ALPHA)
    Zc = z_stats(cuped(winsorize_cols(cum[:, WEEKLY_LOOKS - 1], 0.99), winsorize(x, 0.99)), masks)
    row["aa_cuped_cap99_fixed"] = np.mean(np.abs(Zc[:, -1]) > Z_ALPHA)
    row["aa_cuped_cap99_weekly_peek"] = np.mean((np.abs(Zc) > Z_ALPHA).any(1))
    row["aa_cuped_cap99_obf_weekly"] = first_crossing(Zc, OBF)[0].mean()

    # injected multiplicative lifts: power and how much of the lift each estimator recovers
    masks = split_masks(rng, len(y), POWER_REPS)
    for d in LIFTS:
        res = {m: [] for m in ("raw", "cuped", "cap99", "cuped_cap99")}
        seq, seq_cap = [], []
        for t in masks:
            yi = y * (1 + d * t)
            for m in res:
                res[m].append(analyse(yi, x, t, m))
            Zp = z_stats(cuped(cum[:, WEEKLY_LOOKS - 1] * (1 + d * t)[:, None], x), t[None, :])
            rej, stop = first_crossing(Zp, OBF)
            seq.append((rej[0], WEEKLY_LOOKS[stop[0]]))
            looks = cum[:, WEEKLY_LOOKS - 1] * (1 + d * t)[:, None]
            Zq = z_stats(cuped(winsorize_cols(looks, 0.99), winsorize(x, 0.99)), t[None, :])
            rej, stop = first_crossing(Zq, OBF)
            seq_cap.append((rej[0], WEEKLY_LOOKS[stop[0]]))
        for m, v in res.items():
            v = np.array(v)
            row[f"power_{m}_{d}"] = np.mean(np.abs(v[:, 0]) > Z_ALPHA)
            row[f"lift_recovered_{m}_{d}"] = v[:, 1].mean() / d
        seq = np.array(seq, float)
        row[f"power_cuped_obf_{d}"] = seq[:, 0].mean()
        row[f"mean_stop_day_cuped_obf_{d}"] = seq[:, 1].mean()
        seq_cap = np.array(seq_cap, float)
        row[f"power_cuped_cap99_obf_{d}"] = seq_cap[:, 0].mean()
        row[f"mean_stop_day_cuped_cap99_obf_{d}"] = seq_cap[:, 1].mean()
        # purchase rate: turn non-buyers in treatment into buyers so the rate rises by d (relative)
        hits_raw = hits_cuped = 0
        for t in masks:
            p = b[t].mean()
            bi = b.copy()
            flip = t & (b == 0) & (rng.random(len(b)) < d * p / (1 - p))
            bi[flip] = 1
            hits_raw += abs(welch_z(bi[~t], bi[t])) > Z_ALPHA
            v = cuped(bi, xb)
            hits_cuped += abs(welch_z(v[~t], v[t])) > Z_ALPHA
        row[f"power_purchase_raw_{d}"] = hits_raw / POWER_REPS
        row[f"power_purchase_cuped_{d}"] = hits_cuped / POWER_REPS
    return row


def summarise(rows):
    keys = [k for k in rows[0] if k != "start"]
    return {k: float(np.median([r[k] for r in rows if r.get(k) is not None])) for k in keys}


def main():
    con = connect()
    panel = load_panel(con, frozen=False)
    assert not panel.is_frozen.any()
    daily = load_daily(con, panel)
    rows = [one_start(g, daily[s].cumsum(1)) for s, g in panel.groupby("start_date")]
    med = summarise(rows)
    pooled = {k: float(np.mean([r[k] for r in rows])) for k in rows[0] if k.startswith(("aa_", "power_"))}

    # sensitivity: drop the 12,133 exact repeats of a line inside one invoice
    alt = load_panel(connect("/tmp/p2/warehouse_norepeats.duckdb" if Path("/tmp/p2").exists() else "data/warehouse_norepeats.duckdb"), frozen=False)
    sens = {"mde_rev_28": float(np.median([mde_rel(g.rev_28.to_numpy(float)) for _, g in alt.groupby("start_date")])),
            "rho2_rev_pre_rev_182": float(np.median([np.corrcoef(g.rev_28, g.pre_rev_182)[0, 1] ** 2 for _, g in alt.groupby("start_date")]))}

    out = Path("results.json")
    res = json.loads(out.read_text()) if out.exists() else {}
    res["dev"] = {"starts": len(rows), "first": rows[0]["start"], "last": rows[-1]["start"], "aa_reps_per_start": AA_REPS,
                  "power_reps_per_start": POWER_REPS, "obf_bounds": OBF.round(3).tolist(), "median": med,
                  "pooled_rates": pooled, "sensitivity_no_exact_repeats": sens, "per_start": rows}
    out.write_text(json.dumps(res, indent=2, default=float))
    for k, v in med.items():
        if not k.startswith(("power_", "lift_", "mean_stop", "aa_")):
            print(f"{k:34s} {v:.4f}")
    print("A/A pooled false-positive rate (", AA_REPS * len(rows), "splits):")
    for k, v in pooled.items():
        if k.startswith("aa_"):
            print(f"  {k:28s} {v:.4f}")
    print("power (pooled) / lift recovered (median) / OBF stop day:")
    for d in LIFTS:
        print(f"  lift {d:.0%}: " + "  ".join(f"{m} {pooled[f'power_{m}_{d}']:.2f}" for m in ("raw", "cuped", "cap99", "cuped_cap99", "cuped_obf", "cuped_cap99_obf", "purchase_raw", "purchase_cuped"))
              + "  | recovered " + " ".join(f"{m} {med[f'lift_recovered_{m}_{d}']:.2f}" for m in ("raw", "cuped", "cap99", "cuped_cap99"))
              + f"  | OBF stop day {med[f'mean_stop_day_cuped_obf_{d}']:.1f} / capped {med[f'mean_stop_day_cuped_cap99_obf_{d}']:.1f}")
    print("sensitivity without exact repeats:", sens)


if __name__ == "__main__":
    main()
