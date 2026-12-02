---
title: "CRC 与 Adler-32"
description: "按协议指定的 CRC 参数模型或 Adler-32 复算校验和。内置 CRC 目录提供名称、别名、多项式与标准校验值，可以直接在 SQL 里核对。"
weight: 50
icon: fa-solid fa-list-check
draft: true
---

## 找出协议所用模型并核对 {#model}

```sql
SELECT name, width, check_value,
       hash.crc('123456789'::text, name) = check_value AS matches
FROM hash.crc_algorithms()
WHERE name IN ('CRC-32/ISO-HDLC', 'CRC-32/ISCSI')
ORDER BY name COLLATE "C";
```

```text
CRC-32/ISCSI | 32 | 3808858755 | t
CRC-32/ISO-HDLC | 32 | 3421780262 | t
```

本版本收录 112 个模型，位宽为 3–64。可接受的别名在 `aliases` 中。名称按 ASCII 忽略大小写，首尾空白仍参与匹配。`poly`、`init`、`xorout` 分别是多项式、寄存器初值和最终异或掩码，`refin` 和 `refout` 描述输入与输出的位反转。宽度为 64 时，高位为 1 的 bigint 会显示为负数。[RevEng CRC 模型目录](https://reveng.sourceforge.io/crc-catalogue/)

在 PostgreSQL 18 及以上版本，协议指定 CRC-32/ISO-HDLC 时可直接用 `pg_catalog.crc32(payload::bytea)`，指定 CRC-32/ISCSI 时可用 `pg_catalog.crc32c(payload::bytea)`。需要在 PG 15–19 共用查询，或需要按协议字段选择模型时，用 `hash.crc` 并传入模型名称。

## 校验实际载荷 {#adler}

```sql
SELECT hash.adler32('123456789'::text) AS from_text,
       hash.adler32(decode('313233343536373839', 'hex')) AS from_bytes,
       hash.crc(decode('313233343536373839', 'hex'), 'crc-32/iscsi') AS crc32c;
```

```text
152961502 | 152961502 | 3808858755
```

先按协议界定校验范围，再对这段字节计算。需要用共享密钥认证发送方时，见 [HMAC 函数](../authentication/#hmac)。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `hash.crc(data bytea, algorithm text)` | `bigint` | <span id="crc"></span>按指定的 CRC 模型名或目录中列出的别名计算校验和。 |
| `hash.crc(data text, algorithm text)` | `bigint` | 按指定的 CRC 模型名或目录中列出的别名计算校验和。 |
| `hash.crc_algorithms()` | `TABLE(name text, aliases text[], width integer, poly bigint, init bigint, refin boolean, refout boolean, xorout bigint, check_value bigint)` | <span id="crc_algorithms"></span>列出支持的模型、别名，以及对 ASCII 字节 123456789 计算的标准校验值。 |
| `hash.adler32(data bytea)` | `bigint` | <span id="adler32"></span>计算 Adler-32，返回 bigint 表示的无符号校验值。 |
| `hash.adler32(data text)` | `bigint` | 计算 Adler-32，返回 bigint 表示的无符号校验值。 |
{.fields meta="type"}
