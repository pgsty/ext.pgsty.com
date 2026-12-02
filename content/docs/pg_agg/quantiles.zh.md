---
title: "分位数、中位数与 MAD"
description: "离散分位返回样本中的原值，连续分位在相邻样本间插值。中位数给出中心位置，中位数绝对偏差（MAD）给出同单位的离散程度。"
weight: 30
icon: fa-solid fa-chart-line
draft: true
---

## 取实际样本或在样本间插值 {#ranks}

偶数个样本的中间位置落在两个观测值之间。一次传入多个分位比例，可以同时取得一组分位数。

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

## 直接计算耗时 {#intervals}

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

跳过空观测值。每组或每个窗口帧的参与行须使用相同的 `q`。比例可以取 0 到 1 的任意有限值，含两端。比例数组的顺序、维度、下界和 NULL 位置都保留。没有有效样本时整个结果为 NULL。

对 `N` 个观测值，离散分位取从 1 开始的第 `greatest(1, ceil(q * N))` 项，乘法使用双精度。连续分位以 0 到 `N−1` 为位置范围作线性插值。数值输入在插值前转成 `float8`，若要保留大整数或十进制样本的原值，使用离散分位。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.quantile_disc(x anyelement, q float8)` | `anyelement` | <span id="quantile_disc"></span>按秩取最先达到指定比例的有序样本。标量比例返回一个原值，数组比例返回对应的样本数组。 |
| `agg.quantile_disc(x anynonarray, q float8[])` | `anyarray` | 按秩取最先达到指定比例的有序样本。标量比例返回一个原值，数组比例返回对应的样本数组。 |
| `agg.quantile_cont(x float8, q float8)` | `float8` | <span id="quantile_cont"></span>对每个比例作线性插值。耗时输入返回 interval，比例数组返回形状相同的结果数组。 |
| `agg.quantile_cont(x float8, q float8[])` | `float8[]` | 对每个比例作线性插值。耗时输入返回 interval，比例数组返回形状相同的结果数组。 |
| `agg.quantile_cont(x interval, q float8)` | `interval` | 对每个比例作线性插值。耗时输入返回 interval，比例数组返回形状相同的结果数组。 |
| `agg.quantile_cont(x interval, q float8[])` | `interval[]` | 对每个比例作线性插值。耗时输入返回 interval，比例数组返回形状相同的结果数组。 |
| `agg.median(x float8)` | `float8` | <span id="median"></span>计算连续 50% 分位数，数值和耗时各有一个重载。 |
| `agg.median(x interval)` | `interval` | 计算连续 50% 分位数，数值和耗时各有一个重载。 |
| `agg.mad(x float8)` | `float8` | <span id="mad"></span>先求中位数，再取各样本与中位数之差的绝对值，最后取这些距离的中位数。缩放系数为 1。 |
{.fields meta="type"}
