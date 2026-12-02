---
title: "FNV 与 FarmHash"
description: "复算 FNV-1、FNV-1a 或 FarmHash 固定的 64 位 Fingerprint64。每种算法均采用规定的初值，可传数据库文本或原始字节。"
weight: 40
icon: fa-solid fa-barcode
draft: true
---

## 核对 foobar 的 FNV 指纹 {#fnv}

```sql
SELECT hash.fnv1_32('foobar') AS fnv1, hash.fnv1a_32('foobar') AS fnv1a,
       to_hex(hash.fnv1_64('foobar')) AS fnv1_64_hex,
       to_hex(hash.fnv1a_64('foobar')) AS fnv1a_64_hex;
```

```text
837857890 | 3214735720 | 340d8765a4dda9c2 | 85944171f73967e8
```

对端从二进制记录读取时，应固定字段序列化规则。下面这条记录含零字节和大于 127 的字节，可用作两端的对照样本。

```sql
WITH wire AS (SELECT decode('00ff', 'hex') AS b)
SELECT hash.fnv1_32(b) AS f1, hash.fnv1a_32(b) AS f1a,
       to_hex(hash.fnv1_64(b)) AS f64, to_hex(hash.fnv1a_64(b)) AS f64a
FROM wire;
```

```text
292984626 | 3531065248 | 8328807b4eb6f12 | 831c907b4ea2b60
```

## 对照 FarmHash Fingerprint64 {#farm}

```sql
SELECT hash.farm_fingerprint64('1footrue') AS fingerprint,
       hash.farm_fingerprint64(convert_to('1footrue', 'UTF8')) AS from_bytes;
```

```text
-1541654101129638711 | -1541654101129638711
```

如果对端文档只写了 FarmHash，应再确认其入口为 `Fingerprint64`。需要分桶时，可把返回的有符号 bigint 直接交给[跳跃一致性哈希](../routing/)。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `hash.fnv1_32(data bytea)` | `bigint` | <span id="fnv1_32"></span>FNV-1，先乘再异或，输出 32 位。 |
| `hash.fnv1_32(data text)` | `bigint` | FNV-1，先乘再异或，输出 32 位。 |
| `hash.fnv1a_32(data bytea)` | `bigint` | <span id="fnv1a_32"></span>FNV-1a，先异或再乘，输出 32 位。 |
| `hash.fnv1a_32(data text)` | `bigint` | FNV-1a，先异或再乘，输出 32 位。 |
| `hash.fnv1_64(data bytea)` | `bigint` | <span id="fnv1_64"></span>64 位 FNV-1，结果存于有符号 bigint。 |
| `hash.fnv1_64(data text)` | `bigint` | 64 位 FNV-1，结果存于有符号 bigint。 |
| `hash.fnv1a_64(data bytea)` | `bigint` | <span id="fnv1a_64"></span>64 位 FNV-1a，结果存于有符号 bigint。 |
| `hash.fnv1a_64(data text)` | `bigint` | 64 位 FNV-1a，结果存于有符号 bigint。 |
| `hash.farm_fingerprint64(data bytea)` | `bigint` | <span id="farm_fingerprint64"></span>按 FarmHash Fingerprint64 约定计算稳定的 64 位指纹。 |
| `hash.farm_fingerprint64(data text)` | `bigint` | 按 FarmHash Fingerprint64 约定计算稳定的 64 位指纹。 |
{.fields meta="type"}
