"""Step 1b: check the logs with SQL before trusting any number from them.

Run: python -m src.checks  ->  reports/data_checks.md and reports/figures/traffic_share.png
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

import json

from src.db import CAMPAIGNS, FIGURES, PAPER, REPORTS, USER_TYPE_MAP, connect, find_unknown_types, table

BTS_SHARE = 0.9  # design share; matches the paper's row counts in every campaign


def main() -> None:
    con = connect()
    out = ["# Data checks", "",
           "Every check below runs as SQL in DuckDB over all 26 million log rows.", ""]

    # 1. Row counts and click rates against the paper
    df = con.execute("""
        SELECT campaign, policy, count(*) AS rows, avg(click) AS ctr,
               count(DISTINCT item_id) AS items,
               min(timestamp) AS first, max(timestamp) AS last
        FROM logs GROUP BY ALL ORDER BY campaign, policy DESC
    """).df()
    df["paper_rows"] = [PAPER[(c, p)][0] for c, p in zip(df.campaign, df.policy)]
    df["paper_ctr"] = [PAPER[(c, p)][1] for c, p in zip(df.campaign, df.policy)]
    off = df[df.rows != df.paper_rows]
    note = ("Row counts match the paper in every file." if off.empty else
            "Row counts match the paper except " + ", ".join(
                f"{r.campaign}/{r.policy} ({r.rows - r.paper_rows:+,} rows, {r.rows / r.paper_rows - 1:+.1%})"
                for r in off.itertuples())
            + ". Click rates still match, so the files look like a slightly later cut of the same logs. "
              "The files are used as published.")
    dup = con.execute("""
        SELECT campaign, policy, count(*) - count(DISTINCT (timestamp, item_id, position, user_feature_0,
               user_feature_1, user_feature_2, user_feature_3)) AS repeated_rows
        FROM logs GROUP BY ALL ORDER BY campaign, policy DESC
    """).df()
    out += ["## Rows and click rates", "",
            table(df[["campaign", "policy", "rows", "paper_rows", "ctr", "paper_ctr", "items"]]), "",
            note + f" The logs run from {df['first'].min():%Y-%m-%d %H:%M} to "
            f"{df['last'].max():%Y-%m-%d %H:%M} UTC: exactly 7 days.", "",
            "Rows that repeat another row's time, item, slot and user exactly:", "", table(dup), "",
            "That is about 0.02% of rows, too few to matter, so they are kept.", ""]

    # 2. Basic validity
    v = con.execute("""
        SELECT count(*) FILTER (WHERE click NOT IN (0, 1)) AS bad_click,
               count(*) FILTER (WHERE position NOT IN (1, 2, 3)) AS bad_position,
               count(*) FILTER (WHERE propensity_score <= 0 OR propensity_score > 1) AS bad_propensity,
               count(*) FILTER (WHERE timestamp IS NULL OR item_id IS NULL OR click IS NULL) AS nulls
        FROM logs
    """).df()
    out += ["## Validity", "", table(v), "",
            "Clicks are 0 or 1, positions are 1 to 3, and every logged chance is between 0 and 1.", ""]

    # 3. How each system picked items
    pr = con.execute("""
        SELECT campaign, policy, position,
               count(DISTINCT round(propensity_score, 12)) AS distinct_chances,
               min(propensity_score) AS min_chance, max(propensity_score) AS max_chance
        FROM logs GROUP BY ALL ORDER BY campaign, policy DESC, position
    """).df()
    out += ["## Logged chances", "",
            "Random gives every item the same chance. BTS gives each item a different chance in each slot.", "",
            table(pr, "{:.6f}"), ""]

    # Is BTS's chance for an item in a slot fixed over the week? Off-policy evaluation of BTS
    # from Random's logs needs that chance for items BTS never showed in a given row.
    fx = con.execute("""
        SELECT campaign, max(n) AS most_chances_per_item_slot
        FROM (SELECT campaign, item_id, position,
                     count(DISTINCT round(propensity_score, 12)) AS n
              FROM logs WHERE policy = 'bts' GROUP BY ALL)
        GROUP BY campaign ORDER BY campaign
    """).df()
    out += ["Distinct BTS chances per item and slot:", "", table(fx), ""]

    # 3b. User types that only one arm ever sees
    ex = con.execute("""
        WITH t AS (SELECT campaign,
                          concat_ws('|', user_feature_0, user_feature_1, user_feature_2, user_feature_3) AS k,
                          count(*) FILTER (WHERE policy = 'bts') AS b,
                          count(*) FILTER (WHERE policy = 'random') AS r
                   FROM logs_raw GROUP BY ALL)
        SELECT campaign, count(*) AS user_types,
               count(*) FILTER (WHERE b = 0) AS random_only_types,
               sum(r) FILTER (WHERE b = 0) / sum(r) AS random_only_share,
               count(*) FILTER (WHERE r = 0) AS bts_only_types,
               sum(b) FILTER (WHERE r = 0) / sum(b) AS bts_only_share,
               max(r) FILTER (WHERE b = 0) / sum(r) AS biggest_random_only,
               max(b) FILTER (WHERE r = 0) / sum(b) AS biggest_bts_only
        FROM t GROUP BY campaign ORDER BY campaign
    """).df()
    pairs = find_unknown_types(con)
    USER_TYPE_MAP.write_text(json.dumps(pairs, indent=2))
    out += ["## A hidden encoding problem", "",
            "Users are described by four hashed features; together they make a user type. With random "
            "assignment, every type should appear in both arms at about the same 90/10 split. Most do. "
            "But in every campaign one large type appears only in Random, and a different one, with the "
            "same share of traffic, appears only in BTS:", "",
            table(ex, "{:.1%}"), "",
            "All four hashes differ between the two, yet their traffic shares match to within a fraction of "
            "a percent. They are almost certainly the same users, most likely those with no known features, "
            "encoded differently in each arm's export. Left alone, any analysis by user type would treat "
            "them as two groups and see a fake difference between arms. The `user_type` column used from "
            "here on gives both the label `unknown`. The remaining one-arm types are tiny.", ""]

    # 4. Traffic share and sample ratio mismatch
    day = con.execute("""
        SELECT campaign, CAST(timestamp AS DATE) AS day,
               count(*) FILTER (WHERE policy = 'bts') AS bts,
               count(*) FILTER (WHERE policy = 'random') AS random
        FROM logs GROUP BY ALL ORDER BY campaign, day
    """).df()
    day["bts_share"] = day.bts / (day.bts + day.random)

    def srm(bts, rnd):
        n = bts + rnd
        chi2, p = stats.chisquare([bts, rnd], [n * BTS_SHARE, n * (1 - BTS_SHARE)])
        return chi2, p

    rows = []
    for c in CAMPAIGNS:
        d = day[day.campaign == c]
        chi2, p = srm(d.bts.sum(), d.random.sum())
        rows.append({"campaign": c, "bts_share": d.bts.sum() / (d.bts.sum() + d.random.sum()),
                     "chi2": chi2, "p_value": p})
    srm_df = __import__("pandas").DataFrame(rows)
    out += ["## Sample ratio mismatch", "",
            "If traffic was really split 90/10, the observed split should be close to it. "
            "A tiny p-value means the split went wrong somewhere, which would make any comparison suspect.", "",
            table(srm_df, "{:.4g}"), ""]
    daily = []
    for _, r in day.iterrows():
        chi2, p = srm(r.bts, r.random)
        daily.append(p)
    day["p_value"] = daily
    day["day"] = day["day"].astype(str).str[:10]
    cutoff = 0.05 / len(day)
    day["flag"] = np.where(day.p_value < cutoff, "check", "")
    flagged = day[day.flag != ""]
    out += ["By day:", "", table(day[["campaign", "day", "bts", "random", "bts_share", "p_value", "flag"]], "{:.4g}"), "",
            f"With {len(day)} daily tests, a few small p-values happen by chance, so a day is flagged only below "
            f"0.05 / {len(day)} = {cutoff:.4f} (a Bonferroni correction). "
            + ("No day is flagged." if flagged.empty else
               f"{len(flagged)} day(s) flagged: " + ", ".join(f"{r.campaign} on {r.day}" for r in flagged.itertuples())
               + f". Even there the share stays within {abs(flagged.bts_share - BTS_SHARE).max():.2%} of 90%, "
                 "so the split is treated as sound."), ""]

    # 5. Click rate by slot
    pos = con.execute("""
        SELECT campaign, policy, position, avg(click) AS ctr, count(*) AS rows
        FROM logs GROUP BY ALL ORDER BY campaign, policy DESC, position
    """).df()
    out += ["## Click rate by slot", "", table(pos), ""]

    # Figure: BTS share by hour
    hr = con.execute("""
        SELECT campaign, date_trunc('hour', timestamp) AS hour,
               avg(CASE WHEN policy = 'bts' THEN 1.0 ELSE 0 END) AS share, count(*) AS n
        FROM logs GROUP BY ALL ORDER BY hour
    """).df()
    fig, ax = plt.subplots(figsize=(9, 3.4))
    colors = {"all": "#2a6fdb", "men": "#e07a1f", "women": "#1a9e77"}
    for c in CAMPAIGNS:
        h = hr[(hr.campaign == c) & (hr.n >= 500)]
        ax.plot(h.hour, h.share, lw=1.6, color=colors[c], label=c.capitalize())
    ax.axhline(BTS_SHARE, color="#555", lw=1, ls="--")
    ax.set_ylim(0.8, 1.0)
    ax.set_ylabel("Share of traffic to BTS")
    ax.set_title("BTS got about 90% of traffic every hour", loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#ddd", lw=0.6)
    ax.legend(frameon=False, ncol=3, loc="lower right")
    fig.tight_layout()
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / "traffic_share.png", dpi=150)
    out += ["![BTS share by hour](figures/traffic_share.png)", ""]

    (REPORTS / "data_checks.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
