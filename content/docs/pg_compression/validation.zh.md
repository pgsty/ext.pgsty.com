---
title: "识别与校验"
description: "先从帧头猜测格式，或在收件时检查整个压缩流。遇到截断数据和多成员输入，两种操作给出的信息不同。"
weight: 30
icon: fa-solid fa-circle-check
draft: true
---

## 识别截断的 gzip 头 {#incomplete}

```sql
WITH input(b) AS (VALUES (decode('1f8b', 'hex')))
SELECT compression.detect(b) AS candidate,
       compression.is_valid(b, 'gzip') AS complete
FROM input;
```

```text
gzip | f
```

gzip 和 zlib 的头只需两个字节即可识别，Zstandard 与 LZ4 数据帧需要四字节魔数。若开头是两者共用的可跳过帧，识别结果为 NULL。协议已给出格式时，直接按协议校验。

## 区分 false、NULL 和错误 {#results}

```sql
WITH packet AS (SELECT compression.compress('abc'::bytea, 'zlib') AS b)
SELECT compression.is_valid(b, 'zlib') AS complete,
       compression.is_valid(b || decode('00', 'hex'), 'zlib') AS trailing_byte,
       compression.detect(''::bytea) AS unknown
FROM packet;
```

```text
t | f | NULL
```

数据或格式参数为 NULL，校验结果也是 NULL。损坏、校验和不符、用另一种受支持的封装去读，都会让 `is_valid` 返回 false，`decompress` 则报错。格式名拼错、所需字典缺失或 ID 不符、字典模式不受支持、资源超限、查询取消，校验同样会报错。导入任务应把这些错误交给调用方处理。[输出与内存限额](../limits/)

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `compression.detect(data bytea)` | `text` | <span id="detect"></span>至多读取开头四个字节，返回候选格式。无法识别时返回 NULL。 |
| `compression.is_valid(data bytea, format text, dict bytea DEFAULT NULL)` | `boolean` | <span id="is_valid"></span>逐成员解码并检查格式自带的校验和，丢弃明文。流损坏时返回 false。 |
{.fields meta="type"}
