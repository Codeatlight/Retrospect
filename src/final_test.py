"""Step 3, final: score the estimators on days 5-7, once.

Everything (estimators, click model settings, Switch-DR cutoffs) was fixed on days 1-4.
The first run writes reports/final_test.md and a lock file; later runs refuse.
Run: python -m src.final_test
"""

from __future__ import annotations

import json
import time

import pandas as pd

from src.db import CAMPAIGNS, REPORTS, ROOT, connect, table
from src.ope import build, save_hourly, score
from src.policy import run

LOCK = ROOT / "models" / "final_test.lock"


def main() -> None:
    if LOCK.exists():
        raise SystemExit(f"The final test already ran on {LOCK.read_text().strip()}. "
                         "It is scored once; delete the lock only to reproduce it deliberately.")
    taus = json.loads((ROOT / "models" / "switch_tau.json").read_text())
    LOCK.write_text(time.strftime("%Y-%m-%d %H:%M"))  # lock before scoring, so a crash can't be retried quietly
    con = connect()
    out = ["# Final test: days 5-7, scored once", "",
           "Estimators, click model settings and Switch-DR cutoffs were all fixed on days 1-4. "
           "This is the first and only run on days 5-7.", ""]
    allres = []
    for c in CAMPAIGNS:
        r = build(con, c, "final")
        res = score(r, taus[c])
        save_hourly(r, taus[c])
        lo, hi = res.attrs["truth_ci"]
        out += [f"## {c.capitalize()} campaign", "",
                f"{res.attrs['rows']:,} Random impressions. BTS's real click rate: **{res.truth[0]:.4%}** "
                f"(95% range {lo:.4%} to {hi:.4%}).", "",
                table(res.assign(error=res.error.map(lambda v: f"{v:+.1%}"))[
                    ["estimator", "estimate", "low", "high", "error", "covers_truth"]], "{:.5f}"), ""]
        allres.append(res.assign(campaign=c, truth_low=lo, truth_high=hi))
    df = pd.concat(allres)
    df.to_csv(REPORTS / "final_test.csv", index=False)
    mean_err = df.assign(abs_err=df.error.abs()).groupby("estimator", sort=False).abs_err.mean()
    out += ["## Average error across campaigns", "",
            table(mean_err.reset_index().rename(columns={"abs_err": "mean absolute error"}), "{:.1%}"), ""]

    # Step 4's chosen systems: retrained on days 1-4, judged once on days 5-7
    choice = json.loads((ROOT / "models" / "policy_choice.json").read_text())
    out += ["## The new systems", "",
            "Each campaign's system was chosen on day 4 by the low end of its lift. Here every click model "
            "is retrained on days 1-4 and judged once on Random's logs from days 5-7. Only the chosen "
            "system's decision counts; the others are shown for transparency, not to pick a winner after the fact.", ""]
    pol = []
    for c in CAMPAIGNS:
        res = run(con, c, ("2019-11-24", "2019-11-28"), ("2019-11-28", "2019-12-01"))
        res["chosen"] = res.system == choice[c]
        bts_row = res[res.system.str.startswith("BTS")].iloc[0]
        pick = res[res.chosen].iloc[0]
        out += [f"### {c.capitalize()} campaign", "",
                f"BTS's real click rate on days 5-7: {res.attrs['bts_truth']:.4%}; estimated by DR from Random's "
                f"logs: {bts_row.DR:.4%}.", "",
                f"Chosen system: **{pick.system}**. Estimated lift over BTS {pick.lift_vs_bts:+.1%} "
                f"(95% range {pick.lift_low:+.1%} to {pick.lift_high:+.1%}). Decision: **{pick.decision}**.", "",
                "<details><summary>Every system</summary>", "",
                table(res[["system", "IPS", "SNIPS", "DR", "lift_vs_bts", "lift_low", "lift_high",
                           "effective_rows", "decision"]], "{:.4f}"), "", "</details>", ""]
        pol.append(res.assign(campaign=c, bts_truth=res.attrs["bts_truth"]))
    pd.concat(pol).to_csv(REPORTS / "final_policies.csv", index=False)
    (REPORTS / "final_test.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
