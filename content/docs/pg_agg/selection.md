---
title: "Select rows by key"
description: "Return the value from the earliest or latest row in each group. Supply a count to collect the first or last several values in key order."
weight: 20
icon: fa-solid fa-arrow-down-wide-short
draft: true
---

## Read the first and last status {#events}

Two events share the same timestamp. The event ID provides a stable tie-breaker. The latest event has a NULL status, which is a valid answer. Use a filter when you want the last *known* status.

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

## Keep several values {#top-n}

```sql
WITH readings(seq, value) AS (VALUES (1,8), (2,15), (3,12))
SELECT agg.min_by(value, seq, 2) AS oldest_first,
       agg.max_by(value, seq, 2) AS newest_first
FROM readings;
```

```text
{8,15} | {12,15}
```

A wholly NULL key skips the row. Fields inside a composite key are compared left to right, with NULL fields after non-NULL fields. If unknown timestamps should drop out, add `FILTER (WHERE ts IS NOT NULL)`. A remaining tie can select either row, including at the cutoff.

Keep `n` constant across eligible rows in the group or frame. Zero with candidates returns an empty array. No candidate or a NULL `n` returns NULL. Negative `n` is an error. When fewer than `n` rows qualify, the result contains them all. An indexed lookup with `ORDER BY … LIMIT n` can stop early when you already know the group key.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.min_by(value anyelement, key anycompatible)` | `anyelement` | <span id="min_by"></span>Take the value on the smallest key. An array payload is allowed. |
| `agg.min_by(value anynonarray, key anycompatible, n bigint)` | `anyarray` | Collect up to `n` scalar payloads in ascending key order. |
| `agg.max_by(value anyelement, key anycompatible)` | `anyelement` | <span id="max_by"></span>Take the value on the largest key, including a NULL payload. |
| `agg.max_by(value anynonarray, key anycompatible, n bigint)` | `anyarray` | Collect up to `n` non-array payloads in descending key order. NULL payloads keep their places. |
{.fields meta="type"}
