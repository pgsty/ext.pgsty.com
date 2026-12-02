---
title: "Distributions within an array"
description: "Find a typical value, count distinct elements, take quantiles, or build a histogram from the elements of one array. Fraction arrays can request several quantiles at once."
weight: 120
icon: fa-solid fa-chart-bar
draft: true
---

## Find a typical value {#typical}

```sql
WITH batch(a) AS (VALUES (ARRAY[1,2,2,9,NULL]::integer[]))
SELECT agg.array_count_distinct(a) AS different,
       agg.array_most_common(a) AS mode,
       agg.array_median(a::float8[]) AS median,
       agg.array_mad(a::float8[]) AS mad
FROM batch;
```

```text
3 | 2 | 2 | 0.5
```

A frequency tie goes to the smallest tied value in the active collation. A non-NULL empty array has zero distinct elements and no mode or median. With valid values, MAD is the median absolute distance from the median.

## Request scalar or shaped quantiles {#fractions}

```sql
WITH batch(a,q) AS (
  VALUES (ARRAY[1,2,10,20], '[0:2]={0.25,NULL,0.75}'::float8[])
)
SELECT agg.array_quantile_disc(a, 0.5) AS observed,
       agg.array_quantile_cont(a::float8[], 0.5) AS interpolated,
       agg.array_quantile_disc(a, q) AS sampled_quartiles,
       agg.array_quantile_cont(a::float8[], q) AS interpolated_quartiles
FROM batch;
```

```text
2 | 6 | [0:2]={1,NULL,10} | [0:2]={1.75,NULL,12.5}
```

The shape of the result follows the fractions array, including its lower bounds and NULL positions. The observations themselves may have any shape. Use [row quantiles](../quantiles/#intervals) to interpolate over an interval column. Array interpolation accepts numeric observations convertible to `float8[]`.

## Read skewness and excess kurtosis {#shape}

```sql
WITH batch(a) AS (VALUES (ARRAY[1,2,3,4]::float8[]))
SELECT round(agg.array_skewness_pop(a)::numeric, 2) AS pop_skew,
       round(agg.array_skewness_samp(a)::numeric, 2) AS sample_skew,
       round(agg.array_kurtosis_pop(a)::numeric, 2) AS pop_excess,
       round(agg.array_kurtosis_samp(a)::numeric, 2) AS sample_excess
FROM batch;
```

```text
0.00 | 0.00 | -1.36 | -1.20
```

Use the same minimum counts, zero-variance and non-finite rules as for [skewness and excess kurtosis](../moments/#interpret).

## Bin one array {#bin}

```sql
SELECT agg.array_histogram(a => ARRAY[-1,0,1,2,4,NULL]::float8[],
                           lo => 0, hi => 4, n => 2) AS buckets;
```

```text
{1,2,1,1}
```

The first and last positions hold the out-of-range counts. The [histogram guide](../histograms/#one-axis) shows which endpoints go in each bucket.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.array_count_distinct(a anyarray)` | `bigint` | <span id="array_count_distinct"></span>Count distinct non-NULL elements, using type equality and collation. |
| `agg.array_most_common(a anyarray)` | `anyelement` | <span id="array_most_common"></span>Most frequent non-NULL element. The smallest tied element wins. |
| `agg.array_median(a float8[])` | `float8` | <span id="array_median"></span>Continuous median of numeric elements. |
| `agg.array_mad(a float8[])` | `float8` | <span id="array_mad"></span>Median absolute deviation from the numeric median, with scale factor 1. |
| `agg.array_quantile_disc(a anyarray, q float8)` | `anyelement` | <span id="array_quantile_disc"></span>Select actual elements at one or several ranks, preserving the input element type. |
| `agg.array_quantile_disc(a anyarray, q float8[])` | `anyarray` | Select actual elements at one or several ranks, preserving the input element type. |
| `agg.array_quantile_cont(a float8[], q float8)` | `float8` | <span id="array_quantile_cont"></span>Interpolate between numeric elements at each fraction. |
| `agg.array_quantile_cont(a float8[], q float8[])` | `float8[]` | Interpolate between numeric elements at each fraction. |
| `agg.array_skewness_pop(a float8[])` | `float8` | <span id="array_skewness_pop"></span>Population skewness of the elements. |
| `agg.array_skewness_samp(a float8[])` | `float8` | <span id="array_skewness_samp"></span>Corrected sample skewness. Requires three non-NULL elements. |
| `agg.array_kurtosis_pop(a float8[])` | `float8` | <span id="array_kurtosis_pop"></span>Population excess kurtosis of the elements, relative to a normal baseline of zero. |
| `agg.array_kurtosis_samp(a float8[])` | `float8` | <span id="array_kurtosis_samp"></span>Corrected sample excess kurtosis. Requires four non-NULL elements. |
| `agg.array_histogram(a float8[], lo float8, hi float8, n integer)` | `bigint[]` | <span id="array_histogram"></span>Count numeric elements in `n` interior buckets plus two out-of-range buckets. |
{.fields meta="type"}
