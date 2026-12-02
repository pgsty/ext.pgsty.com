---
title: "去重与频次"
description: "统计不同值的个数，把值整理成有序去重数组，或找出出现次数最多的一项。三种聚合都可以按组或按窗口帧计算。"
weight: 40
icon: fa-solid fa-list-ol
draft: true
---

## 汇总分类值 {#counts}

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

三者都跳过 NULL。出现次数相同就取当前排序规则下的最小值。去重遵循 PostgreSQL 类型的相等语义。通用类型需要有默认 B-tree 排序，像 `money` 这样缺少默认哈希类的类型也能使用。在排序规则下相等的不同拼写可以返回其中任意一个。顺序有业务含义时应显式指定排序规则。

```sql
SELECT agg.count_distinct(x) AS different,
       agg.set_agg(x) AS members,
       agg.most_common(x) AS mode
FROM (SELECT 1 AS x WHERE false) AS no_rows;
```

```text
0 | NULL | NULL
```

对组合去重可传 `ROW(country, city)`。部分字段为空的复合值仍参与计数。数组作为 `count_distinct` 的实参时，整个数组算一个值。要数一行数组里有多少种元素，使用 [array_count_distinct](../array-distribution/#array_count_distinct)。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.count_distinct(x anyelement)` | `bigint` | <span id="count_distinct"></span>对非空值做精确去重计数，空组或空帧返回 0。 |
| `agg.set_agg(x anynonarray)` | `anyarray` | <span id="set_agg"></span>每种非空值取一个代表，按升序返回数组。空组返回 NULL。 |
| `agg.most_common(x anyelement)` | `anyelement` | <span id="most_common"></span>返回出现最多的非空值。多个值频率并列时选最小值。 |
{.fields meta="type"}
