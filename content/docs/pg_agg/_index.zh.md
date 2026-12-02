---
title: "pg_agg"
description: "在 PostgreSQL 中对分组、滑动窗口和数组计算精确统计量。可以从具体问题入手，也可以按函数名查签名、用法和示例。"
weight: 40
icon: fa-solid fa-calculator
draft: true
linkTitle: pg_agg
sidebar_root_for: self
no_list: true
menus:
  main:
    identifier: docs-pg-agg
    parent: docs
    weight: 40
    params:
      icon: fa-solid fa-calculator
---

## 先看一行代表什么 {#choose}

安装名是 `pg_agg`，SQL 使用 `agg` 模式。多行汇成一个值，用分组聚合。每行都要得到自己窗口内的值，加 `OVER`。如果一行中装着一组读数，跨行按通道统计用 `vec_`，只计算本行各元素用 `array_`。

下面两批读数恰好具有相同的批内中位数。跨批逐通道求均值，却得到两个不同的值。

```sql
WITH batches(id, a) AS (VALUES (1, ARRAY[1,9]), (2, ARRAY[5,5]))
SELECT agg.vec_avg(a::float8[]) AS mean_per_channel,
       array_agg(agg.array_median(a::float8[]) ORDER BY id) AS median_per_batch
FROM batches;
```

```text
{3,7} | {5,5}
```

从[快速上手](getting-started/)可以跑通安装、首次分组、滑动窗口和内存设置。本手册对应已在 PostgreSQL 15–19 验收的 0.6.0 本地源码（`99ed011`），覆盖 51 个聚合签名和 32 个数组函数签名。

## 跨行聚合 {#aggregates}

| 想解决的问题 | 函数 |
| --- | --- |
| [按键取最早、最新或前 N 条](selection/) | [`min_by`](selection/#min_by)、[`max_by`](selection/#max_by) |
| [选取分位、插值或计算中位数绝对偏差](quantiles/) | [`quantile_disc`](quantiles/#quantile_disc)、[`quantile_cont`](quantiles/#quantile_cont)、[`median`](quantiles/#median)、[`mad`](quantiles/#mad) |
| [精确去重、列出不同值或求众数](frequency/) | [`count_distinct`](frequency/#count_distinct)、[`set_agg`](frequency/#set_agg)、[`most_common`](frequency/#most_common) |
| [剔除两端极值后计算均值和离散程度](trimmed/) | [`trimmed_avg`](trimmed/#trimmed_avg)、[`trimmed_var_pop`](trimmed/#trimmed_var_pop)、[`trimmed_var_samp`](trimmed/#trimmed_var_samp)、[`trimmed_stddev_pop`](trimmed/#trimmed_stddev_pop)、[`trimmed_stddev_samp`](trimmed/#trimmed_stddev_samp) |
| [测量偏斜程度与超额峰度](moments/) | [`skewness_pop`](moments/#skewness_pop)、[`skewness_samp`](moments/#skewness_samp)、[`kurtosis_pop`](moments/#kurtosis_pop)、[`kurtosis_samp`](moments/#kurtosis_samp) |
| [按观测次数或权重汇总](weighted/) | [`weighted_avg`](weighted/#weighted_avg)、[`weighted_var_pop`](weighted/#weighted_var_pop)、[`weighted_stddev_pop`](weighted/#weighted_stddev_pop)、[`weighted_quantile_disc`](weighted/#weighted_quantile_disc) |
| [对数值或多维坐标分桶](histograms/) | [`histogram`](histograms/#histogram) |
| [按实际日期计算年化收益率](cash-flows/) | [`xirr`](cash-flows/#xirr) |
| [跨行分别统计每个数组位置](vectors/) | [`vec_count`](vectors/#vec_count)、[`vec_sum`](vectors/#vec_sum)、[`vec_avg`](vectors/#vec_avg)、[`vec_min`](vectors/#vec_min)、[`vec_max`](vectors/#vec_max)、[`vec_min_by`](vectors/#vec_min_by)、[`vec_max_by`](vectors/#vec_max_by)、[`vec_var_pop`](vectors/#vec_var_pop)、[`vec_var_samp`](vectors/#vec_var_samp)、[`vec_stddev_pop`](vectors/#vec_stddev_pop)、[`vec_stddev_samp`](vectors/#vec_stddev_samp)、[`vec_weighted_avg`](vectors/#vec_weighted_avg) |

## 单行数组函数 {#arrays}

| 想解决的问题 | 函数 |
| --- | --- |
| [统计单行数组的元素数量、总和与离散程度](array-summary/) | [`array_count`](array-summary/#array_count)、[`array_sum`](array-summary/#array_sum)、[`array_avg`](array-summary/#array_avg)、[`array_min`](array-summary/#array_min)、[`array_max`](array-summary/#array_max)、[`array_var_pop`](array-summary/#array_var_pop)、[`array_var_samp`](array-summary/#array_var_samp)、[`array_stddev_pop`](array-summary/#array_stddev_pop)、[`array_stddev_samp`](array-summary/#array_stddev_samp) |
| [在单个数组中求频次、分位与分布](array-distribution/) | [`array_count_distinct`](array-distribution/#array_count_distinct)、[`array_most_common`](array-distribution/#array_most_common)、[`array_median`](array-distribution/#array_median)、[`array_mad`](array-distribution/#array_mad)、[`array_quantile_disc`](array-distribution/#array_quantile_disc)、[`array_quantile_cont`](array-distribution/#array_quantile_cont)、[`array_skewness_pop`](array-distribution/#array_skewness_pop)、[`array_skewness_samp`](array-distribution/#array_skewness_samp)、[`array_kurtosis_pop`](array-distribution/#array_kurtosis_pop)、[`array_kurtosis_samp`](array-distribution/#array_kurtosis_samp)、[`array_histogram`](array-distribution/#array_histogram) |
| [对一行中的值数组和权重数组做配对统计](array-weighted/) | [`array_weighted_avg`](array-weighted/#array_weighted_avg)、[`array_weighted_var_pop`](array-weighted/#array_weighted_var_pop)、[`array_weighted_stddev_pop`](array-weighted/#array_weighted_stddev_pop)、[`array_weighted_quantile_disc`](array-weighted/#array_weighted_quantile_disc) |

函数签名取自扩展源码的 `sql/pg_agg--0.6.0.sql`。站内工程文档可从[中文规格目录](/zh/spec/)查阅。
