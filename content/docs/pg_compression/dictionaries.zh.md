---
title: "Zstandard 字典"
description: "同类小记录往往共享字段名和短语。用代表性样本训练一份 Zstandard 字典，并把原始字典字节连同对应的数据长期保存。"
weight: 40
icon: fa-solid fa-book
draft: true
---

## 训练、压缩并用同一字典解压 {#train}

```sql
WITH samples AS (
  SELECT i, convert_to(format('invoice=%s region=%s details=%s',
                              i, i % 7, md5(i::text)), 'UTF8') AS b
  FROM generate_series(1, 500) AS s(i)
), trained AS (
  SELECT compression.zstd_train_dict(b, 8192 ORDER BY i) AS d FROM samples
), packet AS (
  SELECT d, compression.compress('invoice=501 region=4'::bytea, 'zstd', dict => d) AS b
  FROM trained
)
SELECT compression.zstd_dict_id(b) = compression.zstd_dict_id(d) AS matching_id,
       compression.is_valid(b, 'zstd', dict => d) AS valid,
       convert_from(compression.decompress(b, 'zstd', dict => d), 'UTF8') AS payload
FROM packet;
```

```text
t | t | invoice=501 region=4
```

在聚合调用内部写 `ORDER BY`，用能唯一确定顺序的键。样本次序会影响字典内容。同一组尽量取同类记录，语料太少时训练会报错。容量至少为 256 字节，同组每个非 NULL 样本须给出同一非 NULL 容量。NULL 样本跳过，空组或全 NULL 组返回 NULL。

## 使用默认容量 {#capacity}

```sql
WITH samples AS (
  SELECT i, convert_to(format('event=%s trace=%s', i, md5(i::text)), 'UTF8') AS b
  FROM generate_series(1, 500) AS s(i)
)
SELECT compression.zstd_train_dict(b ORDER BY i)
     = compression.zstd_train_dict(b, 112640 ORDER BY i) AS same_dictionary
FROM samples;
```

```text
t
```

## 为每个帧保留字典版本 {#keep}

给每份新字典分配业务版本号，并在压缩行中保存这个版本的引用。重新训练后仍须保留旧字典，备份时两者一起备份。不同字典可能有相同的 32 位 ID，按 ID 可找候选，最终以完整字节确定身份。头部损坏会报错，读出 ID 也只能说明头部可读。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `compression.zstd_train_dict(sample bytea)` | `bytea` | <span id="zstd_train_dict"></span>按给定顺序聚合样本训练字典，默认容量为 112640 字节。 |
| `compression.zstd_train_dict(sample bytea, dict_size integer)` | `bytea` | 按顺序聚合样本，每组指定一个以字节计的容量。 |
| `compression.zstd_dict_id(data bytea)` | `bigint` | <span id="zstd_dict_id"></span>读取格式化字典或 Zstandard 数据帧头中的无符号 ID。帧未声明 ID 时返回 NULL。 |
{.fields meta="type"}
