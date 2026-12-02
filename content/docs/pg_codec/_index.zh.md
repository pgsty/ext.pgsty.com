---
title: "pg_codec"
description: "把字节、数字或标识符写成适合文本协议的表示，再还原为原值。先确定读回时需要的 PostgreSQL 类型，再选对端约定的格式。"
weight: 60
icon: fa-solid fa-code
draft: true
linkTitle: pg_codec
sidebar_root_for: self
no_list: true
menus:
  main:
    identifier: docs-pg-codec
    parent: docs
    weight: 60
    params:
      icon: fa-solid fa-code
---

## 从需要还原的类型选入口 {#choose}

传二进制载荷用字节编解码。单个整数、UUID 和一组整数各有各的短码。给 URL 字段传递人写的文字时，用文本百分号函数处理 UTF-8 转换。函数都在固定模式 `codec` 中。

```sql
WITH token AS (
  SELECT codec.encode(decode('00ff', 'hex'), 'base64url') AS s
)
SELECT s, encode(codec.decode(s, 'base64url'), 'hex') AS original_hex
FROM token;
```

```text
AP8 | 00ff
```

[快速开始](getting-started/) 从启用扩展讲到怎样在解码前校验输入。格式名区分大小写。指定 `pad`、`min_length` 等可选参数时，用命名参数更易读。

替换已有编码扩展、保留历史链接时，见[旧编码与已有标识符迁移](migration/)。

## 按用途查函数 {#lookup}

| 任务 | 函数 |
| --- | --- |
| [编码字节、解码文本、判断表示是否合法](bytes/) | [`encode`](bytes/#encode), [`decode`](bytes/#decode), [`is_valid`](bytes/#is_valid) |
| [以指定进制读写有符号整数](integers/) | [`int_encode`](integers/#int_encode), [`int_decode`](integers/#int_decode) |
| [把 UUID 写成定宽短码并还原](uuids/) | [`uuid_encode`](uuids/#uuid_encode), [`uuid_decode`](uuids/#uuid_decode) |
| [把一组整数编成一个可逆短码](sqids/) | [`sqids_encode`](sqids/#sqids_encode), [`sqids_decode`](sqids/#sqids_decode) |
| [对 URL 或表单中的 UTF-8 文本转义](percent/) | [`percent_encode`](percent/#percent_encode), [`percent_decode`](percent/#percent_decode) |

## 源码版本 {#source}

本手册对应 0.1.0 源码 `ab9efeb`。函数签名见扩展仓库的 `sql/pg_codec--0.1.0.sql`，PostgreSQL 15–19 的验收记录见同仓库的 `ACCEPTANCE.md`。[中文工程规格](/zh/spec/pg_codec/)
