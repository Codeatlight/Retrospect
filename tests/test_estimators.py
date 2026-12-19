import numpy as np
import pytest

from src import estimators as est


def simulate(n=200_000, seed=1):
    """A toy shop with 5 items: logs from a uniform system, and a new system that favours item 4."""
    rng = np.random.default_rng(seed)
    ctr = np.array([0.01, 0.02, 0.03, 0.04, 0.10])
    pi_b = np.full(5, 0.2)
    pi_new = np.array([0.05, 0.05, 0.1, 0.2, 0.6])
    a = rng.integers(0, 5, n)
    r = rng.random(n) < ctr[a]
    return dict(
        reward=r.astype(float),
        pscore=pi_b[a],
        pi_e=pi_new[a],
        q_logged=ctr[a],
        q_policy=np.full(n, pi_new @ ctr),
        truth=float(pi_new @ ctr),
    )


def test_ips_and_snips_recover_truth():
    d = simulate()
    for fn in (est.ips, est.snips):
        value = fn(d["reward"], d["pscore"], d["pi_e"])
        assert est.relative_error(value, d["truth"]) < 0.05


def test_dr_with_perfect_model_is_exact_in_expectation():
    d = simulate()
    value = est.doubly_robust(d["reward"], d["pscore"], d["pi_e"], d["q_logged"], d["q_policy"])
    assert est.relative_error(value, d["truth"]) < 0.03


def test_dr_survives_a_wrong_click_model():
    d = simulate()
    wrong = np.full_like(d["q_logged"], 0.5)
    value = est.doubly_robust(d["reward"], d["pscore"], d["pi_e"], wrong, np.full_like(wrong, 0.5))
    assert est.relative_error(value, d["truth"]) < 0.05


def test_same_policy_gives_plain_mean():
    d = simulate()
    value = est.ips(d["reward"], d["pscore"], d["pscore"])
    assert value == pytest.approx(d["reward"].mean())
    assert est.snips(d["reward"], d["pscore"], d["pscore"]) == pytest.approx(d["reward"].mean())


def test_switch_dr_limits():
    d = simulate()
    args = (d["reward"], d["pscore"], d["pi_e"], d["q_logged"], d["q_policy"])
    assert est.switch_dr(*args, tau=np.inf) == pytest.approx(est.doubly_robust(*args))
    assert est.switch_dr(*args, tau=0) == pytest.approx(est.direct_method(d["q_policy"]))


def test_bad_inputs():
    with pytest.raises(ValueError):
        est.ips([1, 0], [0.5, 0], [0.5, 0.5])
    with pytest.raises(ValueError):
        est.ips([1, 0], [0.5], [0.5, 0.5])


def test_bootstrap_interval_contains_estimate():
    d = simulate(n=20_000)
    value, lo, hi = est.bootstrap_ci(
        est.snips, {k: d[k] for k in ("reward", "pscore", "pi_e")}, n_boot=200
    )
    assert lo <= value <= hi
