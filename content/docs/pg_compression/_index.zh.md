---
title: "pg_compression"
description: "用 PostgreSQL 的 bytea 列保存或交换 gzip、zlib、Zstandard 和 LZ4 压缩数据。可以按协议选择格式、验证收到的数据，也可以为大量相似的小记录训练字典。"
weight: 50
icon: fa-solid fa-file-zipper
draft: true
linkTitle: pg_compression
sidebar_root_for: self
no_list: true
menus:
  main:
    identifier: docs-pg-compression
    parent: docs
    weight: 50
    params:
      icon: fa-solid fa-file-zipper
---

## 按对端协议选格式 {#choose}

`.gz` 文件用 `gzip`，带 zlib 头的 DEFLATE 流用 `zlib`，Zstandard 用 `zstd`，LZ4 帧用 `lz4`。如果表结构由自己设计，把格式和压缩结果一起保存。一批相似记录需要共用字典时，选 `zstd`。

```sql
WITH packet AS (
  SELECT compression.compress(convert_to('invoice-42', 'UTF8'), 'gzip') AS body
)
SELECT compression.detect(body) AS format,
       convert_from(compression.decompress(body, 'gzip'), 'UTF8') AS payload
FROM packet;
```

```text
gzip | invoice-42
```

[快速开始](getting-started/) 演示安装和二进制往返。导入大文件或批量训练字典前，先看[输出与内存限额](limits/)。

已有 gzip 或 Zstandard 数据的系统，可按[迁移指南](migration/)核对旧列并逐步切换调用。

## 按用途查函数 {#lookup}

| 任务 | 函数 |
| --- | --- |
| [压缩、解压及查询格式](frames/) | [`compress`](frames/#compress), [`decompress`](frames/#decompress), [`formats`](frames/#formats) |
| [识别帧头、校验完整压缩流](validation/) | [`detect`](validation/#detect), [`is_valid`](validation/#is_valid) |
| [训练 Zstandard 字典、读取字典 ID](dictionaries/) | [`zstd_train_dict`](dictionaries/#zstd_train_dict), [`zstd_dict_id`](dictionaries/#zstd_dict_id) |

## 源码版本 {#source}

本手册对应 0.1.0 源码 `5a047d5`。函数签名见扩展仓库的 `sql/pg_compression--0.1.0.sql`，PostgreSQL 15–19 的验收记录见同仓库的 `ACCEPTANCE.md`。[中文工程规格](/zh/spec/pg_compression/)
