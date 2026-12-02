---
title: "偏度与超额峰度"
description: "偏度描述分布的不对称程度。超额峰度用四阶标准化矩衡量分布，正态总体的基准为零。描述手头的整个总体用 pop，从样本估计时可选经校正的 samp。"
weight: 60
icon: fa-solid fa-chart-column
draft: true
---

## 比较四个估计量 {#example}

四个请求中，三次无需重试，一次重试了四次。较大的读数带来正偏度，总体量与样本估计量的差别来自样本量校正。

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

## 怎么读结果 {#interpret}

正偏度表示分布向高值一侧拖尾。用非空样本到均值的距离计算二、三、四阶中心矩 `m2`、`m3`、`m4` 后，总体偏度为 `m3 / m2^1.5`，总体超额峰度为 `m4 / m2^2 − 3`。如果报表使用 Pearson 峰度，在超额峰度上加 3。有限样本全部相等时，四项结果都为 NULL。

样本偏度至少需要三项，样本峰度至少需要四项。先检查非空样本量，数量不足得 NULL。数量已满足时，样本中含 NaN 或无穷大则得 NaN。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.skewness_pop(x float8)` | `float8` | <span id="skewness_pop"></span>总体的三阶标准化中心矩，描述偏斜的方向和程度。 |
| `agg.skewness_samp(x float8)` | `float8` | <span id="skewness_samp"></span>带样本量校正的偏度，至少需要三个非空观测值。 |
| `agg.kurtosis_pop(x float8)` | `float8` | <span id="kurtosis_pop"></span>总体超额峰度。按正态总体为 0 的口径返回。 |
| `agg.kurtosis_samp(x float8)` | `float8` | <span id="kurtosis_samp"></span>带样本量校正的超额峰度，至少需要四个非空观测值。 |
{.fields meta="type"}
