---
title: "跨行按数组位置聚合"
description: "当每行是一条一维 SQL 数组，且同一位置在各行含义相同时，用 vec_ 聚合跨行计算。结果仍是数组，每个位置保留自己的计数或统计值。"
weight: 100
icon: fa-solid fa-table-cells
draft: true
---

## 把各行同位置的读数放在一起 {#positions}

第一行的下标从 0 开始，第二行从 1 开始。两行的第一个元素都属于第一个通道。结果统一从 1 开始，全为空值的通道计数为 0。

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

参与的数组必须等宽。整条数组为 NULL 时跳过该行。空数组的宽度为 0，一组空数组的结果仍是空数组。整组没有数组参与则返回 NULL。位置上没有有效观测时，除 `vec_count` 返回 0 外，其他统计量在该位置返回 NULL。若要对一行内部求值，见[单数组基础统计](../array-summary/)。

## 逐位置计算离散程度 {#spread}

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

## 逐通道选择最近一次非空值 {#selection}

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

每个位置独立选择，跳过该位置的 NULL 元素。例中两个通道的最新值出自不同行。给每行一个唯一排序键，可固定并列时的选择。

## 给每个通道单配权重 {#weights}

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

每条权重数组都须与值数组等宽。每个位置独立遵循[正权样本规则](../weighted/#weights)。

## 确认求和结果类型 {#sum-types}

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

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.vec_count(a anyarray)` | `bigint[]` | <span id="vec_count"></span>逐位置数非空元素，元素无需可排序。 |
| `agg.vec_sum(a smallint[])` | `bigint[]` | <span id="vec_sum"></span>逐位置求和，结果元素类型与对该类型使用内核 sum 一致。 |
| `agg.vec_sum(a integer[])` | `bigint[]` | 逐位置求和，结果元素类型与对该类型使用内核 sum 一致。 |
| `agg.vec_sum(a bigint[])` | `numeric[]` | 逐位置求和，结果元素类型与对该类型使用内核 sum 一致。 |
| `agg.vec_sum(a numeric[])` | `numeric[]` | 逐位置求和，结果元素类型与对该类型使用内核 sum 一致。 |
| `agg.vec_sum(a real[])` | `real[]` | 逐位置求和，结果元素类型与对该类型使用内核 sum 一致。 |
| `agg.vec_sum(a float8[])` | `float8[]` | 逐位置求和，结果元素类型与对该类型使用内核 sum 一致。 |
| `agg.vec_avg(a float8[])` | `float8[]` | <span id="vec_avg"></span>逐位置对非空读数求算术平均值。 |
| `agg.vec_min(a anyarray)` | `anyarray` | <span id="vec_min"></span>用元素类型的排序规则，逐位置取最小非空值。 |
| `agg.vec_max(a anyarray)` | `anyarray` | <span id="vec_max"></span>用元素类型的排序规则，逐位置取最大非空值。 |
| `agg.vec_min_by(a anyarray, key anycompatible)` | `anyarray` | <span id="vec_min_by"></span>逐位置取有效键最小的行所提供的非空元素。 |
| `agg.vec_max_by(a anyarray, key anycompatible)` | `anyarray` | <span id="vec_max_by"></span>逐位置取有效键最大的行所提供的非空元素。 |
| `agg.vec_var_pop(a float8[])` | `float8[]` | <span id="vec_var_pop"></span>逐位置求总体方差，只有一个有限读数时该位置为 0。 |
| `agg.vec_var_samp(a float8[])` | `float8[]` | <span id="vec_var_samp"></span>逐位置求样本方差，有效读数不足两个的位置为 NULL。 |
| `agg.vec_stddev_pop(a float8[])` | `float8[]` | <span id="vec_stddev_pop"></span>逐位置求总体标准差。 |
| `agg.vec_stddev_samp(a float8[])` | `float8[]` | <span id="vec_stddev_samp"></span>逐位置求样本标准差，该位置至少要有两个有效读数。 |
| `agg.vec_weighted_avg(a float8[], w float8[])` | `float8[]` | <span id="vec_weighted_avg"></span>在每个位置用同行对应位置的权重求加权平均。 |
{.fields meta="type"}
