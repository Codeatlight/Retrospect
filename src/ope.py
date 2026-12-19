"""Step 3: replay the past. Estimate BTS's click rate using only Random's logs.

How BTS is described: its share of impressions for each item, in each slot, in each hour.
That uses BTS's choices only, never its clicks, so comparing with its real click rate is fair.

Run: python -m src.ope            -> days 1-4 (development), reports/ope_dev.md
     python -m src.final_test     -> days 5-7, once (see that file)
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass

import lightgbm as lgb
import numpy as np
import pandas as pd

from src.db import CAMPAIGNS, REPORTS, ROOT, SPLIT_DAY, connect, table

PERIODS = {
    "dev": ("2019-11-24", SPLIT_DAY),
    "final": (SPLIT_DAY, "2019-12-01"),
}
N_BOOT = 2000
SWITCH_TAUS = (2, 5, 10, 20, 50)
LGB_PARAMS = dict(objective="binary", learning_rate=0.05, num_leaves=31, min_data_in_leaf=200,
                  feature_fraction=0.9, bagging_fraction=0.8, bagging_freq=1, lambda_l2=10.0,
                  verbose=-1, seed=0)
LGB_ROUNDS = 300


@dataclass
class Replay:
    """Everything needed to score estimators for one campaign and period, kept per row."""
    campaign: str
    period: str
    hour: np.ndarray       # hour index, for the block bootstrap
    reward: np.ndarray
    pscore: np.ndarray
    pi_e: np.ndarray
    q_logged: np.ndarray
    q_policy: np.ndarray
    truth_hour: pd.DataFrame  # BTS clicks and impressions per hour
    naive: float              # Random's own click rate: the guess if you ignore the policy change


def period_filter(period: str, alias: str = "") -> str:
    lo, hi = PERIODS[period]
    a = f"{alias}." if alias else ""
    return f"{a}timestamp >= TIMESTAMPTZ '{lo}' AND {a}timestamp < TIMESTAMPTZ '{hi}'"


def n_items(con, campaign: str) -> int:
    return con.execute(f"SELECT count(DISTINCT item_id) FROM logs WHERE campaign = '{campaign}'").fetchone()[0]


def target_policy(con, campaign: str, period: str, logging: str = "bts") -> pd.DataFrame:
    """The target system's share of impressions per (hour, slot, item); zero where it never showed an item."""
    return con.execute(f"""
        WITH c AS (
            SELECT date_trunc('hour', timestamp) AS hour, position, item_id, count(*) AS n
            FROM logs WHERE campaign = '{campaign}' AND policy = '{logging}' AND {period_filter(period)}
            GROUP BY ALL
        )
        SELECT hour, position, item_id, n / sum(n) OVER (PARTITION BY hour, position) AS pi
        FROM c
    """).df()


def load_random(con, campaign: str, period: str) -> pd.DataFrame:
    k = n_items(con, campaign)
    aff = ", ".join(f'coalesce("user-item_affinity_{j}", 0)' for j in range(k))
    return con.execute(f"""
        SELECT date_trunc('hour', timestamp) AS hour, position, item_id, click, propensity_score,
               user_type, [{aff}] AS affinity
        FROM logs WHERE campaign = '{campaign}' AND policy = 'random' AND {period_filter(period)}
        ORDER BY timestamp
    """).df()


def item_table(con, campaign: str) -> pd.DataFrame:
    items = pd.read_csv(ROOT / "data" / "processed" / "items" / f"{campaign}.csv", index_col=0)
    for c in ("item_feature_1", "item_feature_2", "item_feature_3"):
        items[c] = items[c].astype("category").cat.codes
    return items.set_index("item_id").sort_index()


def features(item_id, position, user_code, affinity_shown, items: pd.DataFrame) -> pd.DataFrame:
    it = items.loc[item_id]
    return pd.DataFrame({
        "item_id": np.asarray(item_id, dtype=np.int32),
        "position": np.asarray(position, dtype=np.int8),
        "user_type": np.asarray(user_code, dtype=np.int32),
        "affinity": np.asarray(affinity_shown, dtype=np.float32),
        "item_feature_0": it["item_feature_0"].to_numpy(np.float32),
        "item_feature_1": it["item_feature_1"].to_numpy(np.int32),
        "item_feature_2": it["item_feature_2"].to_numpy(np.int32),
        "item_feature_3": it["item_feature_3"].to_numpy(np.int32),
    })


CATS = ["item_id", "user_type", "item_feature_1", "item_feature_2", "item_feature_3"]


