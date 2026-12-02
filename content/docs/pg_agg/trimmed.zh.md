---
title: "截尾统计"
description: "先从有序样本的两端去掉指定比例，再计算均值、方差或标准差。只有一端有异常值时，可以把另一端的截尾比例设为 0。"
weight: 50
icon: fa-solid fa-scissors
draft: true
---

## 去掉两端的极端读数 {#latency}

五个读数，左右各截去 20%，剩下 2、4、6，均值为 4。总体方差把离差平方和除以 3，样本方差除以 2。

```sql
WITH measurements(x) AS (VALUES (0), (2), (4), (6), (100))
SELECT agg.trimmed_avg(x, .2, .2) AS mean,
       round(agg.trimmed_var_pop(x, .2, .2)::numeric, 3) AS pop_var,
       agg.trimmed_var_samp(x, .2, .2) AS sample_var,
       round(agg.trimmed_stddev_pop(x, .2, .2)::numeric, 3) AS pop_sd,
       agg.trimmed_stddev_samp(x, .2, .2) AS sample_sd
FROM measurements;
```

```text
4 | 2.667 | 4 | 1.633 | 2
```

## 如何设置两端比例 {#cutoffs}

设非空值有 `N` 个，左端去掉 `floor(N * cut_low)` 项，右端去掉 `floor(N * cut_high)` 项。组太小时可能一项也不去掉。乘法使用 `float8`，100 项乘 0.29 后向下取整为 28。两端比例都须有限且非负，在参与行间保持一致，二者之和须小于 1。

保留下来的样本为空时返回 NULL。只保留一个有限值时，总体方差和总体标准差为 0，两个样本估计均为 NULL。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.trimmed_avg(x float8, cut_low float8, cut_high float8)` | `float8` | <span id="trimmed_avg"></span>对保留下来的样本求算术平均值。 |
| `agg.trimmed_var_pop(x float8, cut_low float8, cut_high float8)` | `float8` | <span id="trimmed_var_pop"></span>对剩余的 N 项按 N 作分母求总体方差。 |
| `agg.trimmed_var_samp(x float8, cut_low float8, cut_high float8)` | `float8` | <span id="trimmed_var_samp"></span>对剩余的 N 项按 N−1 作分母求样本方差，至少需要两项。 |
| `agg.trimmed_stddev_pop(x float8, cut_low float8, cut_high float8)` | `float8` | <span id="trimmed_stddev_pop"></span>截尾后总体方差的平方根，单位与输入一致。 |
| `agg.trimmed_stddev_samp(x float8, cut_low float8, cut_high float8)` | `float8` | <span id="trimmed_stddev_samp"></span>截尾后样本方差的平方根，至少需要两项。 |
{.fields meta="type"}
