"""Off-policy estimators: guess a new system's click rate from another system's logs.

Notation, one entry per logged impression:
    reward   1 if the shown item was clicked, else 0
    pscore   chance the logging system picked the shown item in that slot
    pi_e     chance the new system would have picked that same item in that slot
For doubly robust:
    q_logged   predicted click chance for the shown item
    q_policy   predicted click rate of the new system's choice in that slot,
               that is the sum over items of pi_e(item) * q(item)
"""

from __future__ import annotations

import numpy as np


def _arrays(*xs):
    out = [np.asarray(x, dtype=float) for x in xs]
    n = len(out[0])
    if any(len(x) != n for x in out):
        raise ValueError("all inputs must have the same length")
    if n == 0:
        raise ValueError("inputs are empty")
    return out


def weights(pscore, pi_e):
    """Importance weight: how much more (or less) often the new system picks this item."""
    pscore, pi_e = _arrays(pscore, pi_e)
    if np.any(pscore <= 0):
        raise ValueError("pscore must be positive")
    return pi_e / pscore


def ips(reward, pscore, pi_e):
    """Inverse propensity scoring: reweight logged clicks by the importance weight."""
    reward, = _arrays(reward)
    return float(np.mean(weights(pscore, pi_e) * reward))


def snips(reward, pscore, pi_e):
    """Self-normalised IPS: divide by the mean weight, trading a little bias for much less noise."""
    reward, = _arrays(reward)
    w = weights(pscore, pi_e)
    return float(np.sum(w * reward) / np.sum(w))


def direct_method(q_policy):
    """Trust the click model completely: average its prediction for the new system's choices."""
    q_policy, = _arrays(q_policy)
    return float(np.mean(q_policy))


def doubly_robust(reward, pscore, pi_e, q_logged, q_policy):
    """Click model prediction plus an IPS correction of its mistakes.

    Unbiased if either the logged chances or the click model are right.
    """
    reward, q_logged, q_policy = _arrays(reward, q_logged, q_policy)
    w = weights(pscore, pi_e)
    return float(np.mean(q_policy + w * (reward - q_logged)))


def switch_dr(reward, pscore, pi_e, q_logged, q_policy, tau: float):
    """Doubly robust, but rows with weights above tau fall back to the click model alone."""
    reward, q_logged, q_policy = _arrays(reward, q_logged, q_policy)
    w = weights(pscore, pi_e)
    keep = w <= tau
    return float(np.mean(q_policy + keep * w * (reward - q_logged)))


def bootstrap_ci(fn, arrays: dict, n_boot: int = 1000, alpha: float = 0.05, seed: int = 0):
    """Percentile bootstrap interval for any estimator above.

    `arrays` maps the estimator's argument names to equal-length arrays; rows are resampled together.
    Returns (estimate, low, high).
    """
    arrays = {k: np.asarray(v) for k, v in arrays.items()}
    n = len(next(iter(arrays.values())))
    rng = np.random.default_rng(seed)
    est = fn(**arrays)
    stats = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        stats[b] = fn(**{k: v[idx] for k, v in arrays.items()})
    lo, hi = np.quantile(stats, [alpha / 2, 1 - alpha / 2])
    return float(est), float(lo), float(hi)


def relative_error(estimate: float, truth: float) -> float:
    """|estimate - truth| / truth, the score used to compare estimators."""
    return abs(estimate - truth) / truth
