# Final test: days 5-7, scored once

Estimators, click model settings and Switch-DR cutoffs were all fixed on days 1-4. This is the first and only run on days 5-7.

## All campaign

614,691 Random impressions. BTS's real click rate: **0.4977%** (95% range 0.4763% to 0.5190%).

| estimator | estimate | low | high | error | covers_truth |
| --- | --- | --- | --- | --- | --- |
| Naive (Random's own rate) | 0.00361 | 0.00338 | 0.00386 | -27.4% | 0 |
| IPS | 0.00561 | 0.00470 | 0.00667 | +12.8% | 1 |
| SNIPS | 0.00563 | 0.00472 | 0.00665 | +13.0% | 1 |
| Direct method | 0.00528 | 0.00518 | 0.00539 | +6.2% | 0 |
| Doubly robust | 0.00542 | 0.00453 | 0.00640 | +9.0% | 1 |
| Switch-DR | 0.00529 | 0.00516 | 0.00543 | +6.4% | 0 |

## Men campaign

192,714 Random impressions. BTS's real click rate: **0.6818%** (95% range 0.6442% to 0.7183%).

| estimator | estimate | low | high | error | covers_truth |
| --- | --- | --- | --- | --- | --- |
| Naive (Random's own rate) | 0.00542 | 0.00473 | 0.00611 | -20.5% | 0 |
| IPS | 0.00682 | 0.00543 | 0.00836 | -0.0% | 1 |
| SNIPS | 0.00680 | 0.00544 | 0.00831 | -0.2% | 1 |
| Direct method | 0.00675 | 0.00668 | 0.00682 | -0.9% | 1 |
| Doubly robust | 0.00686 | 0.00544 | 0.00842 | +0.7% | 1 |
| Switch-DR | 0.00700 | 0.00575 | 0.00836 | +2.6% | 1 |

## Women campaign

376,035 Random impressions. BTS's real click rate: **0.6379%** (95% range 0.6061% to 0.6667%).

| estimator | estimate | low | high | error | covers_truth |
| --- | --- | --- | --- | --- | --- |
| Naive (Random's own rate) | 0.00490 | 0.00453 | 0.00532 | -23.2% | 0 |
| IPS | 0.00748 | 0.00641 | 0.00872 | +17.3% | 0 |
| SNIPS | 0.00749 | 0.00640 | 0.00868 | +17.4% | 0 |
| Direct method | 0.00666 | 0.00656 | 0.00675 | +4.4% | 0 |
| Doubly robust | 0.00740 | 0.00634 | 0.00855 | +16.1% | 1 |
| Switch-DR | 0.00664 | 0.00641 | 0.00689 | +4.1% | 0 |

## Average error across campaigns

| estimator | mean absolute error |
| --- | --- |
| Naive (Random's own rate) | 23.7% |
| IPS | 10.0% |
| SNIPS | 10.2% |
| Direct method | 3.8% |
| Doubly robust | 8.6% |
| Switch-DR | 4.4% |

## The new systems

Each campaign's system was chosen on day 4 by the low end of its lift. Here every click model is retrained on days 1-4 and judged once on Random's logs from days 5-7. Only the chosen system's decision counts; the others are shown for transparency, not to pick a winner after the fact.

### All campaign

BTS's real click rate on days 5-7: 0.4977%; estimated by DR from Random's logs: 0.5423%.

Chosen system: **Neural net, softmax T=0.2**. Estimated lift over BTS +6.3% (95% range -9.4% to +24.3%). Decision: **not yet: could go either way, run a small live test**.

<details><summary>Every system</summary>

| system | IPS | SNIPS | DR | lift_vs_bts | lift_low | lift_high | effective_rows | decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BTS (as it really ran) | 0.0056 | 0.0056 | 0.0054 | 0.0000 | 0.0000 | 0.0000 | 0.1319 |  |
| Random (as it really ran) | 0.0036 | 0.0036 | 0.0036 | -0.3450 | -0.4520 | -0.2239 | 1.0000 |  |
| LightGBM, greedy | 0.0060 | 0.0058 | 0.0057 | 0.0536 | -0.3392 | 0.5227 | 0.0128 | no: too few comparable rows to trust |
| LightGBM, softmax T=0.05 | 0.0065 | 0.0064 | 0.0062 | 0.1504 | -0.2002 | 0.6148 | 0.0196 | no: too few comparable rows to trust |
| LightGBM, softmax T=0.1 | 0.0063 | 0.0063 | 0.0062 | 0.1388 | -0.1659 | 0.5276 | 0.0267 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.2 | 0.0061 | 0.0061 | 0.0060 | 0.1068 | -0.1291 | 0.3987 | 0.0448 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.5 | 0.0056 | 0.0056 | 0.0055 | 0.0073 | -0.1631 | 0.2015 | 0.1323 | not yet: could go either way, run a small live test |
| Neural net, greedy | 0.0061 | 0.0062 | 0.0061 | 0.1296 | -0.2322 | 0.4891 | 0.0124 | no: too few comparable rows to trust |
| Neural net, softmax T=0.05 | 0.0062 | 0.0063 | 0.0062 | 0.1350 | -0.0467 | 0.3277 | 0.0920 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.1 | 0.0062 | 0.0062 | 0.0061 | 0.1241 | -0.0491 | 0.3052 | 0.1859 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.2 | 0.0059 | 0.0059 | 0.0058 | 0.0634 | -0.0938 | 0.2429 | 0.3495 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.5 | 0.0052 | 0.0052 | 0.0051 | -0.0619 | -0.2076 | 0.1031 | 0.5891 | not yet: could go either way, run a small live test |

</details>

### Men campaign

BTS's real click rate on days 5-7: 0.6818%; estimated by DR from Random's logs: 0.6864%.

Chosen system: **Neural net, softmax T=0.05**. Estimated lift over BTS +25.4% (95% range -10.7% to +64.9%). Decision: **not yet: could go either way, run a small live test**.

<details><summary>Every system</summary>

| system | IPS | SNIPS | DR | lift_vs_bts | lift_low | lift_high | effective_rows | decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BTS (as it really ran) | 0.0068 | 0.0068 | 0.0069 | 0.0000 | 0.0000 | 0.0000 | 0.1741 |  |
| Random (as it really ran) | 0.0054 | 0.0054 | 0.0054 | -0.2171 | -0.3235 | -0.0752 | 1.0000 |  |
| LightGBM, greedy | 0.0053 | 0.0053 | 0.0052 | -0.2402 | -0.6136 | 0.2611 | 0.0296 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.05 | 0.0072 | 0.0071 | 0.0072 | 0.0534 | -0.2759 | 0.4233 | 0.0389 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.1 | 0.0072 | 0.0071 | 0.0072 | 0.0469 | -0.2401 | 0.3621 | 0.0494 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.2 | 0.0069 | 0.0069 | 0.0069 | 0.0104 | -0.2159 | 0.2649 | 0.0750 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.5 | 0.0062 | 0.0062 | 0.0062 | -0.0921 | -0.2263 | 0.0752 | 0.2274 | not yet: could go either way, run a small live test |
| Neural net, greedy | 0.0064 | 0.0063 | 0.0063 | -0.0872 | -0.4249 | 0.3370 | 0.0296 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.05 | 0.0085 | 0.0088 | 0.0086 | 0.2539 | -0.1069 | 0.6493 | 0.0420 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.1 | 0.0079 | 0.0080 | 0.0079 | 0.1548 | -0.1250 | 0.5019 | 0.0711 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.2 | 0.0068 | 0.0069 | 0.0068 | -0.0026 | -0.1825 | 0.2317 | 0.1946 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.5 | 0.0058 | 0.0059 | 0.0058 | -0.1512 | -0.2704 | 0.0034 | 0.5232 | not yet: could go either way, run a small live test |

</details>

### Women campaign

BTS's real click rate on days 5-7: 0.6379%; estimated by DR from Random's logs: 0.7403%.

Chosen system: **LightGBM, softmax T=0.2**. Estimated lift over BTS -8.0% (95% range -31.8% to +24.4%). Decision: **not yet: could go either way, run a small live test**.

<details><summary>Every system</summary>

| system | IPS | SNIPS | DR | lift_vs_bts | lift_low | lift_high | effective_rows | decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BTS (as it really ran) | 0.0075 | 0.0075 | 0.0074 | 0.0000 | 0.0000 | 0.0000 | 0.1904 |  |
| Random (as it really ran) | 0.0049 | 0.0049 | 0.0049 | -0.3409 | -0.4184 | -0.2398 | 1.0000 |  |
| LightGBM, greedy | 0.0069 | 0.0068 | 0.0068 | -0.0770 | -0.4101 | 0.3207 | 0.0220 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.05 | 0.0075 | 0.0075 | 0.0075 | 0.0183 | -0.2708 | 0.3902 | 0.0318 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.1 | 0.0070 | 0.0070 | 0.0070 | -0.0503 | -0.3090 | 0.2893 | 0.0427 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.2 | 0.0068 | 0.0068 | 0.0068 | -0.0803 | -0.3177 | 0.2436 | 0.0729 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.5 | 0.0065 | 0.0065 | 0.0065 | -0.1184 | -0.3241 | 0.1631 | 0.2262 | not yet: could go either way, run a small live test |
| Neural net, greedy | 0.0060 | 0.0061 | 0.0061 | -0.1736 | -0.4037 | 0.0584 | 0.0214 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.05 | 0.0078 | 0.0078 | 0.0079 | 0.0625 | -0.1758 | 0.3848 | 0.0583 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.1 | 0.0075 | 0.0075 | 0.0075 | 0.0123 | -0.1957 | 0.3135 | 0.1216 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.2 | 0.0069 | 0.0068 | 0.0068 | -0.0795 | -0.2788 | 0.2154 | 0.2403 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.5 | 0.0062 | 0.0062 | 0.0062 | -0.1657 | -0.3522 | 0.1064 | 0.4221 | not yet: could go either way, run a small live test |

</details>
