---
title: "按键取值"
description: "按排序键取最早或最新记录的值，也可以一次取前几条。适合从事件流中取首个状态、最新备注或最近几次读数。"
weight: 20
icon: fa-solid fa-arrow-down-wide-short
draft: true
---

## 取首条与末条事件的状态 {#events}

下例有两条事件时间相同，用事件编号排定先后。最新一行的状态恰好为空。要找最近一次有值的状态，可在聚合上加 `FILTER`。

```sql
WITH events(ts, id, status) AS (
  VALUES (time '09:00', 1, 'queued'),
         (time '09:05', 2, 'running'),
         (time '09:05', 3, NULL)
)
SELECT agg.min_by(status, ROW(ts,id)) AS first_status,
       agg.max_by(status, ROW(ts,id)) AS last_status,
       agg.max_by(status, ROW(ts,id)) FILTER (WHERE status IS NOT NULL) AS last_known
FROM events;
```

```text
queued | NULL | running
```

## 按键取前几项 {#top-n}

```sql
WITH readings(seq, value) AS (VALUES (1,8), (2,15), (3,12))
SELECT agg.min_by(value, seq, 2) AS oldest_first,
       agg.max_by(value, seq, 2) AS newest_first
FROM readings;
```

```text
{8,15} | {12,15}
```

键整体为 NULL 时跳过该行。复合键从左到右比较，键内的 NULL 字段排在非空字段之后。若时间缺失的事件不参加排名，加上 `FILTER (WHERE ts IS NOT NULL)`。键仍然打平时，胜出行以及截断边界上的入选行都可能有多种答案。

同一组或同一窗口帧的候选行须使用相同的 `n`。有候选且 `n = 0` 得空数组，无候选或 `n` 为 NULL 得 NULL。负数报错。候选少于 `n` 时全部返回。若已知分组键且有匹配索引，按组做 `ORDER BY … LIMIT n` 可以提前结束扫描。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.min_by(value anyelement, key anycompatible)` | `anyelement` | <span id="min_by"></span>取最小键所在行的值，载荷可以是数组。 |
| `agg.min_by(value anynonarray, key anycompatible, n bigint)` | `anyarray` | 按键升序返回至多 `n` 个载荷，载荷可空，类型须为非数组。 |
| `agg.max_by(value anyelement, key anycompatible)` | `anyelement` | <span id="max_by"></span>取最大键所在行的值，胜出行的值可以为 NULL。 |
| `agg.max_by(value anynonarray, key anycompatible, n bigint)` | `anyarray` | 按键降序返回至多 `n` 个非数组载荷，保留入选的空值。 |
{.fields meta="type"}
