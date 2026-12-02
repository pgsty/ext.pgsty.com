---
title: "Histograms"
description: "Count observations in equal-width buckets along one axis or a grid of up to six axes. Underflow and overflow buckets keep out-of-range observations visible."
weight: 80
icon: fa-solid fa-chart-simple
draft: true
---

## Read the bucket boundaries {#one-axis}

With bounds 0 and 4 and two interior buckets, the four array positions count values below 0, in [0,2), in [2,4), and at or above 4. The upper endpoint goes into the last position. SQL NULL is skipped, and NaN goes into that last position on an ascending axis.

```sql
WITH points(x) AS (VALUES (-1::float8),(0),(1),(2),(4),('NaN'),(NULL))
SELECT agg.histogram(x, 0, 4, 2) AS buckets,
       (agg.histogram(x, 0, 4, 2))[2:3] AS interior
FROM points;
```

```text
{1,2,1,2} | {2,1}
```

For descending bounds, the first bucket counts values above `lo` and NaN. The last counts values at or below `hi`. Each interior bucket includes its higher endpoint. Infinities follow the axis direction into the appropriate overflow or underflow bucket.

## Count points on a grid {#grid}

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

The first coordinate indexes the outer dimension. The inputs `p`, `lo`, `hi` and `n` are one-dimensional vectors of equal length, from 1 through 6. Any NULL coordinate skips that entire point. Each axis needs two distinct finite bounds and a positive integer bucket count. Keep the bounds and counts constant across participating points.

Each axis consumes `n + 2` positions, each holding a `bigint`. The product of the axis lengths determines the size. Halving the bucket count on several axes can save much more space than changing the state limit. An empty group returns NULL. Use the schema-qualified name when TimescaleDB is installed alongside this extension.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.histogram(x float8, lo float8, hi float8, n integer)` | `bigint[]` | <span id="histogram"></span>Count scalar values along one axis. The result has `n + 2` elements with lower bound 1. |
| `agg.histogram(p float8[], lo float8[], hi float8[], n integer[])` | `bigint[]` | Count points on a grid. The size of dimension `i` is its interior count plus two. |
{.fields meta="type"}

For a histogram over the elements of one array, use [array_histogram](../array-distribution/#array_histogram).
