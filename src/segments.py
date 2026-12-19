"""Step 5: who does BTS help? Group users by behaviour, then measure the effect in each group.

Users are known only by hashed features, so a "user" here is a user type. Each type gets a profile:
how active it is (past clicks on any item), how much of its past clicking went to each item
category, and whether it is the 'unknown' type. K-means groups the profiles, weighted by traffic.
Because assignment was random, the lift inside each group is a real causal effect.

Run: python -m src.segments  ->  reports/segments.md, reports/figures/segments.png
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from src.db import FIGURES, REPORTS, ROOT, connect, table
from src.ope import item_table, n_items

CAMPAIGN = "all"  # the broadest campaign; the method is the same for the others
Z = stats.norm.ppf(0.975)


def profiles(con, campaign: str) -> pd.DataFrame:
    """One row per user type: its four user fields (one-hot), how active it is, and its traffic."""
    k = n_items(con, campaign)
    pairs = json.loads((ROOT / "data" / "processed" / "user_type_map.json").read_text())[campaign]
    unknown_vals = {f"user_feature_{i}": {pairs["random"].split("|")[i], pairs["bts"].split("|")[i]}
                    for i in range(4)}
    any_aff = " OR ".join(f'coalesce("user-item_affinity_{j}", 0) > 0' for j in range(k))
    tot_aff = " + ".join(f'coalesce("user-item_affinity_{j}", 0)' for j in range(k))
    df = con.execute(f"""
        SELECT user_type, any_value(user_feature_0) AS user_feature_0, any_value(user_feature_1) AS user_feature_1,
               any_value(user_feature_2) AS user_feature_2, any_value(user_feature_3) AS user_feature_3,
               count(*) AS n,
               count(*) FILTER (WHERE policy = 'bts') AS n_bts, sum(click) FILTER (WHERE policy = 'bts') AS k_bts,
               count(*) FILTER (WHERE policy = 'random') AS n_rnd, sum(click) FILTER (WHERE policy = 'random') AS k_rnd,
               avg(CASE WHEN {any_aff} THEN 1.0 ELSE 0 END) AS has_history,
               avg({tot_aff}) AS past_clicks
        FROM logs WHERE campaign = '{campaign}' GROUP BY user_type
    """).df()
    for f, vals in unknown_vals.items():
        df.loc[df[f].isin(vals), f] = "unknown"
    # Short readable codes for the hashed values: field letter plus rank by traffic
    for i, f in enumerate(["user_feature_0", "user_feature_1", "user_feature_2", "user_feature_3"]):
        order = df.groupby(f).n.sum().sort_values(ascending=False).index
        codes = {v: ("unknown" if v == "unknown" else f"{'ABCD'[i]}{r + 1}") for r, v in enumerate(order)}
        df[f] = df[f].map(codes)
    onehot = pd.get_dummies(df[["user_feature_0", "user_feature_1", "user_feature_2", "user_feature_3"]],
                            prefix_sep="=").astype(float)
    onehot["history"] = df.has_history
    onehot["activity"] = np.log1p(df.past_clicks * 100)
    return pd.concat([df, onehot.add_prefix("x:")], axis=1)


def choose_k(X, w, ks=range(3, 8)):
    rows = []
    for k in ks:
        km = KMeans(k, n_init=20, random_state=0).fit(X, sample_weight=w)
        rows.append({"groups": k, "silhouette": silhouette_score(X, km.labels_, random_state=0)})
    t = pd.DataFrame(rows)
    return int(t.loc[t.silhouette.idxmax(), "groups"]), t


def name_group(g: pd.DataFrame) -> str:
    """Describe a group by its most common value of each field, and how much history it has."""
    if (g.user_feature_0 == "unknown").mean() > 0.5:
        return "Unknown users"
    parts = []
    for f in ["user_feature_0", "user_feature_1", "user_feature_2", "user_feature_3"]:
        top = g.groupby(f).n.sum().sort_values(ascending=False)
        if top.iloc[0] / top.sum() >= 0.6:
            parts.append(top.index[0])
    hist = np.average(g.has_history, weights=g.n)
    parts.append("with history" if hist >= 0.5 else "new" if hist < 0.15 else "some history")
    return " ".join(parts)


def main() -> None:
    con = connect()
    p = profiles(con, CAMPAIGN)
    feat_cols = [c for c in p.columns if c.startswith("x:")]
    X = p[feat_cols].to_numpy()
    k, kt = choose_k(X, p.n)
    km = KMeans(k, n_init=20, random_state=0).fit(X, sample_weight=p.n)
    p["group"] = km.labels_
    names = {g: name_group(d) for g, d in p.groupby("group")}
    # Keep names unique
    seen = {}
    for g, nme in list(names.items()):
        seen[nme] = seen.get(nme, 0) + 1
        if seen[nme] > 1:
            names[g] = f"{nme} ({seen[nme]})"
    p["group_name"] = p.group.map(names)

    rows = []
    for g, d in p.groupby("group_name"):
        nb, kb, nr, kr = d.n_bts.sum(), d.k_bts.sum(), d.n_rnd.sum(), d.k_rnd.sum()
        cb, cr = kb / nb, kr / nr
        infl = (d.k_bts - cb * d.n_bts) / nb - (d.k_rnd - cr * d.n_rnd) / nr
        m = len(d)
        se = np.sqrt(m / (m - 1) * np.sum(infl**2)) if m > 1 else np.sqrt(cb * (1 - cb) / nb + cr * (1 - cr) / nr)
        diff = cb - cr
        rows.append({"group": g, "user_types": m, "traffic_share": d.n.sum() / p.n.sum(),
                     "random_ctr": cr, "bts_ctr": cb, "lift": diff / cr,
                     "lift_low": (diff - Z * se) / cr, "lift_high": (diff + Z * se) / cr})
    seg = pd.DataFrame(rows).sort_values("traffic_share", ascending=False)

    # Is the effect really different across groups? A chi-square test on the group lifts.
    lifts = seg.lift.to_numpy()
    ses = (seg.lift_high - seg.lift_low).to_numpy() / (2 * Z)
    wts = 1 / ses**2
    pooled = np.sum(wts * lifts) / wts.sum()
    q = np.sum(wts * (lifts - pooled) ** 2)
    p_het = stats.chi2.sf(q, len(seg) - 1)

    out = ["# Who does BTS help?", "",
           f"Campaign: {CAMPAIGN}. Each user type has four hashed fields (5, 7, 12 and 11 possible values, shown here "
           "as codes like A1 or C3, ranked by traffic) and a click history. Past clicks are rare, so the fields do most "
           "of the grouping. K-means on the one-hot fields and history grouped "
           f"{len(p)} user types into {k} groups, the number with the best silhouette score.", "",
           table(kt, "{:.3f}"), "",
           "Because each impression went to BTS or Random at random, the lift inside each group is a real "
           "causal effect, not a correlation. Intervals group impressions by user type.", "",
           table(seg, "{:.4f}"), "",
           f"Do the groups really differ? A test of equal lifts gives p = {p_het:.3g}. "
           + ("The effect clearly differs between groups." if p_het < 0.05 else
              "The differences are within noise, so BTS helps every group about equally."), ""]

    con.register("groups", p[["user_type", "group_name"]])
    daily = con.execute(f"""
        SELECT g.group_name AS grp, CAST(l.timestamp AS DATE) AS d,
               avg(click) FILTER (WHERE policy = 'bts') / avg(click) FILTER (WHERE policy = 'random') - 1 AS lift
        FROM logs l JOIN groups g ON l.user_type = g.user_type
        WHERE l.campaign = '{CAMPAIGN}' GROUP BY ALL
    """).df().pivot(index="d", columns="grp", values="lift").reset_index()
    daily["d"] = daily["d"].astype(str)
    worst = seg.iloc[seg.lift.argmin()]
    neg_days = int((daily[worst.group] < 0).sum())
    out += ["## Does it hold every day?", "",
            "Lift by day, so one odd day can't drive the result:", "",
            table(daily.rename(columns={"d": "day"}), "{:+.0%}"), "",
            f"For **{worst.group}** ({worst.traffic_share:.0%} of traffic), BTS lowered clicks on {neg_days} of "
            f"{len(daily)} days. BTS ignores who the user is: it shows every visitor the items that are "
            "clicked most overall, which suit most users and not this group. A system that uses the "
            "user's fields could fix this; step 4 tries.", ""]

    fig, ax = plt.subplots(figsize=(8, 0.6 * len(seg) + 1.4))
    y = np.arange(len(seg))[::-1]
    ax.errorbar(seg.lift, y, xerr=[seg.lift - seg.lift_low, seg.lift_high - seg.lift], fmt="o",
                color="#2a6fdb", ecolor="#2a6fdb", capsize=0, lw=2, ms=7)
    ax.axvline(0, color="#555", lw=1)
    ax.axvline(pooled, color="#c0392b", lw=1, ls="--")
    ax.set_yticks(y, [f"{g} ({s:.0%} of traffic)" for g, s in zip(seg.group, seg.traffic_share)])
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xlabel("BTS's lift in clicks over Random")
    ax.set_title("BTS's lift by user group, with 95% intervals", loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIGURES / "segments.png", dpi=150)
    out += ["![Lift by group](figures/segments.png)", ""]

    (ROOT / "models").mkdir(exist_ok=True)
    p[["user_type", "group_name"]].to_csv(ROOT / "models" / "user_groups.csv", index=False)
    seg.to_csv(REPORTS / "segments.csv", index=False)
    (REPORTS / "segments.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
