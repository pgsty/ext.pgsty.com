---
title: "HMAC、SHA-1 与 SipHash"
description: "用 HMAC 生成共享密钥协议的认证码，用 SHA-1 核对历史摘要，或用 SipHash-2-4 计算带密钥的 64 位哈希。两端需要约定相同的密钥字节和结果位宽。"
weight: 60
icon: fa-solid fa-key
draft: true
---

## 复算 HMAC-SHA-256 测试向量 {#tag}

```sql
SELECT encode(hash.hmac('Hi There'::bytea, decode(repeat('0b', 20), 'hex'),
                        'SHA256'), 'hex') AS tag;
```

```text
b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7
```

示例密钥来自 RFC 4231，业务查询把实际密钥作为参数绑定。可用算法名为 `md5`、`sha1`、`sha224`、`sha256`、`sha384`、`sha512`，分别输出 16、20、28、32、48、64 字节。名称按 ASCII 忽略大小写，保留规定拼写，无连字符和首尾空白。服务器的密码学提供方还可能按本地策略限制算法。[RFC 4231 测试向量 1](https://www.rfc-editor.org/rfc/rfc4231#section-4.2)

```sql
SELECT hash.hmac('message'::text, 'key'::text, 'sha256')
     = hash.hmac(convert_to('message', 'UTF8'), convert_to('key', 'UTF8'), 'sha256')
       AS same_ascii_tag;
```

```text
t
```

## 核对已有的 SHA-1 摘要 {#digest}

```sql
SELECT encode(hash.sha1('abc'::text), 'hex') AS digest,
       hash.sha1(decode('616263', 'hex')) = hash.sha1('abc'::text) AS same_bytes;
```

```text
a9993e364706816aba3e25717850c26c9cd0d89d | t
```

已有清单或外部格式指明 SHA-1 时，用它复算摘要。新设计的共享密钥协议可选 HMAC-SHA-256，接收方用同一条消息和同一把密钥核对认证码。

## 核对带密钥的 64 位值 {#keyed}

```sql
WITH sample AS (SELECT decode('000102030405060708090a0b0c0d0e0f', 'hex') AS k)
SELECT hash.siphash24(''::text, k) AS from_text,
       hash.siphash24(''::bytea, k) AS from_bytes
FROM sample;
```

```text
8246050544436514353 | 8246050544436514353
```

SipHash 的两个重载都要求二进制密钥。若拿到的是 32 字符十六进制密钥，先解码为 16 字节，再传给函数。持久化查询键时，还要保留用于重算的密钥版本。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `hash.hmac(data bytea, key bytea, algorithm text)` | `bytea` | <span id="hmac"></span>用所选摘要算法计算 HMAC。文本消息配文本密钥，字节消息配字节密钥。 |
| `hash.hmac(data text, key text, algorithm text)` | `bytea` | 用所选摘要算法计算 HMAC。文本消息配文本密钥，字节消息配字节密钥。 |
| `hash.sha1(data bytea)` | `bytea` | <span id="sha1"></span>返回标准的 20 字节 SHA-1 摘要，用于核对既有数据。 |
| `hash.sha1(data text)` | `bytea` | 返回标准的 20 字节 SHA-1 摘要，用于核对既有数据。 |
| `hash.siphash24(data bytea, key bytea)` | `bigint` | <span id="siphash24"></span>用恰好 16 字节的密钥计算 SipHash-2-4，返回存于 bigint 中的 64 位值。 |
| `hash.siphash24(data text, key bytea)` | `bigint` | 用恰好 16 字节的密钥计算 SipHash-2-4，返回存于 bigint 中的 64 位值。 |
{.fields meta="type"}
