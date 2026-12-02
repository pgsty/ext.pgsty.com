---
title: "Weighted statistics within an array"
description: "Pair an array of observations with an array of weights in the same row. Compute a weighted mean, population variance or standard deviation, and weighted discrete quantiles."
weight: 130
icon: fa-solid fa-balance-scale
draft: true
---

## Pair the elements in storage order {#pairing}

The example stores values in a two-dimensional array and weights in a one-dimensional array. Both have four elements. The pairs are (10,1), (20,3), (500,0) and (NULL,1), so only the first two contribute.

```sql
WITH batch(a,w) AS (
  VALUES (ARRAY[[10,20],[500,NULL]]::float8[], '[0:3]={1,3,0,1}'::float8[])
)
SELECT agg.array_weighted_avg(a,w) AS mean,
       agg.array_weighted_var_pop(a,w) AS variance,
       round(agg.array_weighted_stddev_pop(a,w)::numeric, 3) AS sd,
       agg.array_weighted_quantile_disc(a,w,0.5) AS median,
       agg.array_weighted_quantile_disc(a,w,ARRAY[0,0.25,0.5,1]::float8[]) AS ranks
FROM batch;
```

```text
17.5 | 18.75 | 4.330 | 20 | {10,10,20,20}
```

## Handle missing observations {#inputs}

The arrays must contain the same total number of elements, even when all observations are NULL. Their dimensions and lower bounds may differ. A NULL value or a NULL weight skips that pair. Zero weights are ignored. A negative or non-finite weight paired with a non-NULL observation is an error. A wholly NULL argument or no positive-weight observations yields NULL.

For several fractions the quantile result preserves the shape of `q`. To weight observations from many rows, use the [weighted aggregates](../weighted/#weights). To compute one weighted mean per array position across rows, use [vec_weighted_avg](../vectors/#vec_weighted_avg).

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.array_weighted_avg(a float8[], w float8[])` | `float8` | <span id="array_weighted_avg"></span>Mean of the non-NULL elements with positive matching weights. |
| `agg.array_weighted_var_pop(a float8[], w float8[])` | `float8` | <span id="array_weighted_var_pop"></span>Weighted squared deviations from the weighted mean, divided by total positive weight. |
| `agg.array_weighted_stddev_pop(a float8[], w float8[])` | `float8` | <span id="array_weighted_stddev_pop"></span>Square root of the weighted population variance. |
| `agg.array_weighted_quantile_disc(a anyarray, w float8[], q float8)` | `anyelement` | <span id="array_weighted_quantile_disc"></span>Select actual elements at one or more cumulative weight thresholds, preserving element type. |
| `agg.array_weighted_quantile_disc(a anyarray, w float8[], q float8[])` | `anyarray` | Select actual elements at one or more cumulative weight thresholds, preserving element type. |
{.fields meta="type"}