def click_model_crossfit(df: pd.DataFrame, items: pd.DataFrame, pi_lookup, k: int, folds: int = 2):
    """Fit a click model on Random's logs with cross-fitting, so no row is scored by a model that saw it.

    Returns q_logged (prediction for the shown item) and q_policy (prediction averaged over the
    target system's choices in that row's hour and slot).
    """
    user_code = df.user_type.astype("category").cat.codes.to_numpy()
    aff = np.vstack(df.affinity.to_numpy()).astype(np.float32)
    n = len(df)
    rows = np.arange(n)
    shown_aff = aff[rows, df.item_id.to_numpy()]
    X = features(df.item_id.to_numpy(), df.position.to_numpy(), user_code, shown_aff, items)
    y = df.click.to_numpy()
    fold = np.random.default_rng(0).integers(0, folds, n)
    q_logged = np.zeros(n)
    q_policy = np.zeros(n)
    pi = pi_lookup  # array [n_rows, k]: target system's chance of each item in this row's hour and slot
    for f in range(folds):
        tr, te = fold != f, fold == f
        model = lgb.train(LGB_PARAMS, lgb.Dataset(X[tr], y[tr], categorical_feature=CATS), LGB_ROUNDS)
        q_logged[te] = model.predict(X[te])
        idx = np.flatnonzero(te)
        for start in range(0, len(idx), 40_000):
            chunk = idx[start:start + 40_000]
            m = len(chunk)
            items_rep = np.tile(np.arange(k), m)
            row_rep = np.repeat(chunk, k)
            Xa = features(items_rep, df.position.to_numpy()[row_rep], user_code[row_rep],
                          aff[row_rep, items_rep], items)
            qa = model.predict(Xa).reshape(m, k)
            q_policy[chunk] = np.sum(qa * pi[chunk], axis=1)
    return q_logged, q_policy


def build(con, campaign: str, period: str) -> Replay:
    k = n_items(con, campaign)
    items = item_table(con, campaign)
    df = load_random(con, campaign, period)
    tp = target_policy(con, campaign, period)
    # Target chance for every row x item, from its hour and slot
    tp["key"] = tp.hour.astype("int64") // 10**9 * 10 + tp.position
    piv = tp.pivot_table(index="key", columns="item_id", values="pi", fill_value=0.0)
    piv = piv.reindex(columns=range(k), fill_value=0.0)
    keys = df.hour.astype("int64") // 10**9 * 10 + df.position
    pi_rows = piv.reindex(keys).fillna(0.0).to_numpy()
    pi_e = pi_rows[np.arange(len(df)), df.item_id.to_numpy()]

    q_logged, q_policy = click_model_crossfit(df, items, pi_rows, k)

    truth_hour = con.execute(f"""
        SELECT date_trunc('hour', timestamp) AS hour, sum(click) AS clicks, count(*) AS n
        FROM logs WHERE campaign = '{campaign}' AND policy = 'bts' AND {period_filter(period)}
        GROUP BY 1 ORDER BY 1
    """).df()
    hours = pd.Index(sorted(df.hour.unique()))
    return Replay(campaign, period, hours.get_indexer(df.hour), df.click.to_numpy(float),
                  df.propensity_score.to_numpy(), pi_e, q_logged, q_policy,
                  truth_hour, float(df.click.mean()))


def hourly_sums(r: Replay, tau: float) -> pd.DataFrame:
    """Per-hour sums from which every estimator (and its bootstrap) is a ratio."""
    w = r.pi_e / r.pscore
    keep = w <= tau
    d = pd.DataFrame({
        "h": r.hour, "n": 1.0, "r": r.reward, "w": w, "wr": w * r.reward,
        "dm": r.q_policy, "dr": r.q_policy + w * (r.reward - r.q_logged),
        "sw": r.q_policy + keep * w * (r.reward - r.q_logged),
    })
    return d.groupby("h").sum()


ESTIMATORS = {
    "Naive (Random's own rate)": lambda s: s.r.sum() / s.n.sum(),
    "IPS": lambda s: s.wr.sum() / s.n.sum(),
    "SNIPS": lambda s: s.wr.sum() / s.w.sum(),
    "Direct method": lambda s: s.dm.sum() / s.n.sum(),
    "Doubly robust": lambda s: s.dr.sum() / s.n.sum(),
    "Switch-DR": lambda s: s.sw.sum() / s.n.sum(),
}


def score(r: Replay, tau: float, n_boot: int = N_BOOT, seed: int = 0) -> pd.DataFrame:
    """Each estimator with a 95% interval from resampling whole hours, against BTS's real click rate."""
    s = hourly_sums(r, tau)
    th = r.truth_hour
    truth = th.clicks.sum() / th.n.sum()
    rng = np.random.default_rng(seed)
    H = len(s)
    idx = rng.integers(0, H, (n_boot, H))
    rows = []
    sv = {c: s[c].to_numpy() for c in s.columns}
    for name, fn in ESTIMATORS.items():
        est = fn(s)
        boots = np.array([fn(pd.DataFrame({c: v[i] for c, v in sv.items()})) for i in idx[: n_boot]])
        lo, hi = np.quantile(boots, [0.025, 0.975])
        rows.append({"estimator": name, "estimate": est, "low": lo, "high": hi,
                     "truth": truth, "error": (est - truth) / truth,
                     "covers_truth": bool(lo <= truth <= hi)})
    t_idx = rng.integers(0, len(th), (n_boot, len(th)))
    tb = th.clicks.to_numpy()[t_idx].sum(1) / th.n.to_numpy()[t_idx].sum(1)
    out = pd.DataFrame(rows)
    out.attrs["truth_ci"] = tuple(np.quantile(tb, [0.025, 0.975]))
    w = r.pi_e / r.pscore
    out.attrs["ess_share"] = float(w.sum() ** 2 / (w ** 2).sum() / len(w))
    out.attrs["max_weight"] = float(w.max())
    out.attrs["rows"] = len(w)
    return out


