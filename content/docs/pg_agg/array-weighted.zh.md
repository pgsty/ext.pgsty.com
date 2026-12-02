---
title: "单数组的加权统计"
description: "一行中的值数组和权重数组逐项配对，即可计算加权均值、总体方差、总体标准差以及离散加权分位数。"
weight: 130
icon: fa-solid fa-balance-scale
draft: true
---

## 按存储顺序配对 {#pairing}

下例的值是二维数组，权重是一维数组，两者各有四个元素。按存储顺序配成 (10,1)、(20,3)、(500,0)、(NULL,1)，最后只有前两对参与计算。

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

## 空元素与配对长度 {#inputs}

先检查两条数组的元素总数相等，即使所有观测值都为 NULL 也要等长。维度与下界可以不同。值或权重为 NULL 时跳过该对，零权重不参与。非空观测值配上负权重、NaN 或无穷权重会报错。任一实参整体为 NULL，或没有正权样本时，结果为 NULL。

传入多个分位比例时，结果保留 `q` 的形状。若值和权重分布在多行，使用[按行加权聚合](../weighted/#weights)。若要跨行对每个数组位置单独求加权均值，使用 [vec_weighted_avg](../vectors/#vec_weighted_avg)。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.array_weighted_avg(a float8[], w float8[])` | `float8` | <span id="array_weighted_avg"></span>用对应的正权重计算非空元素的加权均值。 |
| `agg.array_weighted_var_pop(a float8[], w float8[])` | `float8` | <span id="array_weighted_var_pop"></span>各元素到加权均值的加权离差平方和，除以总正权重。 |
| `agg.array_weighted_stddev_pop(a float8[], w float8[])` | `float8` | <span id="array_weighted_stddev_pop"></span>返回数组内加权总体方差的平方根。 |
| `agg.array_weighted_quantile_disc(a anyarray, w float8[], q float8)` | `anyelement` | <span id="array_weighted_quantile_disc"></span>按一个或多个累计权重门槛选取实际元素，保留元素类型。 |
| `agg.array_weighted_quantile_disc(a anyarray, w float8[], q float8[])` | `anyarray` | 按一个或多个累计权重门槛选取实际元素，保留元素类型。 |
{.fields meta="type"}
