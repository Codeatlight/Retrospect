# Data checks

Every check below runs as SQL in DuckDB over all 26 million log rows.

## Rows and click rates

| campaign | policy | rows | paper_rows | ctr | paper_ctr | items |
| --- | --- | --- | --- | --- | --- | --- |
| all | random | 1,374,327 | 1,374,327 | 0.0035 | 0.0035 | 80 |
| all | bts | 12,357,200 | 12,168,084 | 0.0050 | 0.0050 | 80 |
| men | random | 452,949 | 452,949 | 0.0051 | 0.0051 | 34 |
| men | bts | 4,077,727 | 4,077,727 | 0.0067 | 0.0067 | 34 |
| women | random | 864,585 | 864,585 | 0.0048 | 0.0048 | 46 |
| women | bts | 7,765,497 | 7,765,497 | 0.0064 | 0.0064 | 46 |

Row counts match the paper except all/bts (+189,116 rows, +1.6%). Click rates still match, so the files look like a slightly later cut of the same logs. The files are used as published. The logs run from 2019-11-24 00:00 to 2019-11-30 23:59 UTC: exactly 7 days.

Rows that repeat another row's time, item, slot and user exactly:

| campaign | policy | repeated_rows |
| --- | --- | --- |
| all | random | 162 |
| all | bts | 2,192 |
| men | random | 81 |
| men | bts | 885 |
| women | random | 137 |
| women | bts | 1,495 |

That is about 0.02% of rows, too few to matter, so they are kept.

## Validity

| bad_click | bad_position | bad_propensity | nulls |
| --- | --- | --- | --- |
| 0 | 0 | 0 | 0 |

Clicks are 0 or 1, positions are 1 to 3, and every logged chance is between 0 and 1.

## Logged chances

Random gives every item the same chance. BTS gives each item a different chance in each slot.

| campaign | policy | position | distinct_chances | min_chance | max_chance |
| --- | --- | --- | --- | --- | --- |
| all | random | 1 | 1 | 0.012500 | 0.012500 |
| all | random | 2 | 1 | 0.012500 | 0.012500 |
| all | random | 3 | 1 | 0.012500 | 0.012500 |
| all | bts | 1 | 16,274 | 0.000010 | 0.954240 |
| all | bts | 2 | 17,517 | 0.000001 | 0.456280 |
| all | bts | 3 | 18,081 | 0.000001 | 0.321105 |
| men | random | 1 | 1 | 0.029412 | 0.029412 |
| men | random | 2 | 1 | 0.029412 | 0.029412 |
| men | random | 3 | 1 | 0.029412 | 0.029412 |
| men | bts | 1 | 15,877 | 0.000005 | 0.725290 |
| men | bts | 2 | 16,038 | 0.000001 | 0.454830 |
| men | bts | 3 | 17,068 | 0.000060 | 0.362220 |
| women | random | 1 | 1 | 0.021739 | 0.021739 |
| women | random | 2 | 1 | 0.021739 | 0.021739 |
| women | random | 3 | 1 | 0.021739 | 0.021739 |
| women | bts | 1 | 17,049 | 0.000001 | 0.962800 |
| women | bts | 2 | 18,145 | 0.000001 | 0.525285 |
| women | bts | 3 | 18,716 | 0.000015 | 0.371510 |

Distinct BTS chances per item and slot:

| campaign | most_chances_per_item_slot |
| --- | --- |
| all | 1,845 |
| men | 1,895 |
| women | 1,895 |

## A hidden encoding problem

Users are described by four hashed features; together they make a user type. With random assignment, every type should appear in both arms at about the same 90/10 split. Most do. But in every campaign one large type appears only in Random, and a different one, with the same share of traffic, appears only in BTS:

| campaign | user_types | random_only_types | random_only_share | bts_only_types | bts_only_share | biggest_random_only | biggest_bts_only |
| --- | --- | --- | --- | --- | --- | --- | --- |
| all | 481 | 7 | 35.4% | 77 | 35.3% | 35.4% | 35.3% |
| men | 425 | 4 | 29.2% | 80 | 29.4% | 29.2% | 29.3% |
| women | 425 | 5 | 22.7% | 74 | 22.8% | 22.7% | 22.8% |

All four hashes differ between the two, yet their traffic shares match to within a fraction of a percent. They are almost certainly the same users, most likely those with no known features, encoded differently in each arm's export. Left alone, any analysis by user type would treat them as two groups and see a fake difference between arms. The `user_type` column used from here on gives both the label `unknown`. The remaining one-arm types are tiny.