def save_hourly(r: Replay, tau: float) -> None:
    """Hour-by-hour sums for the app's replay, which rebuilds every running estimate from them."""
    s = hourly_sums(r, tau).reset_index()
    s["hour"] = s.h
    th = r.truth_hour.reset_index(drop=True)
    s["bts_clicks"], s["bts_n"] = th.clicks.to_numpy()[: len(s)], th.n.to_numpy()[: len(s)]
    s["hour_start"] = th.hour.astype(str).to_numpy()[: len(s)]
    out = ROOT / "models" / "hourly"
    out.mkdir(parents=True, exist_ok=True)
    s.drop(columns="h").to_csv(out / f"{r.period}_{r.campaign}.csv", index=False)


def choose_tau(r: Replay) -> tuple[float, pd.DataFrame]:
    """Pick Switch-DR's cutoff on development days by the estimated mean squared error.

    Uses only Random's logs: bias is measured against plain DR and variance by the bootstrap.
    BTS's real click rate is never used to choose it.
    """
    rows = []
    dr = ESTIMATORS["Doubly robust"](hourly_sums(r, np.inf))
    for tau in SWITCH_TAUS:
        s = hourly_sums(r, tau)
        sv = {c: s[c].to_numpy() for c in s.columns}
        rng = np.random.default_rng(1)
        idx = rng.integers(0, len(s), (300, len(s)))
        boots = np.array([ESTIMATORS["Switch-DR"](pd.DataFrame({c: v[i] for c, v in sv.items()})) for i in idx])
        est = ESTIMATORS["Switch-DR"](s)
        rows.append({"tau": tau, "estimate": est, "sd": boots.std(), "bias_vs_dr": est - dr,
                     "mse": boots.var() + (est - dr) ** 2})
    t = pd.DataFrame(rows)
    return float(t.loc[t.mse.idxmin(), "tau"]), t


def main() -> None:
    con = connect()
    out = ["# Replay the past: development days", "",
           "Days 1-4 only. Each estimator uses only Random's logs to guess BTS's click rate. "
           "The real BTS click rate in the same days is shown for comparison. Days 5-7 are kept for "
           "the [final test](final_test.md), scored once.", "",
           "BTS is described by its share of impressions for each item in each slot, hour by hour. "
           "Intervals come from resampling whole hours, which keeps the ups and downs within each hour together.", ""]
    taus = {}
    summary = []
    for c in CAMPAIGNS:
        t0 = time.time()
        r = build(con, c, "dev")
        tau, tt = choose_tau(r)
        taus[c] = tau
        res = score(r, tau)
        save_hourly(r, tau)
        lo, hi = res.attrs["truth_ci"]
        print(c, f"{time.time() - t0:.0f}s", flush=True)
        print(res.to_string(), flush=True)
        out += [f"## {c.capitalize()} campaign", "",
                f"{res.attrs['rows']:,} Random impressions. BTS's real click rate: **{res.truth[0]:.4%}** "
                f"(95% range {lo:.4%} to {hi:.4%}).", "",
                table(res.assign(error=res.error.map(lambda v: f"{v:+.1%}"))[
                    ["estimator", "estimate", "low", "high", "error", "covers_truth"]], "{:.5f}"), "",
                f"Effective sample size: {res.attrs['ess_share']:.0%} of rows. Largest weight: {res.attrs['max_weight']:.1f}. "
                f"Switch-DR cutoff chosen from Random's logs alone: {tau:g}.", "",
                "<details><summary>How the cutoff was chosen</summary>", "", table(tt, "{:.6f}"), "", "</details>", ""]
        summary.append(res.assign(campaign=c))
    (ROOT / "models").mkdir(exist_ok=True)
    (ROOT / "models" / "switch_tau.json").write_text(json.dumps(taus, indent=2))
    allres = pd.concat(summary)
    allres.to_csv(REPORTS / "ope_dev.csv", index=False)
    mean_err = allres.assign(abs_err=allres.error.abs()).groupby("estimator", sort=False).abs_err.mean()
    out += ["## Average error across campaigns", "",
            table(mean_err.reset_index().rename(columns={"abs_err": "mean absolute error"}), "{:.1%}"), ""]
    (REPORTS / "ope_dev.md").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
