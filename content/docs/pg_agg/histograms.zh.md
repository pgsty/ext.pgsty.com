---
title: "直方图"
description: "用等宽桶统计一维数据，或把多维坐标点计入最多六个轴的网格。每个轴都保留两端的越界桶，方便区分观测范围内外的数据。"
weight: 80
icon: fa-solid fa-chart-simple
draft: true
---

## 读取一维桶的边界 {#one-axis}

下例从 0 到 4 分两个内部桶。数组的四项依次统计小于 0、[0,2)、[2,4) 以及大于等于 4 的输入。上界 4 进入最后一项。SQL NULL 跳过。升序轴上的 NaN 也进入最后一项。

```sql
WITH points(x) AS (VALUES (-1::float8),(0),(1),(2),(4),('NaN'),(NULL))
SELECT agg.histogram(x, 0, 4, 2) AS buckets,
       (agg.histogram(x, 0, 4, 2))[2:3] AS interior
FROM points;
```

```text
{1,2,1,2} | {2,1}
```

降序轴上，第一项统计大于 `lo` 的值及 NaN，最后一项统计小于等于 `hi` 的值。内部桶含较高的端点。正负无穷按轴的方向分别进入两端的越界桶。

## 按坐标给点分桶 {#grid}

```sql
WITH points(p) AS (
  VALUES (ARRAY[0.25,0.25]::float8[]), (ARRAY[1.25,0.25]::float8[]),
         (ARRAY[NULL,1.25]::float8[])
), grid AS (
  SELECT agg.histogram(p, ARRAY[0,0]::float8[], ARRAY[2,2]::float8[],
                       ARRAY[2,2]) AS h FROM points
)
SELECT array_dims(h) AS shape, h[2:3][2:3] AS interior,
       h[3][2] AS second_x_first_y
FROM grid;
```

```text
[1:4][1:4] | {{1,0},{1,0}} | 1
```

第一个坐标对应结果数组的最外层。点 `p`、两组边界及桶数 `n` 都是一维数组，宽度相等且在 1 到 6 之间。点上任一坐标为 NULL，整点跳过。各轴须有两个不同的有限边界和正整数个内部桶，各参与点使用同一组边界和桶数。

每个轴占 `n + 2` 个位置，每格一个 `bigint` 计数。总格数是各轴长度之积。多轴网格过大时，优先调低每轴的桶数。空组得到 NULL。与 TimescaleDB 同库安装时，写出 `agg.histogram` 以指定目标函数。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.histogram(x float8, lo float8, hi float8, n integer)` | `bigint[]` | <span id="histogram"></span>对一维观测值分桶。结果从下标 1 开始，共 `n + 2` 项。 |
| `agg.histogram(p float8[], lo float8[], hi float8[], n integer[])` | `bigint[]` | 对坐标点分桶。结果的每维长度是该轴的内部桶数加 2。 |
{.fields meta="type"}

对单个数组中的元素分桶，使用 [array_histogram](../array-distribution/#array_histogram)。
