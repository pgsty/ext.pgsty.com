---
title: "单数组基础统计"
description: "对一行内的 SQL 数组求计数、总和、均值、极值、方差或标准差。每次调用返回一个标量，可以直接放在 SELECT 列表中。"
weight: 110
icon: fa-solid fa-list
draft: true
---

## 统计单行数组里的元素 {#per-row}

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

数组可以有多维，按存储顺序遍历并跳过 NULL 元素。复合元素只要整体非空就计数，即使其中某个字段为 NULL。任一实参整体为 NULL 时，这些数组函数都返回 NULL。每次调用使用当前的[状态内存上限](../getting-started/#memory)。

## 数组内的总体与样本 {#spread}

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

## 按输入类型选择求和精度 {#sum-types}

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

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.array_count(a anyarray)` | `bigint` | <span id="array_count"></span>统计所有维度上的非空元素数。空数组或全为 NULL 的数组得 0。 |
| `agg.array_sum(a smallint[])` | `bigint` | <span id="array_sum"></span>累加非空元素，整数和 numeric 按所列返回类型精确求和。 |
| `agg.array_sum(a integer[])` | `bigint` | 累加非空元素，整数和 numeric 按所列返回类型精确求和。 |
| `agg.array_sum(a bigint[])` | `numeric` | 累加非空元素，整数和 numeric 按所列返回类型精确求和。 |
| `agg.array_sum(a numeric[])` | `numeric` | 累加非空元素，整数和 numeric 按所列返回类型精确求和。 |
| `agg.array_sum(a real[])` | `real` | 累加非空元素，整数和 numeric 按所列返回类型精确求和。 |
| `agg.array_sum(a float8[])` | `float8` | 累加非空元素，整数和 numeric 按所列返回类型精确求和。 |
| `agg.array_avg(a float8[])` | `float8` | <span id="array_avg"></span>将元素按双精度计算算术平均。 |
| `agg.array_min(a anyarray)` | `anyelement` | <span id="array_min"></span>按元素类型及当前排序规则求最小非空值。 |
| `agg.array_max(a anyarray)` | `anyelement` | <span id="array_max"></span>按元素类型及当前排序规则求最大非空值。 |
| `agg.array_var_pop(a float8[])` | `float8` | <span id="array_var_pop"></span>总体方差，以有效观测值的个数作分母。 |
| `agg.array_var_samp(a float8[])` | `float8` | <span id="array_var_samp"></span>样本方差，以有效个数减一作分母，至少需要两个观测值。 |
| `agg.array_stddev_pop(a float8[])` | `float8` | <span id="array_stddev_pop"></span>总体标准差，结果单位与原始数据一致。 |
| `agg.array_stddev_samp(a float8[])` | `float8` | <span id="array_stddev_samp"></span>样本标准差，不足两个有效观测值时得 NULL。 |
{.fields meta="type"}
