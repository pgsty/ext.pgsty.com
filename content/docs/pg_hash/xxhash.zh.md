---
title: "xxHash 指纹"
description: "用 XXH32、XXH64 或 XXH3 重算非密码学指纹。即使输出同为 64 位，变体和种子的选择也会改变结果。"
weight: 20
icon: fa-solid fa-fingerprint
draft: true
---

## 对照空输入的标准值 {#vectors}

```sql
SELECT hash.xxh32(''::text) AS xxh32,
       hash.xxh64(''::text) AS xxh64,
       hash.xxh3_64(''::text) AS xxh3,
       encode(hash.xxh3_128(''::text), 'hex') AS xxh3_hex;
```

```text
46947589 | -1205034819632174695 | 3244421341483603138 | 99aa06d3014798d86001c324468d497f
```

XXH3-128 先写高 64 位，再写低 64 位，两个字均为大端。把返回值做十六进制编码即可与外部 xxHash 工具对照。经典 32 位和 64 位结果是数值，若对端要求定宽十六进制，对 `to_hex` 的结果左补零至 8 或 16 位。

## 带种子计算二进制指纹 {#seed}

```sql
WITH input AS (SELECT decode('00ff', 'hex') AS b)
SELECT lpad(to_hex(hash.xxh32(b, 42)), 8, '0') AS h32,
       lpad(to_hex(hash.xxh64(b, 42)), 16, '0') AS h64,
       lpad(to_hex(hash.xxh3_64(b, 42)), 16, '0') AS h3,
       encode(hash.xxh3_128(b, 42), 'hex') AS h128
FROM input;
```

```text
b95bf316 | 0c3631b125343c22 | c8f22589527c29b7 | fd124a9a89b40412c8f22589527c29b7
```

XXH32 种子范围为 0–4294967295。其余三个变体可传任意 `bigint` 位型，−1 表示 64 位全为 1。持久化或交换指纹时，把种子固定下来。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `hash.xxh32(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="xxh32"></span>XXH32，接受无符号 32 位种子，返回非负整数。 |
| `hash.xxh32(data text, seed bigint DEFAULT 0)` | `bigint` | XXH32，接受无符号 32 位种子，返回非负整数。 |
| `hash.xxh64(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="xxh64"></span>经典 XXH64，接受 64 位种子，bigint 保留结果全部位。 |
| `hash.xxh64(data text, seed bigint DEFAULT 0)` | `bigint` | 经典 XXH64，接受 64 位种子，bigint 保留结果全部位。 |
| `hash.xxh3_64(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="xxh3_64"></span>XXH3 的 64 位输出，接受 64 位种子。 |
| `hash.xxh3_64(data text, seed bigint DEFAULT 0)` | `bigint` | XXH3 的 64 位输出，接受 64 位种子。 |
| `hash.xxh3_128(data bytea, seed bigint DEFAULT 0)` | `bytea` | <span id="xxh3_128"></span>XXH3 的 128 位输出，按 xxHash 规范字节序写出，接受 64 位种子。 |
| `hash.xxh3_128(data text, seed bigint DEFAULT 0)` | `bytea` | XXH3 的 128 位输出，按 xxHash 规范字节序写出，接受 64 位种子。 |
{.fields meta="type"}
