"""Statistics and data access shared by design.py (development starts) and evaluate.py (frozen starts)."""
import os

import duckdb
import numpy as np
from scipy import stats

ALPHA, POWER = 0.05, 0.80
Z_ALPHA = stats.norm.ppf(1 - ALPHA / 2)        # 1.96
Z_MDE = Z_ALPHA + stats.norm.ppf(POWER)          # 2.80
DAYS = 28
WEEKLY_LOOKS = np.array([7, 14, 21, 28])


def connect(path=None):
    return duckdb.connect(path or os.environ.get("WAREHOUSE", "data/warehouse.duckdb"), read_only=True)


def load_panel(con, frozen):
    return con.execute("select * from experiment_panel where is_frozen = ? order by start_date, customer_id",
                       [frozen]).df()


def load_daily(con, panel):
    """{start: array [customers, 28]} of daily net revenue, rows in the same order as `panel`."""
    frozen = bool(panel.is_frozen.iloc[0])
    d = con.execute("""
        select p.start_date, p.customer_id, cast(cd.day - p.start_date as integer) as d, cd.net_revenue as r
        from experiment_panel p
        join customer_day cd on cd.customer_id = p.customer_id
         and cd.day >= p.start_date and cd.day < p.start_date + 28
        where p.is_frozen = ?""", [frozen]).df()
    out = {}
    for start, g in panel.groupby("start_date"):
        row = {c: i for i, c in enumerate(g.customer_id)}
        m = np.zeros((len(g), DAYS))
        dd = d[d.start_date == start]
        np.add.at(m, (dd.customer_id.map(row).to_numpy(), dd.d.to_numpy()), dd.r.to_numpy())
        out[start] = m
    return out


def load_daily_counts(con, g):
    """For one start: arrays [customers, 28] of daily orders and cancelled revenue (as a positive amount)."""
    d = con.execute("""
        select cd.customer_id, cast(cd.day - s as integer) as d, cd.orders, -cd.cancelled_revenue as c
        from customer_day cd, (select cast(? as date) as s)
        where cd.day >= s and cd.day < s + 28""", [g.start_date.iloc[0]]).df()
    row = {c: i for i, c in enumerate(g.customer_id)}
    d = d[d.customer_id.isin(row)]
    idx = (d.customer_id.map(row).to_numpy(), d.d.to_numpy())
    orders, canc = np.zeros((len(g), DAYS)), np.zeros((len(g), DAYS))
    np.add.at(orders, idx, d.orders.to_numpy())
    np.add.at(canc, idx, d.c.to_numpy())
    return orders, canc


def mde_rel(y):
    """Smallest relative lift a 50/50 split of these customers detects (two-sided 5%, 80% power)."""
    return Z_MDE * 2 * y.std(ddof=1) / np.sqrt(len(y)) / y.mean()


def cuped(y, x):
    """y minus theta*(x - mean x); y may be [n] or [n, k] (theta per column)."""
    y2 = y.reshape(len(y), -1)
    xc = x - x.mean()
    theta = (xc @ (y2 - y2.mean(0))) / (xc @ xc)
    return (y2 - np.outer(xc, theta)).reshape(y.shape)


def regress_out(y, X):
    """Multi-covariate CUPED: residual of y on X (with intercept) plus the mean of y."""
    A = np.column_stack([np.ones(len(y)), X])
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    return y - A @ beta + y.mean()


def winsorize(y, q):
    """Clip both tails at the pooled (1-q, q) quantiles; q=None leaves y unchanged."""
    if q is None:
        return y
    lo, hi = np.quantile(y, [1 - q, q])
    return np.clip(y, lo, hi)


def winsorize_cols(Y, q):
    """winsorize() column by column (one cap per look)."""
    if q is None:
        return Y
    lo, hi = np.quantile(Y, [1 - q, q], axis=0)
    return np.clip(Y, lo, hi)


def split_masks(rng, n, reps):
    """reps random 50/50 assignments of n customers, as a boolean [reps, n] matrix."""
    return np.argsort(rng.random((reps, n)), axis=1) < n // 2


def z_stats(Y, masks):
    """Welch z (treatment minus control) for every split. Y [n] or [n, k]; masks [R, n] -> [R] or [R, k]."""
    Y2 = Y.reshape(len(Y), -1)
    T = masks.astype(float)
    C = 1.0 - T
    nt, nc = T.sum(1)[:, None], C.sum(1)[:, None]
    mt, mc = (T @ Y2) / nt, (C @ Y2) / nc
    vt = ((T @ Y2**2) - nt * mt**2) / (nt - 1)
    vc = ((C @ Y2**2) - nc * mc**2) / (nc - 1)
    se = np.sqrt(vt / nt + vc / nc)
    z = np.divide(mt - mc, se, out=np.zeros_like(se), where=se > 0)  # no spread yet (day 1) -> no evidence
    return z.reshape((masks.shape[0],) + Y.shape[1:])


def obf_bounds(looks=4, alpha=ALPHA, sims=1_000_000, seed=0):
    """O'Brien-Fleming boundaries for equally spaced looks: c_k = C*sqrt(K/k), C set by simulating Brownian motion."""
    rng = np.random.default_rng(seed)
    k = np.arange(1, looks + 1)
    z = rng.standard_normal((sims, looks)).cumsum(1) / np.sqrt(k)
    shape = np.sqrt(looks / k)
    return np.quantile((np.abs(z) / shape).max(1), 1 - alpha) * shape


def first_crossing(Z, bounds):
    """Z [R, L] at the looks, bounds [L] -> (rejected [R], index of the stopping look [R])."""
    hit = np.abs(Z) > bounds
    rejected = hit.any(1)
    return rejected, np.where(rejected, hit.argmax(1), Z.shape[1] - 1)
