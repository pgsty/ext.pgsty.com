---
title: "Single-array summaries"
description: "Compute a count, sum, mean, range endpoints or spread within each row’s SQL array. Each call returns one scalar and can be used directly in a SELECT list."
weight: 110
icon: fa-solid fa-list
draft: true
---

## Summarize the contents of one row {#per-row}

```sql
WITH batches(id,a) AS (
  VALUES ('A', ARRAY[[1,NULL],[3,5]]::integer[]),
         ('B', ARRAY[]::integer[]), ('C', NULL::integer[])
)
SELECT id, agg.array_count(a) AS present, agg.array_sum(a) AS total,
       agg.array_avg(a::float8[]) AS mean, agg.array_min(a) AS smallest,
       agg.array_max(a) AS largest
FROM batches ORDER BY id;
```

```text
A | 3 | 9 | 3 | 1 | 5
B | 0 | NULL | NULL | NULL | NULL
C | NULL | NULL | NULL | NULL | NULL
```

Any dimensionality is accepted. Elements are visited in storage order and SQL NULL elements are skipped. Count includes a non-NULL composite value even if one of its fields is NULL. A wholly NULL argument returns NULL for every array function. Each call uses the current [state memory limit](../getting-started/#memory).

## Choose a population or a sample {#spread}

```sql
WITH batch(a) AS (VALUES (ARRAY[1,3,5,NULL]::float8[]))
SELECT round(agg.array_var_pop(a)::numeric, 3) AS pop_var,
       agg.array_var_samp(a) AS sample_var,
       round(agg.array_stddev_pop(a)::numeric, 3) AS pop_sd,
       agg.array_stddev_samp(a) AS sample_sd
FROM batch;
```

```text
2.667 | 4 | 1.633 | 2
```

## Choose the numeric type before summing {#sum-types}

```sql
WITH batch(a) AS (VALUES (ARRAY[1,2]))
SELECT pg_typeof(agg.array_sum(a::smallint[])) AS smallints,
       pg_typeof(agg.array_sum(a::integer[])) AS integers,
       pg_typeof(agg.array_sum(a::bigint[])) AS bigints,
       pg_typeof(agg.array_sum(a::numeric[])) AS decimals,
       pg_typeof(agg.array_sum(a::real[])) AS reals,
       pg_typeof(agg.array_sum(a::float8[])) AS doubles
FROM batch;
```

```text
bigint | bigint | numeric | numeric | real | double precision
```

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.array_count(a anyarray)` | `bigint` | <span id="array_count"></span>Count non-NULL elements across all dimensions. Empty or all-NULL arrays give zero. |
| `agg.array_sum(a smallint[])` | `bigint` | <span id="array_sum"></span>Sum the non-NULL elements. Integer and numeric inputs retain exact arithmetic in the listed return type. |
| `agg.array_sum(a integer[])` | `bigint` | Sum the non-NULL elements. Integer and numeric inputs retain exact arithmetic in the listed return type. |
| `agg.array_sum(a bigint[])` | `numeric` | Sum the non-NULL elements. Integer and numeric inputs retain exact arithmetic in the listed return type. |
| `agg.array_sum(a numeric[])` | `numeric` | Sum the non-NULL elements. Integer and numeric inputs retain exact arithmetic in the listed return type. |
| `agg.array_sum(a real[])` | `real` | Sum the non-NULL elements. Integer and numeric inputs retain exact arithmetic in the listed return type. |
| `agg.array_sum(a float8[])` | `float8` | Sum the non-NULL elements. Integer and numeric inputs retain exact arithmetic in the listed return type. |
| `agg.array_avg(a float8[])` | `float8` | <span id="array_avg"></span>Arithmetic mean after conversion to double precision. |
| `agg.array_min(a anyarray)` | `anyelement` | <span id="array_min"></span>Smallest non-NULL element under the type ordering and active collation. |
| `agg.array_max(a anyarray)` | `anyelement` | <span id="array_max"></span>Largest non-NULL element under the type ordering and active collation. |
| `agg.array_var_pop(a float8[])` | `float8` | <span id="array_var_pop"></span>Population variance, dividing by the number of observations. |
| `agg.array_var_samp(a float8[])` | `float8` | <span id="array_var_samp"></span>Sample variance, dividing by the count minus one. Requires two observations. |
| `agg.array_stddev_pop(a float8[])` | `float8` | <span id="array_stddev_pop"></span>Population standard deviation, in the unit of each observation. |
| `agg.array_stddev_samp(a float8[])` | `float8` | <span id="array_stddev_samp"></span>Sample standard deviation. Returns NULL for fewer than two observations. |
{.fields meta="type"}
