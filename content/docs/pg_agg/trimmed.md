---
title: "Trimmed statistics"
description: "Remove a fraction from each end of a sorted group before measuring its center or spread. Use different cutoffs when outliers occur at just one end."
weight: 50
icon: fa-solid fa-scissors
draft: true
---

## Remove two extremes {#latency}

With five readings and a cutoff of 0.2 at each end, 2, 4 and 6 remain. Their mean is 4. The population variance divides the sum of squared deviations by 3, and the sample variance divides by 2.

```sql
WITH measurements(x) AS (VALUES (0), (2), (4), (6), (100))
SELECT agg.trimmed_avg(x, .2, .2) AS mean,
       round(agg.trimmed_var_pop(x, .2, .2)::numeric, 3) AS pop_var,
       agg.trimmed_var_samp(x, .2, .2) AS sample_var,
       round(agg.trimmed_stddev_pop(x, .2, .2)::numeric, 3) AS pop_sd,
       agg.trimmed_stddev_samp(x, .2, .2) AS sample_sd
FROM measurements;
```

```text
4 | 2.667 | 4 | 1.633 | 2
```

## Choose the cutoffs {#cutoffs}

For `N` non-NULL values, discard `floor(N * cut_low)` at the low end and `floor(N * cut_high)` at the high end. A small group may lose zero rows. Multiplication uses `float8`, so 100 values with a low cutoff of 0.29 discard 28. Both cutoffs must be finite and nonnegative, constant over participating rows, and their sum must be less than one.

An empty retained sample returns NULL. With one retained finite value, the population variance and standard deviation are zero and both sample estimates are NULL.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.trimmed_avg(x float8, cut_low float8, cut_high float8)` | `float8` | <span id="trimmed_avg"></span>Arithmetic mean of the retained values. |
| `agg.trimmed_var_pop(x float8, cut_low float8, cut_high float8)` | `float8` | <span id="trimmed_var_pop"></span>Population variance of the retained values. |
| `agg.trimmed_var_samp(x float8, cut_low float8, cut_high float8)` | `float8` | <span id="trimmed_var_samp"></span>Sample variance of the retained values. Requires at least two. |
| `agg.trimmed_stddev_pop(x float8, cut_low float8, cut_high float8)` | `float8` | <span id="trimmed_stddev_pop"></span>Square root of the trimmed population variance, in the original unit. |
| `agg.trimmed_stddev_samp(x float8, cut_low float8, cut_high float8)` | `float8` | <span id="trimmed_stddev_samp"></span>Square root of the trimmed sample variance. Requires at least two values. |
{.fields meta="type"}
