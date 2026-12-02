---
title: "跳跃一致性分桶"
description: "把稳定的 64 位键映射到连续编号的桶。扩容时在末尾加桶并保留原编号，只有落到新桶中的键需要搬迁。"
weight: 70
icon: fa-solid fa-shuffle
draft: true
---

## 为整数键或文本键选桶 {#bucket}

```sql
SELECT hash.jump_consistent(256, 1024) AS bucket_for_256,
       hash.jump_consistent(hash.farm_fingerprint64('account-42'), 16) AS account_bucket;
```

```text
520 | 11
```

桶号在 0 到 `num_buckets - 1` 之间。负的 `bigint` 也是合法的 64 位键。只有一个桶时一律返回 0，桶数为零或负数时报错。用文本账号分片时，所有写端应固定同一种输入编码和指纹算法。

## 核对加桶后哪些键需要移动 {#growth}

```sql
WITH assignments AS (
  SELECT hash.jump_consistent(k, 16) AS old_bucket,
         hash.jump_consistent(k, 17) AS new_bucket
  FROM generate_series(1, 1000) AS keys(k)
)
SELECT bool_and(new_bucket = old_bucket OR new_bucket = 16) AS grows_at_end,
       count(*) FILTER (WHERE new_bucket <> old_bucket) AS moved
FROM assignments;
```

```text
t | 56
```

把桶号到物理分片的映射单独保存。已有桶换了编号，即使某个键算出的桶号没变，它也可能被路由到另一台机器。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `hash.jump_consistent(key bigint, num_buckets integer)` | `integer` | <span id="jump_consistent"></span>使用键的全部 64 位与正的桶数，返回从零开始的桶号。 |
{.fields meta="type"}
