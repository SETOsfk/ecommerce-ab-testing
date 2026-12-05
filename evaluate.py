"""One run on the frozen 2011 starts with the design fixed in decisions.md. Writes results.json["frozen"]
and reports/readout_example.md. Nothing here is tuned: change the design in design.py, never here.
"""
import json
from pathlib import Path

import numpy as np
from scipy import stats

from abtest import (WEEKLY_LOOKS, Z_ALPHA, connect, cuped, first_crossing, load_daily, load_daily_counts, load_panel, mde_rel,
                    obf_bounds, split_masks, winsorize, winsorize_cols, z_stats)

CHOSEN = {"covariate": "pre_rev_182", "winsor_q": 0.99, "looks": WEEKLY_LOOKS.tolist(), "rule": "obf_weekly",
          "secondary": "purchased_28", "secondary_covariate": "pre_orders_182"}
Q = CHOSEN["winsor_q"]
OBF = obf_bounds(len(WEEKLY_LOOKS))
rng = np.random.default_rng(2027)
AA_REPS, POWER_REPS = 400, 200
LIFTS = [0.05, 0.1, 0.2, 0.3, 0.4, 0.5]


def chosen_paths(looks, x):
    return cuped(winsorize_cols(looks, Q), winsorize(x, Q))


def welch(a, b):
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return (b.mean() - a.mean()) / se, se


def one_start(g, cum, keep_paths=False):
    y, x = g.rev_28.to_numpy(float), g.pre_rev_182.to_numpy(float)
    b, xb = g.purchased_28.to_numpy(float), g.pre_orders_182.to_numpy(float)
    assert np.allclose(cum[:, -1], y)
    looks = cum[:, WEEKLY_LOOKS - 1]
    row = {"start": str(g.start_date.iloc[0].date()), "eligible": len(g), "purchase_rate_28": b.mean(),
           "mean_rev_28": y.mean(), "cv_rev_28": y.std(ddof=1) / y.mean(),
           "rho2": np.corrcoef(y, x)[0, 1] ** 2,
           "mde_raw": mde_rel(y), "mde_cuped": mde_rel(cuped(y, x)),
           "mde_chosen": mde_rel(cuped(winsorize(y, Q), winsorize(x, Q))),
           "mde_purchase": mde_rel(b), "mde_purchase_cuped": mde_rel(cuped(b, xb)),
           "mde_chosen_14": mde_rel(cuped(winsorize(g.rev_14.to_numpy(float), Q), winsorize(x, Q)))}
    if g.rev_56.notna().all():
        row["mde_chosen_56"] = mde_rel(cuped(winsorize(g.rev_56.to_numpy(float), Q), winsorize(x, Q)))

    masks = split_masks(rng, len(y), AA_REPS)
    Zraw = z_stats(cum, masks)
    Zch = z_stats(chosen_paths(looks, x), masks)
    row.update({"aa_raw_fixed": np.mean(np.abs(Zraw[:, -1]) > Z_ALPHA),
                "aa_raw_daily_peek": np.mean((np.abs(Zraw) > Z_ALPHA).any(1)),
                "aa_raw_weekly_peek": np.mean((np.abs(Zraw[:, WEEKLY_LOOKS - 1]) > Z_ALPHA).any(1)),
                "aa_chosen_fixed": np.mean(np.abs(Zch[:, -1]) > Z_ALPHA),
                "aa_chosen_weekly_peek": np.mean((np.abs(Zch) > Z_ALPHA).any(1)),
                "aa_chosen_obf": first_crossing(Zch, OBF)[0].mean()})
    extra = {"aa_paths": Zraw[:60].round(3).tolist()} if keep_paths else {}

    masks = split_masks(rng, len(y), POWER_REPS)
    for d in LIFTS:
        hits = {k: 0 for k in ("raw", "cuped", "chosen_fixed", "chosen_obf", "purchase", "purchase_cuped")}
        stop, lift_cuped, lift_capped, at_stop = [], [], [], []
        for t in masks:
            yi = y * (1 + d * t)
            v = cuped(yi, x)
            hits["raw"] += abs(welch(yi[~t], yi[t])[0]) > Z_ALPHA
            hits["cuped"] += abs(welch(v[~t], v[t])[0]) > Z_ALPHA
            lift_cuped.append((v[t].mean() - v[~t].mean()) / yi[~t].mean())
            Zp = z_stats(chosen_paths(looks * (1 + d * t)[:, None], x), t[None, :])[0]
            hits["chosen_fixed"] += abs(Zp[-1]) > Z_ALPHA
            rej, k = first_crossing(Zp[None, :], OBF)
            hits["chosen_obf"] += rej[0]
            stop.append(WEEKLY_LOOKS[k[0]])
            ys = cum[:, WEEKLY_LOOKS[k[0]] - 1] * (1 + d * t)  # what the readout would report at the stopping look
            vs = cuped(ys, x)
            at_stop.append((WEEKLY_LOOKS[k[0]], bool(rej[0]), (vs[t].mean() - vs[~t].mean()) / ys[~t].mean()))
            w = winsorize(yi, Q)
            lift_capped.append((w[t].mean() - w[~t].mean()) / w[~t].mean())
            p = b[t].mean()
            bi = np.where(t & (b == 0) & (rng.random(len(b)) < d * p / (1 - p)), 1.0, b)
            hits["purchase"] += abs(welch(bi[~t], bi[t])[0]) > Z_ALPHA
            vb = cuped(bi, xb)
            hits["purchase_cuped"] += abs(welch(vb[~t], vb[t])[0]) > Z_ALPHA
        for k, h in hits.items():
            row[f"power_{k}_{d}"] = h / POWER_REPS
        row[f"stop_day_chosen_obf_{d}"] = float(np.mean(stop))
        row[f"lift_recovered_cuped_{d}"] = float(np.mean(lift_cuped)) / d
        row[f"lift_recovered_capped_{d}"] = float(np.mean(lift_capped)) / d
        a = np.array(at_stop, float)
        row[f"estimate_if_significant_{d}"] = float(a[a[:, 1] == 1, 2].mean()) if a[:, 1].any() else None
        for day in WEEKLY_LOOKS:
            sel = (a[:, 1] == 1) & (a[:, 0] == day)
            row[f"n_stopped_day{day}_{d}"] = int(sel.sum())
            row[f"sum_estimate_stopped_day{day}_{d}"] = float(a[sel, 2].sum())
    return row, extra


