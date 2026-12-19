# Who does BTS help?

Campaign: all. Each user type has four hashed fields (5, 7, 12 and 11 possible values, shown here as codes like A1 or C3, ranked by traffic) and a click history. Past clicks are rare, so the fields do most of the grouping. K-means on the one-hot fields and history grouped 480 user types into 3 groups, the number with the best silhouette score.

| groups | silhouette |
| --- | --- |
| 3 | 0.108 |
| 4 | 0.075 |
| 5 | 0.060 |
| 6 | 0.073 |
| 7 | 0.066 |

Because each impression went to BTS or Random at random, the lift inside each group is a real causal effect, not a correlation. Intervals group impressions by user type.

| group | user_types | traffic_share | random_ctr | bts_ctr | lift | lift_low | lift_high |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A1 B1 new | 137 | 0.5324 | 0.0033 | 0.0053 | 0.6292 | 0.5715 | 0.6869 |
| Unknown users | 1 | 0.3531 | 0.0038 | 0.0053 | 0.3719 | 0.3232 | 0.4206 |
| A3 B1 new | 342 | 0.1145 | 0.0034 | 0.0024 | -0.2794 | -0.4458 | -0.1130 |

Do the groups really differ? A test of equal lifts gives p = 6.57e-27. The effect clearly differs between groups.

## Does it hold every day?

Lift by day, so one odd day can't drive the result:

| day | A1 B1 new | A3 B1 new | Unknown users |
| --- | --- | --- | --- |
| 2019-11-24 | +56% | +14% | +31% |
| 2019-11-25 | +84% | -35% | +48% |
| 2019-11-26 | +50% | -54% | +33% |
| 2019-11-27 | +92% | -20% | +61% |
| 2019-11-28 | +57% | -33% | +16% |
| 2019-11-29 | +53% | -18% | +35% |
| 2019-11-30 | +58% | -25% | +48% |

For **A3 B1 new** (11% of traffic), BTS lowered clicks on 6 of 7 days. BTS ignores who the user is: it shows every visitor the items that are clicked most overall, which suit most users and not this group. A system that uses the user's fields could fix this; step 4 tries.

![Lift by group](figures/segments.png)
