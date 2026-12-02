---
title: "读取旧 gzip 与 zstd 数据"
description: "从 pgsql-gzip 或 pgzstd 切换时，先核对已存帧的明文、字典版本和调用方依赖的行为，再改写入路径。"
weight: 60
icon: fa-solid fa-arrows-rotate
draft: true
---

## 保留 gzip 数据和级别语义 {#gzip}

先抽取已有列中的样本。完整的 gzip 成员可以直接用 `compression.decompress(gz, 'gzip')` 读取。旧 `gunzip` 也接收 zlib 封装，应按记录的格式读取，或识别帧头后校验整段数据。多成员输入和尾随字节需单独核对，旧读端可能只返回首成员或忽略尾缀，新读端会消费整个输入。[多成员读取](../frames/#members)

旧双参数 `gzip` 以 −1 表示库默认级别，级别显式为 NULL 时结果也为 NULL。旧列中若存有级别，迁移时要同时处理这两种情况。原为文本输入时，`convert_to(t, current_setting('server_encoding')::name)` 可保留原数据库编码的字节。

```sql
WITH settings(level) AS (VALUES (-1), (6), (NULL::integer)),
frames AS (
  SELECT level, CASE WHEN level IS NOT NULL THEN
    compression.compress('row'::bytea, 'gzip', NULLIF(level, -1)) END AS gz
  FROM settings
)
SELECT level, convert_from(compression.decompress(gz, 'gzip'), 'UTF8') AS payload
FROM frames ORDER BY level NULLS LAST;
```

```text
-1 | row
6 | row
NULL | NULL
```

## 确认 zstd 字典和长度依赖 {#zstd}

普通 Zstandard 帧可以就地读取。用标准格式字典写出的帧也可直接读，`dict =>` 传原始字典。若旧 pgzstd 写端把任意原始字节当字典，应保留旧读端和原字典，先还原明文，再无字典重压或使用正式训练的字典重压。切换读端之前比较明文。

```sql
WITH sample AS (SELECT decode('28b52ffd000009000041', 'hex') AS frame)
SELECT octet_length(compression.decompress(frame, 'zstd')) AS actual_length
FROM sample;
```

```text
1
```

此帧没有声明内容长度，旧 `zstd_length` 读头会返回 NULL。求实际长度需要解压，受正常解压额度约束。旧表达式索引或生成列若引用旧压缩函数，表结构迁移前需保留依赖。新压缩函数的易变性是 `STABLE`。两代读写器互读的样本在扩展仓库的 `test/sql/migration.sql`。
