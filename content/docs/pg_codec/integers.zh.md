---
title: "整数的进制表示"
description: "把有符号 bigint 写成 2–36 进制或 62 进制。可定制数字表与最少位数，适合需要按同一规则读回的业务编号。"
weight: 30
icon: fa-solid fa-hashtag
draft: true
---

## 最少位数不计负号 {#sign}

```sql
SELECT codec.int_encode(-35, 36, min_length => 3) AS printed,
       codec.int_decode('-00Z', 36) AS parsed,
       codec.int_decode('z', 62) AS base62_lower;
```

```text
-00z | -35 | 61
```

2–36 进制默认从 `0123456789abcdefghijklmnopqrstuvwxyz` 取前若干位，读取时兼容大写。62 进制按 0–9、A–Z、a–z 排列，大小写对应不同数值。可表示整个有符号 bigint 范围。允许前导零。前导加号、首尾空白、单独负号和数值溢出都会报错。

## 使用自定义数字表 {#custom}

```sql
SELECT codec.int_encode(-1, 2, min_length => 3, alphabet => 'xY') AS token,
       codec.int_decode('-xxY', 2, alphabet => 'xY') AS original;
```

```text
-xxY | -1
```

自定义表按数位顺序排列，长度须等于基数，各字符互异，限可打印非空格 ASCII。此时严格区分大小写，减号保留给负数。`min_length` 取非负整数，超过这个宽度的数按实际位数完整输出。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `codec.int_encode(value bigint, radix integer, min_length integer DEFAULT 0, alphabet text DEFAULT NULL)` | `text` | <span id="int_encode"></span>写出符号与数值，用字母表首字符补足最少数字位数。 |
| `codec.int_decode(s text, radix integer, alphabet text DEFAULT NULL)` | `bigint` | <span id="int_decode"></span>按指定基数和字母表读取，结果须落在有符号 bigint 范围内。 |
{.fields meta="type"}
