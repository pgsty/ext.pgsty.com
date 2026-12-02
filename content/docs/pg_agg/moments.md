---
title: "Skewness and excess kurtosis"
description: "Skewness describes asymmetry. Excess kurtosis measures the fourth standardized moment relative to a normal distribution. Choose a population measure for the observed group, or a corrected sample estimator for a sample."
weight: 60
icon: fa-solid fa-chart-column
draft: true
---

## Compare the four estimates {#example}

Three requests needed no retries and one needed four. The larger value produces positive skew. The population and sample estimates differ because the sample correction depends on the number of observations.

```sql
WITH readings(x) AS (VALUES (0), (0), (0), (4))
SELECT round(agg.skewness_pop(x)::numeric, 2) AS pop_skew,
       round(agg.skewness_samp(x)::numeric, 2) AS sample_skew,
       round(agg.kurtosis_pop(x)::numeric, 2) AS pop_excess,
       round(agg.kurtosis_samp(x)::numeric, 2) AS sample_excess
FROM readings;
```

```text
1.15 | 2.00 | -0.67 | 4.00
```

## Interpret the result {#interpret}

Positive skew indicates a longer or heavier right tail. For central moments `m2`, `m3` and `m4` averaged over the non-NULL observations, population skewness is `m3 / m2^1.5` and excess kurtosis is `m4 / m2^2 − 3`. Add 3 if a report uses Pearson kurtosis. A constant finite sample has zero variance and returns NULL for all four statistics.

Sample skewness needs three observations and sample kurtosis needs four. The minimum count is checked first. Once that count is met, a NaN or an infinity in the sample yields NaN. SQL NULL values do not count toward the minimum.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.skewness_pop(x float8)` | `float8` | <span id="skewness_pop"></span>Standardized third central moment of the observed population. |
| `agg.skewness_samp(x float8)` | `float8` | <span id="skewness_samp"></span>Sample skewness with the finite-sample correction. Requires three observations. |
| `agg.kurtosis_pop(x float8)` | `float8` | <span id="kurtosis_pop"></span>Population excess kurtosis. A normal population has value zero. |
| `agg.kurtosis_samp(x float8)` | `float8` | <span id="kurtosis_samp"></span>Corrected sample excess kurtosis. Requires four observations. |
{.fields meta="type"}