## Sample ratio mismatch

If traffic was really split 90/10, the observed split should be close to it. A tiny p-value means the split went wrong somewhere, which would make any comparison suspect.

| campaign | bts_share | chi2 | p_value |
| --- | --- | --- | --- |
| all | 0.8999 | 1.116 | 0.2908 |
| men | 0.9 | 0.0345 | 0.8527 |
| women | 0.8998 | 3.201 | 0.07359 |

By day:

| campaign | day | bts | random | bts_share | p_value | flag |
| --- | --- | --- | --- | --- | --- | --- |
| all | 2019-11-24 | 1,871,061 | 206,619 | 0.9006 | 0.007881 |  |
| all | 2019-11-25 | 1,479,442 | 163,989 | 0.9002 | 0.3572 |  |
| all | 2019-11-26 | 1,611,904 | 179,290 | 0.8999 | 0.6709 |  |
| all | 2019-11-27 | 1,881,508 | 209,738 | 0.8997 | 0.1574 |  |
| all | 2019-11-28 | 2,070,362 | 231,175 | 0.8996 | 0.02483 |  |
| all | 2019-11-29 | 1,799,911 | 200,254 | 0.8999 | 0.5756 |  |
| all | 2019-11-30 | 1,643,012 | 183,262 | 0.8997 | 0.1175 |  |
| men | 2019-11-24 | 706,228 | 77,743 | 0.9008 | 0.0138 |  |
| men | 2019-11-25 | 514,059 | 57,178 | 0.8999 | 0.8107 |  |
| men | 2019-11-26 | 535,772 | 59,136 | 0.9006 | 0.1252 |  |
| men | 2019-11-27 | 598,309 | 66,178 | 0.9004 | 0.2683 |  |
| men | 2019-11-28 | 608,408 | 68,076 | 0.8994 | 0.0831 |  |
| men | 2019-11-29 | 549,149 | 61,643 | 0.8991 | 0.01619 |  |
| men | 2019-11-30 | 565,802 | 62,995 | 0.8998 | 0.6279 |  |
| women | 2019-11-24 | 1,226,891 | 136,787 | 0.8997 | 0.2315 |  |
| women | 2019-11-25 | 925,112 | 103,503 | 0.8994 | 0.035 |  |
| women | 2019-11-26 | 1,018,887 | 112,296 | 0.9007 | 0.009961 |  |
| women | 2019-11-27 | 1,216,520 | 135,964 | 0.8995 | 0.04026 |  |
| women | 2019-11-28 | 1,276,216 | 143,588 | 0.8989 | 6.885e-06 | check |
| women | 2019-11-29 | 1,066,319 | 118,320 | 0.9001 | 0.6594 |  |
| women | 2019-11-30 | 1,035,552 | 114,127 | 0.9007 | 0.008944 |  |

With 21 daily tests, a few small p-values happen by chance, so a day is flagged only below 0.05 / 21 = 0.0024 (a Bonferroni correction). 1 day(s) flagged: women on 2019-11-28. Even there the share stays within 0.11% of 90%, so the split is treated as sound.

## Click rate by slot

| campaign | policy | position | ctr | rows |
| --- | --- | --- | --- | --- |
| all | random | 1 | 0.0035 | 458,005 |
| all | random | 2 | 0.0035 | 458,158 |
| all | random | 3 | 0.0034 | 458,164 |
| all | bts | 1 | 0.0049 | 4,118,481 |
| all | bts | 2 | 0.0050 | 4,119,618 |
| all | bts | 3 | 0.0049 | 4,119,101 |
| men | random | 1 | 0.0054 | 150,936 |
| men | random | 2 | 0.0052 | 151,008 |
| men | random | 3 | 0.0047 | 151,005 |
| men | bts | 1 | 0.0072 | 1,358,878 |
| men | bts | 2 | 0.0070 | 1,359,483 |
| men | bts | 3 | 0.0059 | 1,359,366 |
| women | random | 1 | 0.0048 | 288,137 |
| women | random | 2 | 0.0048 | 288,240 |
| women | random | 3 | 0.0049 | 288,208 |
| women | bts | 1 | 0.0063 | 2,588,139 |
| women | bts | 2 | 0.0063 | 2,588,697 |
| women | bts | 3 | 0.0065 | 2,588,661 |

![BTS share by hour](figures/traffic_share.png)
