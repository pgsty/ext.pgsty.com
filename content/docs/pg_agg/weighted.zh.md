---
title: "加权统计"
description: "为每个观测值指定出现次数或测量权重，由此计算加权均值、总体离散程度，或累计权重达到给定比例时的实际样本。"
weight: 70
icon: fa-solid fa-scale-balanced
draft: true
---

## 用出现次数作权重 {#frequency}

一件包裹重 10 公斤，三件重 20 公斤。用两条汇总记录就能求出这四件包裹的均值、方差和离散中位数。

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

## 权重与累计名次 {#weights}

值或权重有一项为 NULL，就跳过这一对。对其余样本，负权重、无穷权重或 NaN 权重都会报错，零权重不参与。没有正权样本时返回 NULL。总体方差用加权离差平方和除以总权重。

给 `1e16`、`1e16 + 2`、`1e16 + 4` 相同的权重，三项到均值的离差分别为 −2、0、2，总体方差为 `8/3`。分组和成对数组两种写法在合并观测值时都保留这些小差异。

离散分位先将样本排序，再取累计权重首次达到门槛的值。比例 0 和 1 分别取正权样本的最小值和最大值。门槛按 `float8` 乘法计算，在舍入边界上，把全部权重等比放大可能改变入选项。正权行的 `q` 须一致且在闭区间 [0, 1] 内。

```sql
SELECT agg.weighted_quantile_disc(x, 1, 0.07) AS unit_weights,
       agg.weighted_quantile_disc(x, 5, 0.07) AS five_copies_each
FROM generate_series(1,100) AS observations(x);
```

```text
8 | 7
```

单位权重的总量是 100，与 0.07 的双精度乘积略大于 7，因此取第 8 项。权重改为 5 后，总量为 500，门槛舍入到 35，累计到值 7 时恰好达到。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.weighted_avg(x float8, w float8)` | `float8` | <span id="weighted_avg"></span>加权和除以总正权重。 |
| `agg.weighted_var_pop(x float8, w float8)` | `float8` | <span id="weighted_var_pop"></span>按样本权重计算相对加权均值的总体方差。 |
| `agg.weighted_stddev_pop(x float8, w float8)` | `float8` | <span id="weighted_stddev_pop"></span>加权总体方差的平方根，单位与观测值相同。 |
| `agg.weighted_quantile_disc(x anyelement, w float8, q float8)` | `anyelement` | <span id="weighted_quantile_disc"></span>在一个或多个累计权重比例上选取实际样本，保留样本值的类型。 |
| `agg.weighted_quantile_disc(x anynonarray, w float8, q float8[])` | `anyarray` | 在一个或多个累计权重比例上选取实际样本，保留样本值的类型。 |
{.fields meta="type"}