def lift_at_80(curve):
    """Smallest injected lift with 80% power, by linear interpolation of the pooled power curve."""
    xs, ps = np.array(LIFTS), np.array(curve)
    if ps[-1] < 0.8:
        return None
    i = int(np.argmax(ps >= 0.8))
    return float(xs[0] if i == 0 else xs[i - 1] + (0.8 - ps[i - 1]) * (xs[i] - xs[i - 1]) / (ps[i] - ps[i - 1]))


def readout(g, cum, counts, t, lift, label):
    """A test readout of the kind a product analyst would post, for one split of one start."""
    x = g.pre_rev_182.to_numpy(float)
    looks = cum[:, WEEKLY_LOOKS - 1] * (1 + lift * t)[:, None]
    Z = z_stats(chosen_paths(looks, x), t[None, :])[0]
    rej, k = first_crossing(Z[None, :], OBF)
    day = int(WEEKLY_LOOKS[k[0]])  # everything below is read at the stopping look
    y = cum[:, day - 1] * (1 + lift * t)
    srm_p = stats.chisquare([t.sum(), (~t).sum()]).pvalue
    v = cuped(y, x)
    z_un, se = welch(v[~t], v[t])
    base = y[~t].mean()
    diff = v[t].mean() - v[~t].mean()
    orders, canc = counts
    b = (orders[:, :day].sum(1) > 0).astype(float)
    zb, seb = welch(b[~t], b[t])
    c = canc[:, :day].sum(1)
    zc, sec = welch(c[~t], c[t])
    lines = [f"### {label}", "",
             f"Start {g.start_date.iloc[0].date()}, {len(g):,} eligible customers: {t.sum():,} treatment / {(~t).sum():,} control "
             f"(sample-ratio check p = {srm_p:.2f}).", "",
             "| Look (day) | z (capped revenue, CUPED) | O'Brien–Fleming boundary | Stop? |", "|---|---|---|---|"]
    for j, look in enumerate(WEEKLY_LOOKS):
        stop_here = rej[0] and j == k[0]
        lines.append(f"| {look} | {Z[j]:+.2f} | ±{OBF[j]:.2f} | {'**yes**' if stop_here else 'no'} |")
        if stop_here:
            break
    verdict = (f"Stopped at day {day}: significant." if rej[0]
               else "Ran to day 28 without crossing a boundary: no detectable effect.")
    lines += ["", f"- **Decision:** {verdict}",
              f"- **Revenue per customer to day {day} (uncapped, CUPED):** {diff / base:+.1%} "
              f"(95% CI {(diff - Z_ALPHA * se) / base:+.1%} to {(diff + Z_ALPHA * se) / base:+.1%}); control mean £{base:,.0f}",
              f"- **Purchase rate (secondary):** {b[t].mean():.1%} vs {b[~t].mean():.1%} "
              f"(difference {b[t].mean() - b[~t].mean():+.1%}, 95% CI ±{Z_ALPHA * seb:.1%})"
              + (" — nominally significant although nothing changed: only the pre-registered decision metric decides"
                 if lift == 0 and abs(zb) > Z_ALPHA else ""),
              f"- **Guardrail, cancelled revenue per customer:** £{c[t].mean():,.2f} vs £{c[~t].mean():,.2f} (z = {zc:+.2f})", ""]
    return lines, {"label": label, "start": str(g.start_date.iloc[0].date()), "lift_injected": lift, "z_looks": Z.round(3).tolist(),
                   "stopped": bool(rej[0]), "stop_day": day, "srm_p": float(srm_p),
                   "lift_estimate": float(diff / base), "ci": [float((diff - Z_ALPHA * se) / base), float((diff + Z_ALPHA * se) / base)],
                   "n_t": int(t.sum()), "n_c": int((~t).sum()), "control_mean": float(base),
                   "purchase_t": float(b[t].mean()), "purchase_c": float(b[~t].mean()), "purchase_ci_half": float(Z_ALPHA * seb), "purchase_z": float(zb),
                   "guardrail_t": float(c[t].mean()), "guardrail_c": float(c[~t].mean()), "guardrail_z": float(zc)}


