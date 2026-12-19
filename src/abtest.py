"""Step 2: the classic A/B test of Random against BTS, done carefully.

Run: python -m src.abtest  ->  reports/ab_test.md and figures
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from src.db import CAMPAIGNS, FIGURES, REPORTS, SPLIT_DAY, connect, table

Z = stats.norm.ppf(0.975)


def affinity_sum(con, campaign: str) -> str:
    cols = [c for c in con.execute(f"SELECT * FROM logs WHERE campaign = '{campaign}' LIMIT 0").df().columns
            if c.startswith("user-item_affinity_")]
    return " + ".join(f'coalesce("{c}", 0)' for c in cols)


def user_key() -> str:
    return "user_type"  # hashed user features, with the arm-specific 'unknown' spellings merged


def lift_table(con) -> pd.DataFrame:
    """Click-rate lift of BTS over Random, with a naive and a user-clustered interval."""
    rows = []
    for c in CAMPAIGNS:
        g = con.execute(f"""
            SELECT policy, {user_key()} AS user, count(*) AS n, sum(click) AS k
            FROM logs WHERE campaign = '{c}' GROUP BY ALL
        """).df()
        w = g.pivot_table(index="user", columns="policy", values=["n", "k"], aggfunc="sum", fill_value=0)
        nb, nr = w["n"]["bts"], w["n"]["random"]
        kb, kr = w["k"]["bts"], w["k"]["random"]
        cb, cr = kb.sum() / nb.sum(), kr.sum() / nr.sum()
        diff = cb - cr
        se_naive = np.sqrt(cb * (1 - cb) / nb.sum() + cr * (1 - cr) / nr.sum())
        # Cluster-robust: each user type's contribution to the difference, both arms together.
        # Impressions from the same type are not independent; grouping them gives an honest interval.
        infl = (kb - cb * nb) / nb.sum() - (kr - cr * nr) / nr.sum()
        m = len(infl)
        se_cl = np.sqrt(m / (m - 1) * np.sum(infl**2))
        rows.append({"campaign": c, "random_ctr": cr, "bts_ctr": cb, "lift": diff / cr,
                     "lift_low_naive": (diff - Z * se_naive) / cr, "lift_high_naive": (diff + Z * se_naive) / cr,
                     "lift_low": (diff - Z * se_cl) / cr, "lift_high": (diff + Z * se_cl) / cr,
                     "p_value": 2 * stats.norm.sf(abs(diff / se_cl)), "user_types": m,
                     "se_ratio": se_cl / se_naive})
    return pd.DataFrame(rows)


def cuped(con) -> pd.DataFrame:
    """CUPED: subtract the part of each click explained by how active the user was before."""
    rows = []
    for c in CAMPAIGNS:
        d = con.execute(f"""
            SELECT policy, click::DOUBLE AS y, ({affinity_sum(con, c)})::DOUBLE AS x
            FROM logs WHERE campaign = '{c}'
        """).df()
        theta = np.cov(d.y, d.x)[0, 1] / np.var(d.x, ddof=1)
        d["y_adj"] = d.y - theta * (d.x - d.x.mean())

        def se(col):
            r, b = d[d.policy == "random"][col], d[d.policy == "bts"][col]
            return np.sqrt(r.var() / len(r) + b.var() / len(b)), b.mean() - r.mean()

        se0, diff0 = se("y")
        se1, diff1 = se("y_adj")
        rows.append({"campaign": c, "covariate": "user's past clicks (all days)",
                     "correlation": float(np.corrcoef(d.y, d.x)[0, 1]),
                     "lift_plain": diff0, "lift_cuped": diff1,
                     "se_plain": se0, "se_cuped": se1,
                     "variance_cut": 1 - (se1 / se0) ** 2})

        # A stronger covariate: the user type's click rate in days 1-4, used on days 5-7.
        d = con.execute(f"""
            WITH pre AS (
                SELECT {user_key()} AS user, avg(click) AS type_ctr, count(*) AS n
                FROM logs WHERE campaign = '{c}' AND timestamp < TIMESTAMPTZ '{SPLIT_DAY}' GROUP BY 1
            ),
            base AS (SELECT avg(click) AS g FROM logs WHERE campaign = '{c}' AND timestamp < TIMESTAMPTZ '{SPLIT_DAY}')
            SELECT l.policy, l.click::DOUBLE AS y,
                   -- shrink small types towards the overall rate so noise isn't mistaken for signal
                   coalesce((pre.type_ctr * pre.n + base.g * 200) / (pre.n + 200), base.g) AS x
            FROM logs l LEFT JOIN pre ON pre.user = l.user_type, base
            WHERE l.campaign = '{c}' AND l.timestamp >= TIMESTAMPTZ '{SPLIT_DAY}'
        """).df()
        theta = np.cov(d.y, d.x)[0, 1] / np.var(d.x, ddof=1)
        d["y_adj"] = d.y - theta * (d.x - d.x.mean())
        se0, diff0 = se("y")
        se1, diff1 = se("y_adj")
        rows.append({"campaign": c, "covariate": "user type's click rate (days 1-4, used on days 5-7)",
                     "correlation": float(np.corrcoef(d.y, d.x)[0, 1]),
                     "lift_plain": diff0, "lift_cuped": diff1,
                     "se_plain": se0, "se_cuped": se1,
                     "variance_cut": 1 - (se1 / se0) ** 2})
    return pd.DataFrame(rows)


def power(base: float, n_total: int, share_b: float = 0.5, alpha=0.05, pw=0.8) -> float:
    """Smallest relative lift a test of this size detects 80% of the time."""
    za, zb = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(pw)
    na, nb = n_total * (1 - share_b), n_total * share_b
    se = np.sqrt(base * (1 - base) * (1 / na + 1 / nb))
    return (za + zb) * se / base


def power_table(con) -> pd.DataFrame:
    rows = []
    for c in CAMPAIGNS:
        n, base = con.execute(f"""
            SELECT count(*), avg(click) FILTER (WHERE policy = 'random')
            FROM logs WHERE campaign = '{c}'
        """).fetchone()
        per_day = n / 7
        rows.append({"campaign": c, "random_ctr": base,
                     "mde_90_10_week": power(base, n, 0.9),
                     "mde_50_50_week": power(base, n, 0.5),
                     "mde_50_50_one_day": power(base, int(per_day), 0.5)})
    return pd.DataFrame(rows)


def peeking(con, sims: int = 4000, seed: int = 7) -> tuple[pd.DataFrame, np.ndarray]:
    """A/A tests with no real difference, checked every hour versus once at the end."""
    hourly = con.execute("""
        SELECT date_trunc('hour', timestamp) AS hour, count(*) AS n, avg(click) AS ctr
        FROM logs WHERE campaign = 'all' AND policy = 'random' GROUP BY 1 ORDER BY 1
    """).df()
    n_h = hourly.n.to_numpy()
    p = float((hourly.n * hourly.ctr).sum() / hourly.n.sum())
    rng = np.random.default_rng(seed)
    half = n_h // 2
    ka = rng.binomial(np.broadcast_to(half, (sims, len(half))), p).cumsum(1)
    kb = rng.binomial(np.broadcast_to(half, (sims, len(half))), p).cumsum(1)
    na = half.cumsum()
    pa, pb = ka / na, kb / na
    pooled = (ka + kb) / (2 * na)
    se = np.sqrt(pooled * (1 - pooled) * 2 / na)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.where(se > 0, (pb - pa) / se, 0)
    sig = np.abs(z) > Z
    every_hour = sig.any(1).mean()
    every_day = sig[:, 23::24].any(1).mean()
    once = sig[:, -1].mean()
    df = pd.DataFrame({"how often you look": ["once, at the end", "once a day", "every hour"],
                       "false win rate": [once, every_day, every_hour]})
    # Share of tests that have shown a false win by each hour
    return df, np.maximum.accumulate(sig, axis=1).mean(0)


def main() -> None:
    con = connect()
    out = ["# A/B test: Random against BTS", "",
           "ZOZOTOWN sent about 90% of traffic to BTS and 10% to Random, at random. "
           "This step compares them the classic way.", ""]

    lt = lift_table(con)
    out += ["## Lift", "",
            "Lift is BTS's click rate relative to Random's. The naive interval treats every impression "
            "as independent. The honest interval groups impressions by user type (both arms together), "
            "since the same kind of user sees many impressions and their clicks move together. "
            "`se_ratio` is how much wider the honest interval is.", "",
            table(lt[["campaign", "random_ctr", "bts_ctr", "lift", "lift_low_naive", "lift_high_naive",
                      "lift_low", "lift_high", "p_value", "se_ratio"]], "{:.4g}"), "",
            f"BTS wins clearly in every campaign: {lt.lift.min():.0%} to {lt.lift.max():.0%} more clicks. "
            f"The naive interval is too narrow by a factor of {lt.se_ratio.min():.1f} to {lt.se_ratio.max():.1f}, "
            "which would matter for a smaller effect.", ""]
    lt.to_csv(REPORTS / "ab_lift.csv", index=False)

    cp = cuped(con)
    out += ["## CUPED", "",
            "CUPED removes the part of each click explained by something known before the test, so the "
            "same data gives a narrower interval. Two covariates were tried: the user's past clicks, and "
            "the user type's click rate in days 1-4, applied to the days 5-7 comparison.", "",
            table(cp, "{:.4g}"), "",
            f"CUPED cuts variance by at most {cp.variance_cut.max():.1%} here. It only helps when something "
            "known in advance predicts the outcome, and a single click at a 0.4% rate is mostly luck "
            f"(correlations of {cp.correlation.min():.2f} to {cp.correlation.max():.2f}). "
            "It would do far more for a steady metric like spend per user.", "",
            "CUPED did earn its place in one way. Before the user types were fixed (see the "
            "[data checks](data_checks.md)), adjusting for user type moved the lift by about a third. "
            "A proper adjustment should barely move it, because random assignment balances users across "
            "arms. That shift is what exposed the encoding problem. After the fix, the lift moves by under 1%.", ""]

    pt = power_table(con)
    out += ["## Power", "",
            "The smallest lift each design would catch 80% of the time, at the 5% level. The real "
            "90/10 split wastes power: a 50/50 split finds lifts about 40% smaller in the same week.", "",
            table(pt, "{:.3g}"), ""]

    pk, curve = peeking(con)
    out += ["## Peeking", "",
            "Simulated A/A tests where both groups are identical, using the real hourly traffic and click rate. "
            "Any 'win' is false. Checking the p-value often and stopping at the first win inflates false wins.", "",
            table(pk, "{:.1%}"), ""]

    fig, ax = plt.subplots(figsize=(8, 3.4))
    hours = np.arange(1, len(curve) + 1)
    ax.plot(hours / 24, curve, color="#c0392b", lw=2, label="Stop at first p < 0.05, checking hourly")
    ax.axhline(0.05, color="#555", ls="--", lw=1, label="The 5% you signed up for")
    ax.set_xlabel("Days into the test")
    ax.set_ylabel("Share of A/A tests\nwith a false win")
    ax.set_title("Peeking turns a 5% false-win rate into much more", loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#ddd", lw=0.6)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGURES / "peeking.png", dpi=150)
    out += ["![Peeking](figures/peeking.png)", ""]

    (REPORTS / "ab_test.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
