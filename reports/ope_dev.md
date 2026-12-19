# Replay the past: development days

Days 1-4 only. Each estimator uses only Random's logs to guess BTS's click rate. The real BTS click rate in the same days is shown for comparison. Days 5-7 are kept for the [final test](final_test.md), scored once.

BTS is described by its share of impressions for each item in each slot, hour by hour. Intervals come from resampling whole hours, which keeps the ups and downs within each hour together.

## All campaign

759,636 Random impressions. BTS's real click rate: **0.4934%** (95% range 0.4804% to 0.5069%).

| estimator | estimate | low | high | error | covers_truth |
| --- | --- | --- | --- | --- | --- |
| Naive (Random's own rate) | 0.00335 | 0.00319 | 0.00353 | -32.0% | 0 |
| IPS | 0.00494 | 0.00436 | 0.00553 | +0.0% | 1 |
| SNIPS | 0.00491 | 0.00433 | 0.00550 | -0.4% | 1 |
| Direct method | 0.00459 | 0.00454 | 0.00464 | -7.0% | 0 |
| Doubly robust | 0.00490 | 0.00434 | 0.00547 | -0.7% | 1 |
| Switch-DR | 0.00471 | 0.00461 | 0.00482 | -4.5% | 0 |

Effective sample size: 11% of rows. Largest weight: 66.3. Switch-DR cutoff chosen from Random's logs alone: 2.

<details><summary>How the cutoff was chosen</summary>

| tau | estimate | sd | bias_vs_dr | mse |
| --- | --- | --- | --- | --- |
| 2 | 0.004711 | 0.000053 | -0.000186 | 0.000000 |
| 5 | 0.004686 | 0.000108 | -0.000211 | 0.000000 |
| 10 | 0.004606 | 0.000158 | -0.000291 | 0.000000 |
| 20 | 0.004988 | 0.000276 | 0.000091 | 0.000000 |
| 50 | 0.004965 | 0.000284 | 0.000068 | 0.000000 |

</details>

## Men campaign

260,235 Random impressions. BTS's real click rate: **0.6688%** (95% range 0.6439% to 0.6920%).

| estimator | estimate | low | high | error | covers_truth |
| --- | --- | --- | --- | --- | --- |
| Naive (Random's own rate) | 0.00491 | 0.00450 | 0.00533 | -26.6% | 0 |
| IPS | 0.00655 | 0.00534 | 0.00804 | -2.1% | 1 |
| SNIPS | 0.00676 | 0.00554 | 0.00822 | +1.1% | 1 |
| Direct method | 0.00608 | 0.00600 | 0.00616 | -9.1% | 0 |
| Doubly robust | 0.00669 | 0.00556 | 0.00807 | +0.0% | 1 |
| Switch-DR | 0.00666 | 0.00581 | 0.00754 | -0.4% | 1 |

Effective sample size: 19% of rows. Largest weight: 21.0. Switch-DR cutoff chosen from Random's logs alone: 10.

<details><summary>How the cutoff was chosen</summary>

| tau | estimate | sd | bias_vs_dr | mse |
| --- | --- | --- | --- | --- |
| 2 | 0.006102 | 0.000100 | -0.000587 | 0.000000 |
| 5 | 0.006171 | 0.000225 | -0.000518 | 0.000000 |
| 10 | 0.006659 | 0.000452 | -0.000031 | 0.000000 |
| 20 | 0.006722 | 0.000674 | 0.000033 | 0.000000 |
| 50 | 0.006690 | 0.000674 | 0.000000 | 0.000000 |

</details>

## Women campaign

488,550 Random impressions. BTS's real click rate: **0.6380%** (95% range 0.6207% to 0.6552%).

| estimator | estimate | low | high | error | covers_truth |
| --- | --- | --- | --- | --- | --- |
| Naive (Random's own rate) | 0.00475 | 0.00444 | 0.00507 | -25.5% | 0 |
| IPS | 0.00684 | 0.00580 | 0.00797 | +7.2% | 1 |
| SNIPS | 0.00686 | 0.00581 | 0.00799 | +7.5% | 1 |
| Direct method | 0.00608 | 0.00597 | 0.00619 | -4.6% | 0 |
| Doubly robust | 0.00653 | 0.00557 | 0.00757 | +2.4% | 1 |
| Switch-DR | 0.00623 | 0.00602 | 0.00646 | -2.4% | 1 |

Effective sample size: 15% of rows. Largest weight: 38.6. Switch-DR cutoff chosen from Random's logs alone: 2.

<details><summary>How the cutoff was chosen</summary>

| tau | estimate | sd | bias_vs_dr | mse |
| --- | --- | --- | --- | --- |
| 2 | 0.006229 | 0.000109 | -0.000302 | 0.000000 |
| 5 | 0.006209 | 0.000185 | -0.000322 | 0.000000 |
| 10 | 0.006629 | 0.000368 | 0.000098 | 0.000000 |
| 20 | 0.006501 | 0.000478 | -0.000030 | 0.000000 |
| 50 | 0.006531 | 0.000511 | 0.000000 | 0.000000 |

</details>

## Average error across campaigns

| estimator | mean absolute error |
| --- | --- |
| Naive (Random's own rate) | 28.1% |
| IPS | 3.1% |
| SNIPS | 3.0% |
| Direct method | 6.9% |
| Doubly robust | 1.0% |
| Switch-DR | 2.4% |
