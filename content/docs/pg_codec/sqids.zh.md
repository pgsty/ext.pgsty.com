---
title: "多整数 Sqids 短码"
description: "把一串有顺序的非负整数写成一个短标识。读回数字需要保留发码字母表，复现已发出的短码还要保留最短长度和屏蔽词表。"
weight: 50
icon: fa-solid fa-link
draft: true
---

## 写入并读回一组整数 {#example}

```sql
SELECT codec.sqids_encode(ARRAY[1,2,3]::bigint[]) AS code,
       codec.sqids_decode('86Rf07') AS ids,
       codec.sqids_encode(ARRAY[1,2,3]::bigint[], min_length => 8) AS padded;
```

```text
86Rf07 | {1,2,3} | 86Rf07xd
```

默认字母表依次是 a–z、A–Z、0–9，自定义可选 3–94 个互异的可打印非空格 ASCII 字符。最短长度为 0–255。默认屏蔽词表有 560 项，可传入无 NULL 元素的一维文本数组替换，传空数组则关闭过滤。待编码的一维整数数组只收非负数且不能含 NULL，空数组与空串互转。

在 UTF8 和 SQL_ASCII 库中，自定义词 `7CdK` 与 `7Cdk` 等效，`[7,0]` 均写为 `1r7c`。SQL_ASCII 按 UTF-8 字节识别 Kelvin 符号；含其余表外字符或无效字节的整词会被忽略。[早期 SQL_ASCII 开发库迁移](../migration/#early-sql-ascii)

## 判断短码是否由本套配置发出 {#canonical}

```sql
WITH incoming(s) AS (VALUES ('86Rf07xd'))
SELECT codec.sqids_decode(s) AS ids,
       (codec.sqids_encode(codec.sqids_decode(s)) COLLATE "C") = s AS default_spelling,
       (codec.sqids_encode(codec.sqids_decode(s), min_length => 8) COLLATE "C") = s AS width_8
FROM incoming;
```

```text
{1,2,3} | f | t
```

多个短码可能解出同一组数字。链接若要求写法唯一，按发码配置重编，再逐字节比较。知道字母表就能读回原数字，URL 中使用短码时仍由应用检查访问权限。[Sqids 规范](https://github.com/sqids/sqids-spec/tree/49b8ad8ea0725ee79c374ceb098cf100b52b0ec5)

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `codec.sqids_encode(numbers bigint[], alphabet text DEFAULT NULL, min_length integer DEFAULT 0, blocklist text[] DEFAULT NULL)` | `text` | <span id="sqids_encode"></span>按存储顺序编码一维 bigint 数组，使用选定字母表、最短长度和屏蔽词表。 |
| `codec.sqids_decode(s text, alphabet text DEFAULT NULL)` | `bigint[]` | <span id="sqids_decode"></span>用发码字母表还原为下标从 1 开始的 bigint 数组。 |
{.fields meta="type"}
