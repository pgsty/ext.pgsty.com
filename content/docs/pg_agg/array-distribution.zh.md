---
title: "单数组的频次、分位与分布"
description: "在一条数组内找众数、数不同值、取分位数，或绘制直方图。需要多个分位数时可一次传入一个比例数组。"
weight: 120
icon: fa-solid fa-chart-bar
draft: true
---

## 找一条数组的典型值 {#typical}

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

出现次数并列时选当前排序规则下的最小值。空数组的不同元素数为 0，众数和中位数均为 NULL。MAD 是各有效元素到中位数的绝对距离的中位数。

## 用单个比例或比例数组求分位 {#fractions}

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

输出形状由比例数组决定，保留其下界和 NULL 位置，输入样本本身可以是任意形状。数组连续分位接受能转成 `float8[]` 的数值数组。要对 interval 耗时列直接插值，见[按行求分位](../quantiles/#intervals)。

## 读取偏度与超额峰度 {#shape}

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

有效样本数、零方差与非有限值的处理与[按行计算的偏度和超额峰度](../moments/#interpret)相同。

## 给数组元素分桶 {#bin}

```sql
SELECT agg.array_histogram(a => ARRAY[-1,0,1,2,4,NULL]::float8[],
                           lo => 0, hi => 4, n => 2) AS buckets;
```

```text
{1,2,1,1}
```

第一项和最后一项为越界桶。各个端点归入哪个桶，见[一维直方图](../histograms/#one-axis)。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.array_count_distinct(a anyarray)` | `bigint` | <span id="array_count_distinct"></span>按元素类型的相等语义和排序规则，对非空元素去重计数。 |
| `agg.array_most_common(a anyarray)` | `anyelement` | <span id="array_most_common"></span>取最常见的非空元素，出现次数相同取最小者。 |
| `agg.array_median(a float8[])` | `float8` | <span id="array_median"></span>数值元素的连续中位数。 |
| `agg.array_mad(a float8[])` | `float8` | <span id="array_mad"></span>数值元素到中位数的绝对距离的中位数，缩放系数为 1。 |
| `agg.array_quantile_disc(a anyarray, q float8)` | `anyelement` | <span id="array_quantile_disc"></span>选取一个或多个秩上的原始元素，保留元素类型。 |
| `agg.array_quantile_disc(a anyarray, q float8[])` | `anyarray` | 选取一个或多个秩上的原始元素，保留元素类型。 |
| `agg.array_quantile_cont(a float8[], q float8)` | `float8` | <span id="array_quantile_cont"></span>按每个比例在相邻数值元素之间作线性插值。 |
| `agg.array_quantile_cont(a float8[], q float8[])` | `float8[]` | 按每个比例在相邻数值元素之间作线性插值。 |
| `agg.array_skewness_pop(a float8[])` | `float8` | <span id="array_skewness_pop"></span>数组内元素的总体偏度。 |
| `agg.array_skewness_samp(a float8[])` | `float8` | <span id="array_skewness_samp"></span>带校正的样本偏度，至少需要三个非空元素。 |
| `agg.array_kurtosis_pop(a float8[])` | `float8` | <span id="array_kurtosis_pop"></span>数组内元素的总体超额峰度，正态总体的基准为 0。 |
| `agg.array_kurtosis_samp(a float8[])` | `float8` | <span id="array_kurtosis_samp"></span>带校正的样本超额峰度，至少需要四个非空元素。 |
| `agg.array_histogram(a float8[], lo float8, hi float8, n integer)` | `bigint[]` | <span id="array_histogram"></span>将数值元素计入 `n` 个内部桶及两端的越界桶。 |
{.fields meta="type"}
