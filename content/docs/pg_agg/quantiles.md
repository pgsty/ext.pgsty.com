---
title: "Quantiles, median and MAD"
description: "Choose an observed value at a given rank, or interpolate between two observations. Median absolute deviation measures spread around the median and retains the input unit."
weight: 30
icon: fa-solid fa-chart-line
draft: true
---

## Pick an observation or interpolate {#ranks}

For an even number of observations the two definitions of the middle can differ. Pass an array of fractions to compute several quantiles in one call.

```sql
WITH readings(ms) AS (VALUES (1), (2), (10), (20), (NULL))
SELECT agg.quantile_disc(ms, 0.5) AS observed,
       agg.quantile_cont(ms, 0.5) AS interpolated,
       agg.median(ms) AS median_ms,
       agg.mad(ms) AS mad_ms
FROM readings;
```

```text
2 | 6 | 6 | 4.5
```

```sql
WITH readings(ms) AS (VALUES (1), (2), (10), (20))
SELECT agg.quantile_disc(ms, '[0:2]={0.25,NULL,0.75}'::float8[]) AS observed,
       agg.quantile_cont(ms, ARRAY[0.25,0.5,0.75]::float8[]) AS interpolated
FROM readings;
```

```text
[0:2]={1,NULL,10} | {1.75,6,12.5}
```

## Measure elapsed time {#intervals}

```sql
WITH waits(t) AS (VALUES (interval '2 minutes'), (interval '8 minutes'))
SELECT agg.median(t) AS middle,
       agg.quantile_cont(t, 0.25) AS first_quartile,
       agg.quantile_cont(t, ARRAY[0.25,0.75]::float8[]) AS quartiles
FROM waits;
```

```text
00:05:00 | 00:03:30 | {00:03:30,00:06:30}
```

Skip NULL observations. Each participating row in a group or window frame must supply the same `q`. Fractions range from 0 through 1, inclusive. An array of fractions retains its order, dimensions, lower bounds and NULL positions. With no observations the entire result is NULL.

For `N` observations the discrete rank is `greatest(1, ceil(q * N))`, using double-precision multiplication. The continuous rank is measured on the zero-based interval from 0 to `N−1`. Numeric inputs to continuous quantiles are converted to `float8`. Use a discrete quantile to preserve a large integer or an exact decimal sample.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.quantile_disc(x anyelement, q float8)` | `anyelement` | <span id="quantile_disc"></span>Return the first ordered observation reaching each requested rank. A scalar fraction selects one input value, an array of fractions returns an array of observations. |
| `agg.quantile_disc(x anynonarray, q float8[])` | `anyarray` | Return the first ordered observation reaching each requested rank. A scalar fraction selects one input value, an array of fractions returns an array of observations. |
| `agg.quantile_cont(x float8, q float8)` | `float8` | <span id="quantile_cont"></span>Linearly interpolate at each fraction. An interval input yields a duration, and an array of fractions yields the corresponding array of results. |
| `agg.quantile_cont(x float8, q float8[])` | `float8[]` | Linearly interpolate at each fraction. An interval input yields a duration, and an array of fractions yields the corresponding array of results. |
| `agg.quantile_cont(x interval, q float8)` | `interval` | Linearly interpolate at each fraction. An interval input yields a duration, and an array of fractions yields the corresponding array of results. |
| `agg.quantile_cont(x interval, q float8[])` | `interval[]` | Linearly interpolate at each fraction. An interval input yields a duration, and an array of fractions yields the corresponding array of results. |
| `agg.median(x float8)` | `float8` | <span id="median"></span>Compute the continuous 50th percentile in the same units as the input. |
| `agg.median(x interval)` | `interval` | Compute the continuous 50th percentile in the same units as the input. |
| `agg.mad(x float8)` | `float8` | <span id="mad"></span>Take the median of the absolute distances from the numeric median, with scale factor 1. |
{.fields meta="type"}
