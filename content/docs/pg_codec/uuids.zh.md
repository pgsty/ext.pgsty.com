---
title: "UUID 定宽短码"
description: "把同一个 128 位 UUID 写成更短的定宽文本。选对端约定的格式，前导零和填充位的位置才能按相同规则还原。"
weight: 40
icon: fa-solid fa-id-card
draft: true
---

## 选择宽度和字母表 {#width}

| 格式 | 字符数 | 编码规则 |
| --- | --- | --- |
| `base32hex` | 26 | 对 16 字节做 RFC 4648 Base32hex，大写且省略 =，末字符低两位为零。 |
| `crockford32` | 26 | 把大端整数向左补齐为 Crockford 32 进制，首字符为 0–7。 |
| `base58` | 22 | Bitcoin 字母表，左侧用 1 补齐。 |
| `base62` | 22 | 依次用数字、大写和小写字母，左侧用 0 补齐。 |

## 读写 ULID 的 Crockford 表示 {#example}

```sql
WITH input AS (SELECT '01563e3a-b5d3-d676-4c61-efb99302bd5b'::uuid AS id)
SELECT codec.uuid_encode(id, 'crockford32') AS token,
       codec.uuid_decode('01ARZ3NDEKTSV4RRFFQ69G5FAV', 'crockford32') = id AS same_uuid
FROM input;
```

```text
01ARZ3NDEKTSV4RRFFQ69G5FAV | t
```

函数保留传入 UUID 的全部位，仅改变表示。读入时使用编码器给出的精确宽度、大小写和字母表。Crockford 表中没有 I、L、O、U。需要按 UUID 顺序排列时，直接对 uuid 列排序。[ULID 编码约定](https://github.com/ulid/spec#encoding)

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `codec.uuid_encode(id uuid, format text)` | `text` | <span id="uuid_encode"></span>按所选定宽格式编码 UUID 的 16 个字节。 |
| `codec.uuid_decode(s text, format text)` | `uuid` | <span id="uuid_decode"></span>校验规范长度、字符、位宽，读回 PostgreSQL uuid 值。 |
{.fields meta="type"}
