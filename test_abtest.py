import numpy as np

from abtest import Z_ALPHA, cuped, first_crossing, mde_rel, obf_bounds, regress_out, split_masks, winsorize, z_stats

rng = np.random.default_rng(7)


def test_mde_gives_80_percent_power():
    n, mu, sd, reps = 2000, 100.0, 300.0, 4000
    lift = mde_rel(rng.normal(mu, sd, 200_000)) * np.sqrt(200_000 / n)
    a = rng.normal(mu, sd, (reps, n // 2))
    b = rng.normal(mu * (1 + lift), sd, (reps, n // 2))
    z = (b.mean(1) - a.mean(1)) / np.sqrt(a.var(1, ddof=1) / (n // 2) + b.var(1, ddof=1) / (n // 2))
    assert 0.77 < np.mean(np.abs(z) > Z_ALPHA) < 0.83


def test_cuped_with_unrelated_covariate_keeps_variance():
    y, x = rng.normal(size=100_000), rng.normal(size=100_000)
    assert abs(cuped(y, x).var() / y.var() - 1) < 0.01


def test_cuped_variance_drop_equals_rho_squared():
    x = rng.normal(size=100_000)
    y = 0.8 * x + rng.normal(scale=0.6, size=100_000)
    rho2 = np.corrcoef(y, x)[0, 1] ** 2
    assert abs(cuped(y, x).var() / y.var() - (1 - rho2)) < 0.005
    assert np.allclose(regress_out(y, x[:, None]), cuped(y, x))


def test_aa_split_rejects_about_five_percent():
    y = rng.normal(size=4000)
    z = z_stats(y, split_masks(rng, len(y), 4000))
    assert 0.04 < np.mean(np.abs(z) > Z_ALPHA) < 0.06


def test_obf_matches_published_four_look_boundary():
    b = obf_bounds(4)  # Jennison & Turnbull: 4.048, 2.862, 2.337, 2.024
    assert np.allclose(b, [4.048, 2.862, 2.337, 2.024], atol=0.02)


def test_first_crossing_and_winsorize():
    rej, stop = first_crossing(np.array([[0.0, 2.5], [3.0, 0.0], [0.0, 0.0]]), np.array([2.0, 2.0]))
    assert rej.tolist() == [True, True, False] and stop.tolist() == [1, 0, 1]
    assert winsorize(np.arange(101.0), 0.99).max() == 99.0
