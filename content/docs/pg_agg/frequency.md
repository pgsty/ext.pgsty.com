---
title: "Distinct values and frequency"
description: "Count distinct observations, collect them in order, or choose the most frequent value. Each aggregate also works over a window frame."
weight: 40
icon: fa-solid fa-list-ol
draft: true
---

## Summarize categories {#counts}

```sql
WITH colors(x) AS (VALUES ('red'), ('blue'), ('red'), ('blue'), (NULL))
SELECT agg.count_distinct(x) AS different,
       agg.set_agg(x COLLATE "C") AS colors,
       agg.most_common(x COLLATE "C") AS mode
FROM colors;
```

```text
2 | {blue,red} | blue
```

All three skip NULL observations. Equal frequencies go to the smallest value under the active collation. Distinctness uses PostgreSQL type equality. The generic value type needs a default B-tree ordering, and a type such as `money` can be used even without a default hash class. If two spellings compare equal, either spelling may represent them. Qualify the collation when output order matters.

```sql
SELECT agg.count_distinct(x) AS different,
       agg.set_agg(x) AS members,
       agg.most_common(x) AS mode
FROM (SELECT 1 AS x WHERE false) AS no_rows;
```

```text
0 | NULL | NULL
```

To count distinct pairs, pass a row such as `ROW(country, city)`. A composite with a NULL field is still one input. An array passed to `count_distinct` is also one value. To count distinct *elements within* an array, use [array_count_distinct](../array-distribution/#array_count_distinct).

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.count_distinct(x anyelement)` | `bigint` | <span id="count_distinct"></span>Count distinct non-NULL values, including in a moving frame. An empty frame returns zero. |
| `agg.set_agg(x anynonarray)` | `anyarray` | <span id="set_agg"></span>Return one representative of each non-NULL value, sorted ascending. An empty group returns NULL. |
| `agg.most_common(x anyelement)` | `anyelement` | <span id="most_common"></span>Return the most frequent non-NULL value. A frequency tie goes to the smallest value. |
{.fields meta="type"}
