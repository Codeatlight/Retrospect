# A new system: development

Click models are trained on days 1-3 (Random's logs and a 40% sample of BTS's) and judged on Random's logs from day 4. Lift is against BTS as it really ran, estimated the same way on the same rows, with a 95% interval from resampling hours (paired, so shared luck cancels).

**Release rule.** Release only if (1) at least 2% of rows are effectively usable, (2) IPS, SNIPS and DR agree within 15%, and (3) the low end of the lift interval is above zero. Promising but uncertain means a small live test, not a release.

## All campaign

209,738 Random impressions on day 4. BTS's real click rate that day: 0.5103%. BTS estimated by DR from Random's logs: 0.4760%.

| system | IPS | SNIPS | DR | lift_vs_bts | lift_low | lift_high | effective_rows | decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BTS (as it really ran) | 0.0048 | 0.0048 | 0.0048 | 0.0000 | 0.0000 | 0.0000 | 0.1027 |  |
| Random (as it really ran) | 0.0030 | 0.0030 | 0.0030 | -0.3730 | -0.4749 | -0.2295 | 1.0000 |  |
| LightGBM, greedy | 0.0031 | 0.0032 | 0.0033 | -0.3099 | -0.7093 | 0.1656 | 0.0121 | no: too few comparable rows to trust |
| LightGBM, softmax T=0.05 | 0.0066 | 0.0068 | 0.0065 | 0.3677 | -0.2520 | 1.2917 | 0.0178 | no: too few comparable rows to trust |
| LightGBM, softmax T=0.1 | 0.0059 | 0.0060 | 0.0058 | 0.2233 | -0.2399 | 0.8947 | 0.0246 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.2 | 0.0052 | 0.0053 | 0.0051 | 0.0705 | -0.2512 | 0.5599 | 0.0393 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.5 | 0.0045 | 0.0045 | 0.0044 | -0.0744 | -0.2700 | 0.2215 | 0.1169 | not yet: could go either way, run a small live test |
| Neural net, greedy | 0.0034 | 0.0035 | 0.0036 | -0.2509 | -0.6637 | 0.2428 | 0.0121 | no: too few comparable rows to trust |
| Neural net, softmax T=0.05 | 0.0042 | 0.0042 | 0.0041 | -0.1444 | -0.2923 | 0.0134 | 0.0651 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.1 | 0.0045 | 0.0045 | 0.0044 | -0.0786 | -0.2004 | 0.0562 | 0.1283 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.2 | 0.0045 | 0.0045 | 0.0044 | -0.0697 | -0.1833 | 0.0723 | 0.2936 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.5 | 0.0041 | 0.0041 | 0.0041 | -0.1469 | -0.2582 | 0.0146 | 0.5956 | not yet: could go either way, run a small live test |

Carried to the final test: **Neural net, softmax T=0.2**.

## Men campaign

66,178 Random impressions on day 4. BTS's real click rate that day: 0.6216%. BTS estimated by DR from Random's logs: 0.4923%.

| system | IPS | SNIPS | DR | lift_vs_bts | lift_low | lift_high | effective_rows | decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BTS (as it really ran) | 0.0047 | 0.0049 | 0.0049 | 0.0000 | 0.0000 | 0.0000 | 0.1848 |  |
| Random (as it really ran) | 0.0040 | 0.0040 | 0.0040 | -0.1901 | -0.3609 | 0.0490 | 1.0000 |  |
| LightGBM, greedy | 0.0046 | 0.0048 | 0.0050 | 0.0230 | -0.4905 | 0.5100 | 0.0282 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.05 | 0.0021 | 0.0021 | 0.0022 | -0.5465 | -0.8000 | -0.3292 | 0.0356 | no: worse than BTS |
| LightGBM, softmax T=0.1 | 0.0023 | 0.0024 | 0.0025 | -0.4999 | -0.7253 | -0.3100 | 0.0449 | no: worse than BTS |
| LightGBM, softmax T=0.2 | 0.0025 | 0.0026 | 0.0027 | -0.4495 | -0.6063 | -0.3140 | 0.0675 | no: worse than BTS |
| LightGBM, softmax T=0.5 | 0.0032 | 0.0032 | 0.0033 | -0.3383 | -0.4632 | -0.1876 | 0.1946 | no: worse than BTS |
| Neural net, greedy | 0.0067 | 0.0074 | 0.0068 | 0.3805 | -0.6304 | 1.3514 | 0.0267 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.05 | 0.0061 | 0.0063 | 0.0066 | 0.3383 | -0.1266 | 0.9907 | 0.0662 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.1 | 0.0053 | 0.0055 | 0.0056 | 0.1448 | -0.1632 | 0.6232 | 0.1190 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.2 | 0.0047 | 0.0048 | 0.0049 | -0.0119 | -0.2169 | 0.3121 | 0.2566 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.5 | 0.0041 | 0.0041 | 0.0042 | -0.1510 | -0.3032 | 0.0796 | 0.5524 | not yet: could go either way, run a small live test |

Carried to the final test: **Neural net, softmax T=0.05**.

## Women campaign

135,964 Random impressions on day 4. BTS's real click rate that day: 0.6249%. BTS estimated by DR from Random's logs: 0.5601%.

| system | IPS | SNIPS | DR | lift_vs_bts | lift_low | lift_high | effective_rows | decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BTS (as it really ran) | 0.0055 | 0.0057 | 0.0056 | 0.0000 | 0.0000 | 0.0000 | 0.1454 |  |
| Random (as it really ran) | 0.0043 | 0.0043 | 0.0042 | -0.2448 | -0.3913 | -0.0553 | 1.0000 |  |
| LightGBM, greedy | 0.0041 | 0.0041 | 0.0041 | -0.2620 | -0.6677 | 0.2759 | 0.0217 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.05 | 0.0066 | 0.0066 | 0.0065 | 0.1635 | -0.3283 | 0.7853 | 0.0294 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.1 | 0.0067 | 0.0067 | 0.0066 | 0.1756 | -0.2624 | 0.7658 | 0.0392 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.2 | 0.0064 | 0.0065 | 0.0063 | 0.1336 | -0.2311 | 0.6831 | 0.0674 | not yet: could go either way, run a small live test |
| LightGBM, softmax T=0.5 | 0.0060 | 0.0060 | 0.0059 | 0.0475 | -0.2628 | 0.5928 | 0.1987 | not yet: could go either way, run a small live test |
| Neural net, greedy | 0.0034 | 0.0035 | 0.0035 | -0.3771 | -0.7085 | -0.0468 | 0.0212 | no: worse than BTS |
| Neural net, softmax T=0.05 | 0.0064 | 0.0064 | 0.0062 | 0.1118 | -0.3171 | 0.6469 | 0.0358 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.1 | 0.0062 | 0.0062 | 0.0060 | 0.0778 | -0.2617 | 0.5887 | 0.0650 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.2 | 0.0059 | 0.0059 | 0.0057 | 0.0227 | -0.2805 | 0.5360 | 0.1577 | not yet: could go either way, run a small live test |
| Neural net, softmax T=0.5 | 0.0057 | 0.0057 | 0.0055 | -0.0254 | -0.3248 | 0.5237 | 0.3938 | not yet: could go either way, run a small live test |

Carried to the final test: **LightGBM, softmax T=0.2**.