def main():
    con = connect()
    panel = load_panel(con, frozen=True)
    assert panel.is_frozen.all()
    daily = load_daily(con, panel)
    groups = list(panel.groupby("start_date"))
    example = len(groups) // 2
    rows, paths = [], None
    for i, (s, g) in enumerate(groups):
        r, extra = one_start(g, daily[s].cumsum(1), keep_paths=(i == example))
        rows.append(r)
        paths = extra.get("aa_paths", paths)

    pooled = {k: float(np.mean([r[k] for r in rows])) for k in rows[0] if k.startswith(("aa_", "power_", "stop_", "lift_"))}
    # size reported by tests that came out significant, pooled over all splits (not a median of start medians)
    exaggeration = {}
    for d in LIFTS:
        by_day = {}
        for day in WEEKLY_LOOKS:
            n = sum(r[f"n_stopped_day{day}_{d}"] for r in rows)
            by_day[int(day)] = {"n": n, "mean_estimate": (sum(r[f"sum_estimate_stopped_day{day}_{d}"] for r in rows) / n) if n else None}
        n_all = sum(v["n"] for v in by_day.values())
        mean_all = sum((v["mean_estimate"] or 0) * v["n"] for v in by_day.values()) / n_all if n_all else None
        exaggeration[d] = {"significant": n_all, "mean_estimate_when_significant": mean_all, "by_stop_day": by_day}
    med = {k: float(np.median([r[k] for r in rows if k in r])) for k in rows[0]
           if not k.startswith(("start", "aa_", "power_", "stop_", "lift_", "estimate_", "n_stopped", "sum_estimate"))}
    curves = {m: [pooled[f"power_{m}_{d}"] for d in LIFTS] for m in ("raw", "cuped", "chosen_fixed", "chosen_obf", "purchase", "purchase_cuped")}
    lift80 = {m: lift_at_80(c) for m, c in curves.items()}
    by_month = {}
    for r in rows:
        by_month.setdefault(r["start"][:7], []).append(r)
    months = {m: {k: float(np.median([r[k] for r in v])) for k in ("eligible", "purchase_rate_28", "mean_rev_28", "mde_raw", "mde_chosen", "mde_purchase")}
              for m, v in by_month.items()}

    s, g = groups[example]
    cum = daily[s].cumsum(1)
    counts = load_daily_counts(con, g)
    assert np.allclose(counts[0].sum(1) > 0, g.purchased_28.to_numpy())
    lines = ["# Example readouts (frozen 2011 data)", "",
             "Both readouts use real customers of one 2011 start. **The first is an A/A split (no change at all). "
             "In the second, revenue of the treated half was multiplied by 1.30 on purpose to show what a real 30% lift looks like.** "
             "No real experiment exists in this data.", ""]
    outs = []
    for label, lift in (("A/A split — nothing changed", 0.0), ("Injected +30% revenue lift (labelled simulation)", 0.3)):
        t = rng.random(len(g)) < 0.5  # coin-flip assignment, so the sample-ratio check has something to check
        l, o = readout(g, cum, counts, t, lift, label)
        lines += l
        outs.append(o)
    Path("reports/readout_example.md").write_text("\n".join(lines) + "\n")

    out = Path("results.json")
    res = json.loads(out.read_text())
    res["frozen"] = {"chosen": CHOSEN, "obf_bounds": OBF.round(3).tolist(), "starts": len(rows), "first": rows[0]["start"],
                     "last": rows[-1]["start"], "aa_splits": AA_REPS * len(rows), "power_splits_per_lift": POWER_REPS * len(rows),
                     "lifts": LIFTS, "median": med, "pooled": pooled, "estimate_when_significant": exaggeration, "power_curves": curves, "lift_at_80_power": lift80,
                     "by_month": months, "example_start": str(s.date()), "aa_paths_example": paths, "readouts": outs, "per_start": rows}
    out.write_text(json.dumps(res, indent=2, default=float))

    print(f"{len(rows)} frozen starts {rows[0]['start']} .. {rows[-1]['start']}")
    for k, v in med.items():
        print(f"  {k:22s} {v:.4f}")
    for k, v in pooled.items():
        if k.startswith("aa_"):
            print(f"  {k:22s} {v:.4f}")
    for m, c in curves.items():
        print(f"  power {m:15s} " + " ".join(f"{p:.2f}" for p in c) + f"   80% at {lift80[m]}")
    print("  stop day chosen_obf", [round(pooled[f"stop_day_chosen_obf_{d}"], 1) for d in LIFTS])
    for d, e in exaggeration.items():
        print(f"  true lift {d:.0%}: significant {e['significant']}, mean reported {e['mean_estimate_when_significant']}",
              {k: (v['n'], None if v['mean_estimate'] is None else round(v['mean_estimate'], 3)) for k, v in e['by_stop_day'].items()})
    print("  lift recovered cuped", [round(pooled[f"lift_recovered_cuped_{d}"], 3) for d in LIFTS],
          "capped", [round(pooled[f"lift_recovered_capped_{d}"], 3) for d in LIFTS])
    for m, v in months.items():
        print("  ", m, {k: round(x, 3) for k, x in v.items()})
    print("\n".join(lines))


if __name__ == "__main__":
    main()
