# A/B test: Random against BTS

ZOZOTOWN sent about 90% of traffic to BTS and 10% to Random, at random. This step compares them the classic way.

## Lift

Lift is BTS's click rate relative to Random's. The naive interval treats every impression as independent. The honest interval groups impressions by user type (both arms together), since the same kind of user sees many impressions and their clicks move together. `se_ratio` is how much wider the honest interval is.

| campaign | random_ctr | bts_ctr | lift | lift_low_naive | lift_high_naive | lift_low | lift_high | p_value | se_ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all | 0.003469 | 0.004953 | 0.4277 | 0.3972 | 0.4582 | 0.3668 | 0.4886 | 4.391e-43 | 1.997 |
| men | 0.005124 | 0.006743 | 0.3159 | 0.2724 | 0.3593 | 0.2376 | 0.3942 | 2.639e-15 | 1.802 |
| women | 0.004815 | 0.006379 | 0.3249 | 0.2924 | 0.3573 | 0.2847 | 0.3651 | 1.86e-56 | 1.239 |

BTS wins clearly in every campaign: 32% to 43% more clicks. The naive interval is too narrow by a factor of 1.2 to 2.0, which would matter for a smaller effect.

## CUPED

CUPED removes the part of each click explained by something known before the test, so the same data gives a narrower interval. Two covariates were tried: the user's past clicks, and the user type's click rate in days 1-4, applied to the days 5-7 comparison.

| campaign | covariate | correlation | lift_plain | lift_cuped | se_plain | se_cuped | variance_cut |
| --- | --- | --- | --- | --- | --- | --- | --- |
| all | user's past clicks (all days) | 0.04433 | 0.001484 | 0.001477 | 5.399e-05 | 5.396e-05 | 0.0009571 |
| all | user type's click rate (days 1-4, used on days 5-7) | 0.01417 | 0.001364 | 0.001362 | 8.219e-05 | 8.219e-05 | 1.844e-05 |
| men | user's past clicks (all days) | 0.05841 | 0.001619 | 0.001628 | 0.0001136 | 0.0001134 | 0.003026 |
| men | user type's click rate (days 1-4, used on days 5-7) | 0.01744 | 0.001401 | 0.001399 | 0.0001786 | 0.0001786 | 0.0002212 |
| women | user's past clicks (all days) | 0.05294 | 0.001564 | 0.001548 | 7.974e-05 | 7.966e-05 | 0.001982 |
| women | user type's click rate (days 1-4, used on days 5-7) | 0.01138 | 0.00148 | 0.001482 | 0.0001218 | 0.0001218 | 8.298e-05 |

CUPED cuts variance by at most 0.3% here. It only helps when something known in advance predicts the outcome, and a single click at a 0.4% rate is mostly luck (correlations of 0.01 to 0.06). It would do far more for a steady metric like spend per user.

CUPED did earn its place in one way. Before the user types were fixed (see the [data checks](data_checks.md)), adjusting for user type moved the lift by about a third. A proper adjustment should barely move it, because random assignment balances users across arms. That shift is what exposed the encoding problem. After the fix, the lift moves by under 1%.

## Power

The smallest lift each design would catch 80% of the time, at the 5% level. The real 90/10 split wastes power: a 50/50 split finds lifts about 40% smaller in the same week.

| campaign | random_ctr | mde_90_10_week | mde_50_50_week | mde_50_50_one_day |
| --- | --- | --- | --- | --- |
| all | 0.00347 | 0.0427 | 0.0256 | 0.0678 |
| men | 0.00512 | 0.0611 | 0.0367 | 0.097 |
| women | 0.00482 | 0.0457 | 0.0274 | 0.0725 |

## Peeking

Simulated A/A tests where both groups are identical, using the real hourly traffic and click rate. Any 'win' is false. Checking the p-value often and stopping at the first win inflates false wins.

| how often you look | false win rate |
| --- | --- |
| once, at the end | 5.2% |
| once a day | 16.1% |
| every hour | 40.2% |

![Peeking](figures/peeking.png)
