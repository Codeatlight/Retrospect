"""Write app/retrospect.json: every number the app shows, so it needs neither the logs nor any model.

Run after the other steps: python -m src.export_app
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.db import CAMPAIGNS, PAPER, REPORTS, ROOT, connect

APP = ROOT / "app" / "retrospect.json"


def rnd(x, sig=6):
    if isinstance(x, (float, np.floating)):
        return float(f"{x:.{sig}g}") if np.isfinite(x) else None
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return x


def records(df: pd.DataFrame) -> list[dict]:
    return [{k: rnd(v) for k, v in row.items()} for row in df.to_dict("records")]


def replay(period: str) -> dict:
    out = {}
    for c in CAMPAIGNS:
        f = ROOT / "models" / "hourly" / f"{period}_{c}.csv"
        if not f.exists():
            continue
        d = pd.read_csv(f)
        out[c] = {"hour": d.hour_start.str[:13].tolist(),
                  **{col: [rnd(v) for v in d[col]] for col in ("n", "r", "w", "wr", "dm", "dr", "sw", "bts_clicks", "bts_n")}}
    return out


def main() -> None:
    con = connect()
    data = {"campaigns": list(CAMPAIGNS)}

    rows = con.execute("""
        SELECT campaign, policy, count(*) AS rows, avg(click) AS ctr, count(DISTINCT item_id) AS items
        FROM logs GROUP BY ALL ORDER BY campaign, policy DESC
    """).df()
    rows["paper_rows"] = [PAPER[(c, p)][0] for c, p in zip(rows.campaign, rows.policy)]
    data["logs"] = records(rows)
    data["total_rows"] = int(rows.rows.sum())

    shares = con.execute("""
        SELECT campaign, policy, avg((user_type = 'unknown')::INT) AS unknown_share
        FROM logs GROUP BY ALL ORDER BY campaign, policy
    """).df()
    data["unknown_share"] = records(shares)

    data["replay"] = {"dev": replay("dev"), "final": replay("final")}
    data["taus"] = json.loads((ROOT / "models" / "switch_tau.json").read_text())
    for name in ("ope_dev", "final_test", "ab_lift", "segments", "final_policies"):
        f = REPORTS / f"{name}.csv"
        if f.exists():
            data[name] = records(pd.read_csv(f))

    # Hourly traffic and click rate of Random in the All campaign, for the live peeking simulator
    hr = con.execute("""
        SELECT date_trunc('hour', timestamp) AS hour, count(*) AS n, avg(click) AS ctr FROM logs
        WHERE campaign = 'all' AND policy = 'random' GROUP BY 1 ORDER BY 1
    """).df()
    data["peek"] = {"hourly_n": hr.n.astype(int).tolist(),
                    "ctr": rnd(float((hr.n * hr.ctr).sum() / hr.n.sum()))}

    # Daily lift by user group
    g = pd.read_csv(ROOT / "models" / "user_groups.csv")
    con.register("groups", g)
    daily = con.execute("""
        SELECT g.group_name AS grp, CAST(l.timestamp AS DATE)::VARCHAR AS d,
               avg(click) FILTER (WHERE policy = 'bts') AS bts, avg(click) FILTER (WHERE policy = 'random') AS rnd
        FROM logs l JOIN groups g ON l.user_type = g.user_type WHERE l.campaign = 'all'
        GROUP BY ALL ORDER BY 1, 2
    """).df()
    data["segment_daily"] = records(daily)

    # Per item, the whole week: how good Random's logs say it is, and how often BTS showed it (its choices, not its clicks).
    # The home page's "build your own salesperson" toy combines the two: the simplest form of the replay.
    data["shop"] = {}
    for c in data["campaigns"]:
        it = con.execute(f"""
            WITH r AS (SELECT item_id, count(*) AS n, sum(click) AS k FROM logs WHERE campaign = '{c}' AND policy = 'random' GROUP BY 1),
                 b AS (SELECT item_id, count(*) AS n FROM logs WHERE campaign = '{c}' AND policy = 'bts' GROUP BY 1)
            SELECT r.item_id, r.n AS rn, r.k AS rk, b.n AS bn FROM r JOIN b USING (item_id) ORDER BY r.item_id
        """).df()
        truth = con.execute(f"SELECT avg(click) FROM logs WHERE campaign = '{c}' AND policy = 'bts'").fetchone()[0]
        data["shop"][c] = {"item": it.item_id.astype(int).tolist(), "n": it.rn.astype(int).tolist(),
                           "clicks": it.rk.astype(int).tolist(), "bts_shown": it.bn.astype(int).tolist(),
                           "bts_truth": rnd(float(truth))}

    APP.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {APP} ({APP.stat().st_size / 1e3:.0f} kB)")


if __name__ == "__main__":
    main()
