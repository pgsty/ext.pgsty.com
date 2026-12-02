---
title: "Weighted statistics"
description: "Give each observation a frequency or a positive measurement weight. Compute a weighted mean, population spread or an observed value at a cumulative weight threshold."
weight: 70
icon: fa-solid fa-scale-balanced
draft: true
---

## Use counts as weights {#frequency}

Suppose one parcel weighs 10 kg and three weigh 20 kg. The mean, variance and median can be computed from the two rows without expanding the counts.

```sql
WITH parcels(kg, pieces) AS (VALUES (10,1), (20,3), (500,0))
SELECT agg.weighted_avg(kg, pieces) AS mean_kg,
       agg.weighted_var_pop(kg, pieces) AS variance,
       round(agg.weighted_stddev_pop(kg, pieces)::numeric, 3) AS sd_kg,
       agg.weighted_quantile_disc(kg, pieces, 0.5) AS median_kg,
       agg.weighted_quantile_disc(kg, pieces, ARRAY[0,0.25,0.5,1]::float8[]) AS ranks
FROM parcels;
```

```text
17.5 | 18.75 | 4.330 | 20 | {10,10,20,20}
```

## Choose valid weights {#weights}

A NULL observation or weight skips the pair. For the remaining pairs, a negative, infinite or NaN weight raises an error. Zero weight contributes nothing. No positive-weight observations yields NULL. The population variance divides the weighted sum of squared deviations by the sum of weights.

With unit weights, the three values `1e16`, `1e16 + 2` and `1e16 + 4` have population variance `8/3`. Their deviations from the mean are −2, 0 and 2. The aggregate and paired-array functions retain the small differences when combining observations.

For a discrete quantile, sort the observations and take the first value whose cumulative weight reaches the threshold. Fractions 0 and 1 select the smallest and largest positive-weight observations. The threshold uses `float8` multiplication, so at an exact rank boundary rescaling all weights can change the selected observation. Keep `q` fixed across positive-weight rows and within [0, 1].

```sql
SELECT agg.weighted_quantile_disc(x, 1, 0.07) AS unit_weights,
       agg.weighted_quantile_disc(x, 5, 0.07) AS five_copies_each
FROM generate_series(1,100) AS observations(x);
```

```text
8 | 7
```

With unit weights, the binary product of 0.07 and 100 is just above 7. With five copies of each observation, the product rounds to exactly 35, reached at value 7.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.weighted_avg(x float8, w float8)` | `float8` | <span id="weighted_avg"></span>Divide the weighted sum by the total positive weight. |
| `agg.weighted_var_pop(x float8, w float8)` | `float8` | <span id="weighted_var_pop"></span>Population variance around the weighted mean, using total weight as the denominator. |
| `agg.weighted_stddev_pop(x float8, w float8)` | `float8` | <span id="weighted_stddev_pop"></span>Square root of weighted population variance, in the unit of the observation. |
| `agg.weighted_quantile_disc(x anyelement, w float8, q float8)` | `anyelement` | <span id="weighted_quantile_disc"></span>Select observed values at one or several cumulative weight fractions. The result preserves the input value type. |
| `agg.weighted_quantile_disc(x anynonarray, w float8, q float8[])` | `anyarray` | Select observed values at one or several cumulative weight fractions. The result preserves the input value type. |
{.fields meta="type"}
