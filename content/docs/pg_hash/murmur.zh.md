---
title: "MurmurHash 变体"
description: "对接文件格式、客户端或已有路由算法时，按原协议选择 MurmurHash 变体。算法代际、种子位宽和 128 位输出次序都会影响兼容性。"
weight: 30
icon: fa-solid fa-microchip
draft: true
---

## 用已知输入核对对端变体 {#text}

```sql
SELECT hash.murmur2_32('abc', 42) AS m2_32,
       hash.murmur2_64a('abc', 42) AS m2_64a,
       hash.murmur3_x86_32('abc', 42) AS m3_32,
       encode(hash.murmur3_x64_128('abc', 42), 'hex') AS m3_128;
```

```text
3658290176 | -4993199937634938222 | 1313807976 | d6f7cfb39f08850d303d35422b711075
```

x86、x64 是变体名，在 ARM 上仍按相同规则计算。x64_128 的前八个字节是小端 h1，后八个字节是小端 h2。与客户端交换二进制结果时，保留这一次序。

## 直接计算线上字节 {#binary}

```sql
WITH payload AS (SELECT decode('610062', 'hex') AS b)
SELECT hash.murmur2_32(b) AS m2_32, hash.murmur2_64a(b) AS m2_64a,
       hash.murmur3_x86_32(b) AS m3_32,
       encode(hash.murmur3_x64_128(b), 'hex') AS m3_128
FROM payload;
```

```text
1759948281 | -989606995911828308 | 1871496870 | dbb5e6c1d292ef2db4b207b3d0f0a9a3
```

除 MurmurHash64A 接受 `bigint` 全部 64 位外，其余三种的种子都在 0–4294967295 之间。四种变体默认种子均为零。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `hash.murmur2_32(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="murmur2_32"></span>MurmurHash2，种子和结果均为无符号 32 位。 |
| `hash.murmur2_32(data text, seed bigint DEFAULT 0)` | `bigint` | MurmurHash2，种子和结果均为无符号 32 位。 |
| `hash.murmur2_64a(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="murmur2_64a"></span>MurmurHash64A，种子和结果各为 64 位。 |
| `hash.murmur2_64a(data text, seed bigint DEFAULT 0)` | `bigint` | MurmurHash64A，种子和结果各为 64 位。 |
| `hash.murmur3_x86_32(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="murmur3_x86_32"></span>MurmurHash3 x86_32，种子和结果均为无符号 32 位。 |
| `hash.murmur3_x86_32(data text, seed bigint DEFAULT 0)` | `bigint` | MurmurHash3 x86_32，种子和结果均为无符号 32 位。 |
| `hash.murmur3_x64_128(data bytea, seed bigint DEFAULT 0)` | `bytea` | <span id="murmur3_x64_128"></span>MurmurHash3 x64_128，种子为 32 位，结果为两个小端的 64 位字。 |
| `hash.murmur3_x64_128(data text, seed bigint DEFAULT 0)` | `bytea` | MurmurHash3 x64_128，种子为 32 位，结果为两个小端的 64 位字。 |
{.fields meta="type"}
