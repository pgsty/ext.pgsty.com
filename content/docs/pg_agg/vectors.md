---
title: "Aggregate arrays by position"
description: "Use vec_ aggregates when each row holds a one-dimensional SQL array and the same position means the same thing in every row. The result is an array with one statistic per position."
weight: 100
icon: fa-solid fa-table-cells
draft: true
---

## Aggregate corresponding measurements {#positions}

The first row starts at subscript 0 and the second at 1. Both first elements belong to the same channel. The output starts at 1, and the all-NULL channel has a count of zero.

```sql
WITH samples(a) AS (
  VALUES ('[0:2]={1,2,NULL}'::integer[]), (ARRAY[3,NULL,NULL]::integer[])
)
SELECT agg.vec_count(a) AS observed, agg.vec_sum(a) AS total,
       agg.vec_avg(a::float8[]) AS mean
FROM samples;
```

```text
{2,1,0} | {4,2,NULL} | {2,2,NULL}
```

Every participating array must have the same width. A SQL NULL array skips the row. Empty arrays have width zero, so a group of empty arrays returns an empty array. A group with no participating arrays returns NULL. Except for `vec_count`, a position with no observations returns NULL. For a statistic within a single row see [Single-array summaries](../array-summary/).

## Measure spread across rows {#spread}

```sql
WITH samples(a) AS (
  VALUES (ARRAY[0,5,NULL]::float8[]), (ARRAY[2,NULL,NULL]::float8[]),
         (ARRAY[4,NULL,NULL]::float8[])
)
SELECT round((agg.vec_var_pop(a))[1]::numeric, 3) AS channel_one_pop_var,
       agg.vec_var_samp(a) AS sample_variances,
       round((agg.vec_stddev_pop(a))[1]::numeric, 3) AS channel_one_pop_sd,
       agg.vec_stddev_samp(a) AS sample_sds
FROM samples;
```

```text
2.667 | {4,NULL,NULL} | 1.633 | {2,NULL,NULL}
```

## Choose the last known value per channel {#selection}

```sql
WITH states(seq, a) AS (
  VALUES (1, ARRAY['A','red']), (2, ARRAY[NULL,'blue']), (3, ARRAY['C',NULL])
)
SELECT agg.vec_min(a COLLATE "C") AS minima, agg.vec_max(a COLLATE "C") AS maxima,
       agg.vec_min_by(a, seq) AS earliest, agg.vec_max_by(a, seq) AS latest
FROM states;
```

```text
{A,blue} | {C,red} | {A,red} | {C,blue}
```

Each position selects independently and skips its NULL elements. Here the two latest values come from different rows. Give each row a unique key to break ties reproducibly.

## Supply one weight per channel {#weights}

```sql
WITH samples(a, w) AS (
  VALUES (ARRAY[10,10]::float8[], ARRAY[1,0]::float8[]),
         (ARRAY[30,50]::float8[], ARRAY[3,2]::float8[])
)
SELECT agg.vec_weighted_avg(a, w) AS weighted_means FROM samples;
```

```text
{25,50}
```

Match each weight vector to the width of its values. A position follows the [positive-weight rules](../weighted/#weights).

## Preserve the sum type {#sum-types}

```sql
WITH sample(a) AS (VALUES (ARRAY[1,2]))
SELECT pg_typeof(agg.vec_sum(a::smallint[])) AS smallints,
       pg_typeof(agg.vec_sum(a::integer[])) AS integers,
       pg_typeof(agg.vec_sum(a::bigint[])) AS bigints,
       pg_typeof(agg.vec_sum(a::numeric[])) AS decimals,
       pg_typeof(agg.vec_sum(a::real[])) AS reals,
       pg_typeof(agg.vec_sum(a::float8[])) AS doubles
FROM sample;
```

```text
bigint[] | bigint[] | numeric[] | numeric[] | real[] | double precision[]
```

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.vec_count(a anyarray)` | `bigint[]` | <span id="vec_count"></span>Count non-NULL elements at each position. Accepts elements without an ordering. |
| `agg.vec_sum(a smallint[])` | `bigint[]` | <span id="vec_sum"></span>Sum each position with the same result element type as PostgreSQL sum on the element type. |
| `agg.vec_sum(a integer[])` | `bigint[]` | Sum each position with the same result element type as PostgreSQL sum on the element type. |
| `agg.vec_sum(a bigint[])` | `numeric[]` | Sum each position with the same result element type as PostgreSQL sum on the element type. |
| `agg.vec_sum(a numeric[])` | `numeric[]` | Sum each position with the same result element type as PostgreSQL sum on the element type. |
| `agg.vec_sum(a real[])` | `real[]` | Sum each position with the same result element type as PostgreSQL sum on the element type. |
| `agg.vec_sum(a float8[])` | `float8[]` | Sum each position with the same result element type as PostgreSQL sum on the element type. |
| `agg.vec_avg(a float8[])` | `float8[]` | <span id="vec_avg"></span>Return the arithmetic mean of the non-NULL observations at each position. |
| `agg.vec_min(a anyarray)` | `anyarray` | <span id="vec_min"></span>Take the smallest non-NULL element at each position using its type ordering. |
| `agg.vec_max(a anyarray)` | `anyarray` | <span id="vec_max"></span>Take the largest non-NULL element at each position using its type ordering. |
| `agg.vec_min_by(a anyarray, key anycompatible)` | `anyarray` | <span id="vec_min_by"></span>Select the non-NULL element from the smallest eligible key for each position. |
| `agg.vec_max_by(a anyarray, key anycompatible)` | `anyarray` | <span id="vec_max_by"></span>Select the non-NULL element from the largest eligible key for each position. |
| `agg.vec_var_pop(a float8[])` | `float8[]` | <span id="vec_var_pop"></span>Population variance of each position. One finite observation has variance zero. |
| `agg.vec_var_samp(a float8[])` | `float8[]` | <span id="vec_var_samp"></span>Sample variance of each position. A position with fewer than two observations yields NULL. |
| `agg.vec_stddev_pop(a float8[])` | `float8[]` | <span id="vec_stddev_pop"></span>Square root of the population variance for each position. |
| `agg.vec_stddev_samp(a float8[])` | `float8[]` | <span id="vec_stddev_samp"></span>Square root of the sample variance for each position. Requires two observations at that position. |
| `agg.vec_weighted_avg(a float8[], w float8[])` | `float8[]` | <span id="vec_weighted_avg"></span>Weight each element with its matching weight at the same position in its row. |
{.fields meta="type"}
