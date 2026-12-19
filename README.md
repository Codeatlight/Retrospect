# Retrospect

**Offline A/B testing for recommenders**

**Live app:** https://retrospect-kw14.onrender.com

A shop has a new recommendation system and wants to know if it will get more clicks. The usual answer is an A/B test: show it to half the users for a few weeks. That is slow, and if the new system is bad, real customers see bad recommendations.

Retrospect answers the question from old logs instead. It asks: *if the new system had been in charge last week, how many clicks would it have got?* This is called off-policy evaluation. The catch is that old logs only show clicks on what the old system chose, so the estimate needs careful statistical corrections.

This dataset makes the answer checkable. The shop really ran two systems side by side, so every replayed estimate can be compared with what actually happened. Most projects never get to check.

![Retrospect's home page: the replay errors on a tape monitor, and what Retrospect does in plain words](docs/app-home.jpg)

## Results at a glance

- **Replay works, with honest limits.** Assuming nothing changes misses BTS's click rate by 24 to 28%. Replaying Random's logs with doubly robust cut that to **1.0%** on the development days and **8.6%** on the final test (days 5 to 7, scored once), where its 95% range still held the real rate in **all 3 campaigns**.
- **A confident wrong answer is the real danger.** On the final test, estimators that lean on a click model were closer on average (3.8 to 4.4%), but their narrow ranges missed the real rate in 4 of 6 cases.
- **The A/B test, done properly.** BTS beat Random by **+43%** (All), **+32%** (Men's) and **+32%** (Women's). Grouping impressions by user type makes the intervals up to **2x wider** than the naive ones.
- **Peeking triples false wins.** In simulated tests with no real difference, checking once gives 5% false wins; checking daily gives 16% and hourly 40%.
- **BTS hurts one group.** For one group of users (11% of traffic), BTS **lowered clicks by 28%** (95% range −45% to −11%), on 6 of 7 days.
- **A data bug, found and fixed.** One large group of users was encoded differently in each arm's logs, which faked a difference between the systems. It surfaced because adjusting for user type moved the lift by a third.
- **New systems: not yet.** Two click models, each turned into five recommenders, were judged offline. None cleared the release rule on the final test; the honest call in every campaign is a small live test.

## Data

The [Open Bandit Dataset](https://research.zozo.com/data.html) from ZOZOTOWN, a large Japanese fashion shop. Over 7 days in November 2019, the shop showed three fashion items at a time to users and logged about 26.9 million impressions and their clicks. Two systems picked the items:

- **Random:** picked items uniformly at random, on about 10% of traffic.
- **Bernoulli Thompson Sampling (BTS):** a learning system that favoured items with more clicks, on about 90%.

Each log row also records the chance that the system picked that item in that slot. That chance is what makes the corrections possible.

| Campaign | System | Impressions | Items | Click rate |
| --- | --- | --- | --- | --- |
| All | Random | 1,374,327 | 80 | 0.35% |
| All | BTS | 12,357,200 | 80 | 0.50% |
| Men's | Random | 452,949 | 34 | 0.51% |
| Men's | BTS | 4,077,727 | 34 | 0.67% |
| Women's | Random | 864,585 | 46 | 0.48% |
| Women's | BTS | 7,765,497 | 46 | 0.64% |

The paper lists 12,168,084 rows for All/BTS; the released file has 189,116 more (+1.6%). Every other file matches exactly.

The dataset is licensed under CC BY 4.0. Credit: Yuta Saito, Shunsuke Aihara, Megumi Matsutani and Yusuke Narita, "Open Bandit Dataset and Pipeline: Towards Realistic and Reproducible Off-Policy Evaluation", NeurIPS 2021 Datasets and Benchmarks Track ([arXiv:2008.07146](https://arxiv.org/abs/2008.07146)).

**To get it:** download [open_bandit_dataset.zip](https://research.zozo.com/data_release/open_bandit_dataset.zip) (413 MB) and put it in `data/raw/`. The data stays out of git.

## How the replay works

Random's logs only show clicks on items Random chose. To estimate BTS, every logged click is reweighted by how much more often BTS would have shown that item: an item BTS showed 8 times as often as Random counts 8 times. That is **IPS** (inverse propensity scoring). **SNIPS** divides by the total weight to steady it.

A **click model** (LightGBM, cross-fitted so it never predicts rows it was trained on) can also guess each item's click chance directly. Trusting it alone is the **direct method**. **Doubly robust** starts from the click model's guess and uses the weights only to correct its mistakes. **Switch-DR** trusts the click model alone on rows with huge weights.

BTS's own choices, never its clicks, describe how often it showed each item in each slot and hour. Days 1 to 4 were for development; days 5 to 7 were scored once, behind a lock file written before scoring (`models/final_test.lock`).

## The steps

**1. Load and check** ([report](reports/data_checks.md)). Six CSVs go into zstd Parquet (139 MB) and are queried with DuckDB. Checks cover row counts against the paper, duplicates (0.02%), propensities, and sample ratio mismatch overall and by day (one flag, women on 28 November, off by 0.11%).

The encoding bug: in every campaign, one large user type appears only in Random and another, with the same share of traffic (35.4% and 35.3% in All), appears only in BTS. They are the same users hashed differently, so both get one label, *unknown*.

![Traffic share per system by day](reports/figures/traffic_share.png)

**2. A/B test** ([report](reports/ab_test.md)). Lift with paired, cluster-robust intervals by user type; CUPED (which now cuts variance by under 0.3%, as it should once the bug is fixed); a power analysis; and the peeking simulation.

| Campaign | Lift | 95% range, grouped by user | 95% range, naive |
| --- | --- | --- | --- |
| All | +42.8% | +36.7% to +48.9% | +39.7% to +45.8% |
| Men's | +31.6% | +23.8% to +39.4% | +27.2% to +35.9% |
| Women's | +32.5% | +28.5% to +36.5% | +29.2% to +35.7% |

![False wins by how often the test is checked](reports/figures/peeking.png)

**3. Replay the past** ([development report](reports/ope_dev.md), [final test](reports/final_test.md)). Average error against BTS's real click rate over the three campaigns, and how many of the three 95% ranges held the truth:

| Estimator | Days 1-4: error | Days 1-4: range held truth | Days 5-7: error | Days 5-7: range held truth |
| --- | --- | --- | --- | --- |
| Naive (Random's own rate) | 28.1% | 0 of 3 | 23.7% | 0 of 3 |
| IPS | 3.1% | 3 of 3 | 10.0% | 2 of 3 |
| SNIPS | 3.0% | 3 of 3 | 10.2% | 2 of 3 |
| Direct method | 6.9% | 0 of 3 | 3.8% | 1 of 3 |
| **Doubly robust** | **1.0%** | **3 of 3** | **8.6%** | **3 of 3** |
| Switch-DR | 2.4% | 2 of 3 | 4.4% | 1 of 3 |

The final days were harder: the weighted estimators aimed high in the All (+9%) and Women's (+16%) campaigns and were near perfect for Men's (+0.7%). Doubly robust was the only estimator whose range held the truth every time, on both sets of days. Intervals come from an hour-block bootstrap (2,000 draws); Switch-DR's threshold was chosen on days 1 to 4 only.

**4. A new system** ([final test](reports/final_test.md), [development](reports/policy_dev.md)). Click models (LightGBM, and a small PyTorch network with embeddings) were trained on Random's logs plus a 40% sample of BTS's. That is valid because neither system used user features to choose. Each model became a greedy system and four softer ones (softmax at temperatures 0.05 to 0.5), judged with a paired hour bootstrap against BTS.

The release rule, fixed before the final test: enough usable rows (effective sample at least 2%), IPS, SNIPS and doubly robust within 15% of each other, and lift over BTS above zero **even at the low end** of its 95% range. Each campaign's system was chosen on day 4:

| Campaign | Chosen system | Lift over BTS | 95% range | Decision |
| --- | --- | --- | --- | --- |
| All | Neural net, softmax T=0.2 | +6.3% | −9.4% to +24.3% | not yet: run a small live test |
| Men's | Neural net, softmax T=0.05 | +25.4% | −10.7% to +64.9% | not yet: run a small live test |
| Women's | LightGBM, softmax T=0.2 | −8.0% | −31.8% to +24.4% | not yet: run a small live test |

Greedy systems always pick the model's favourite, so only the rows where Random happened to show the same item can judge them (1 in 80 in the All campaign, 1 in 34 for Men's, 1 in 46 for Women's); softer systems keep more rows usable at the cost of a smaller lift.

**5. Who it helps** ([report](reports/segments.md)). Users are grouped by their four profile fields and click history (weighted k-means, k chosen by silhouette; the grouping is loose at 0.11). Assignment was random, so each group's lift is causal. The difference between groups is far beyond chance (p = 6.6e-27).

| Group | Share of traffic | Lift | 95% range |
| --- | --- | --- | --- |
| A1 B1 new | 53% | +62.9% | +57.1% to +68.7% |
| Unknown users | 35% | +37.2% | +32.3% to +42.1% |
| A3 B1 new | 11% | −27.9% | −44.6% to −11.3% |

![Lift by user group](reports/figures/segments.png)

**6. App.** An interactive Streamlit app styled as the shop after closing, on tape: a dark boutique with a rail of garments, fashion-label serif headings and a camcorder's on-screen display. Every page opens by rewinding the tape through the week, then playing.

- **Home:** what Retrospect is, in plain words: the problem, the three recommenders (Random, BTS, a new idea), why it matters and who could use it.
- **Try it:** build your own salesperson. Every hanger is a real item; choose how often your recommender shows each one and Random's logs replay its click rate. Copying BTS's habits lands within 1.6% of what BTS really got (All campaign), and "Matched" is stamped in.
- **Replay:** a tape to play and scrub through the hours, with every estimator and both sets of days.
- **A/B test:** honest intervals, plus a peeking bench that runs 400 simulated A/A tests in the browser.
- **Who it helps**, **New system** (the release verdicts) and **The data** (the encoding bug).

Pages can be linked directly, for example `?page=replay`. The app runs from one 70 kB JSON file.

**Live app: [https://retrospect-kw14.onrender.com](https://retrospect-kw14.onrender.com)** (free hosting sleeps when idle, so the first visit can take about a minute).

![The replay tape: the estimate from Random's logs, hour by hour, against BTS's real click rate](docs/app-replay.jpg)

![Try it: build your own salesperson from the shop's 80 items and replay its click rate](docs/app-try.jpg)

![The A/B test page: honest intervals, and the peeking bench](docs/app-ab.jpg)

![The release verdicts for the new systems](docs/app-system.jpg)

**7. Engineering.** 17 tests (estimators on known answers, the app's data file, and every app page rendered headless) run in GitHub Actions on every push. A Dockerfile and a Render config ship the app alone.

## Limits

- One week of one shop's logs. Three final days are few, which shows in the wider final-test errors.
- The replay can only judge systems that choose among the same items and slots that Random covered.
- User fields are hashed, so the groups are named by codes (A1, B1), not by what they mean.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python -m src.load          # zip -> Parquet, writes a manifest with checksums
python -m src.checks        # step 1
python -m src.abtest        # step 2
python -m src.ope           # step 3, development days
python -m src.policy        # step 4, development days
python -m src.segments      # step 5
python -m src.final_test    # days 5-7, runs once (refuses if models/final_test.lock exists)
python -m src.export_app    # writes app/retrospect.json

streamlit run app/streamlit_app.py
python -m pytest -q
```

## Project layout

```
data/raw/          Open Bandit Dataset zip (not in git)
data/processed/    Parquet logs and item tables (not in git)
src/               Loading, checks, A/B test, estimators, replay, new systems, segments, export
models/            Small outputs: hourly replay sums, chosen thresholds and systems, the final-test lock
app/               Streamlit app, its three interactive components, and the one JSON file it needs
reports/           One report per step, with CSVs
reports/figures/   Charts for this README
tests/             Unit and app tests
docs/              App screenshots
```

## Licence

Code under the [MIT licence](LICENSE). The Open Bandit Dataset belongs to ZOZO, Inc. and is used under CC BY 4.0; it is not included here.
