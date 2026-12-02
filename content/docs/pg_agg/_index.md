---
title: "pg_agg"
description: "Compute exact statistics for groups and moving windows in PostgreSQL. Look up a function by name or choose a family by the shape of your data."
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

## Choose the shape of your query {#choose}

Install `pg_agg` in the database and call its functions in the `agg` schema. A grouped aggregate returns one result per group. Add `OVER` to compute a result for every row of a window. Use `vec_` when the same array position across rows denotes the same measurement, and `array_` to summarize the elements of one row.

The following two batches have the same within-row median. Their two channels have different means across the batches.

```sql
WITH batches(id, a) AS (VALUES (1, ARRAY[1,9]), (2, ARRAY[5,5]))
SELECT agg.vec_avg(a::float8[]) AS mean_per_channel,
       array_agg(agg.array_median(a::float8[]) ORDER BY id) AS median_per_batch
FROM batches;
```

```text
{3,7} | {5,5}
```

[Getting started](getting-started/) walks through installation, a grouped query, a moving window and the per-state memory setting. This manual covers the locally validated 0.6.0 source revision (`99ed011`) on PostgreSQL 15–19, with 51 aggregate overloads and 32 array-function overloads. The signatures come from `sql/pg_agg--0.6.0.sql`.

## Aggregates over rows {#aggregates}

| Task | Functions |
| --- | --- |
| [First, latest, or top N by a key](selection/) | [`min_by`](selection/#min_by), [`max_by`](selection/#max_by) |
| [Choose an observed percentile, interpolate it, or measure median deviation](quantiles/) | [`quantile_disc`](quantiles/#quantile_disc), [`quantile_cont`](quantiles/#quantile_cont), [`median`](quantiles/#median), [`mad`](quantiles/#mad) |
| [Count, list or rank distinct categories by frequency](frequency/) | [`count_distinct`](frequency/#count_distinct), [`set_agg`](frequency/#set_agg), [`most_common`](frequency/#most_common) |
| [Measure center and spread after removing extremes](trimmed/) | [`trimmed_avg`](trimmed/#trimmed_avg), [`trimmed_var_pop`](trimmed/#trimmed_var_pop), [`trimmed_var_samp`](trimmed/#trimmed_var_samp), [`trimmed_stddev_pop`](trimmed/#trimmed_stddev_pop), [`trimmed_stddev_samp`](trimmed/#trimmed_stddev_samp) |
| [Measure asymmetry or excess kurtosis](moments/) | [`skewness_pop`](moments/#skewness_pop), [`skewness_samp`](moments/#skewness_samp), [`kurtosis_pop`](moments/#kurtosis_pop), [`kurtosis_samp`](moments/#kurtosis_samp) |
| [Weight observations by counts or importance](weighted/) | [`weighted_avg`](weighted/#weighted_avg), [`weighted_var_pop`](weighted/#weighted_var_pop), [`weighted_stddev_pop`](weighted/#weighted_stddev_pop), [`weighted_quantile_disc`](weighted/#weighted_quantile_disc) |
| [Count values in buckets or coordinates in a grid](histograms/) | [`histogram`](histograms/#histogram) |
| [Calculate an annualized return from dated cash flows](cash-flows/) | [`xirr`](cash-flows/#xirr) |
| [Compute each array position separately across rows](vectors/) | [`vec_count`](vectors/#vec_count), [`vec_sum`](vectors/#vec_sum), [`vec_avg`](vectors/#vec_avg), [`vec_min`](vectors/#vec_min), [`vec_max`](vectors/#vec_max), [`vec_min_by`](vectors/#vec_min_by), [`vec_max_by`](vectors/#vec_max_by), [`vec_var_pop`](vectors/#vec_var_pop), [`vec_var_samp`](vectors/#vec_var_samp), [`vec_stddev_pop`](vectors/#vec_stddev_pop), [`vec_stddev_samp`](vectors/#vec_stddev_samp), [`vec_weighted_avg`](vectors/#vec_weighted_avg) |

## Functions on one array {#arrays}

| Task | Functions |
| --- | --- |
| [Count and summarize the elements of one row](array-summary/) | [`array_count`](array-summary/#array_count), [`array_sum`](array-summary/#array_sum), [`array_avg`](array-summary/#array_avg), [`array_min`](array-summary/#array_min), [`array_max`](array-summary/#array_max), [`array_var_pop`](array-summary/#array_var_pop), [`array_var_samp`](array-summary/#array_var_samp), [`array_stddev_pop`](array-summary/#array_stddev_pop), [`array_stddev_samp`](array-summary/#array_stddev_samp) |
| [Find quantiles, frequent elements or buckets within one array](array-distribution/) | [`array_count_distinct`](array-distribution/#array_count_distinct), [`array_most_common`](array-distribution/#array_most_common), [`array_median`](array-distribution/#array_median), [`array_mad`](array-distribution/#array_mad), [`array_quantile_disc`](array-distribution/#array_quantile_disc), [`array_quantile_cont`](array-distribution/#array_quantile_cont), [`array_skewness_pop`](array-distribution/#array_skewness_pop), [`array_skewness_samp`](array-distribution/#array_skewness_samp), [`array_kurtosis_pop`](array-distribution/#array_kurtosis_pop), [`array_kurtosis_samp`](array-distribution/#array_kurtosis_samp), [`array_histogram`](array-distribution/#array_histogram) |
| [Compute statistics from a pair of arrays](array-weighted/) | [`array_weighted_avg`](array-weighted/#array_weighted_avg), [`array_weighted_var_pop`](array-weighted/#array_weighted_var_pop), [`array_weighted_stddev_pop`](array-weighted/#array_weighted_stddev_pop), [`array_weighted_quantile_disc`](array-weighted/#array_weighted_quantile_disc) |
