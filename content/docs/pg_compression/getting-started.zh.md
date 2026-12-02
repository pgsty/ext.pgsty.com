---
title: "快速开始"
description: "启用 pg_compression，把包含零字节的二进制值压缩后再读回来。用显式格式调用同一套函数，也能读取库外程序生成的数据。"
weight: 10
icon: fa-solid fa-rocket
draft: true
---

## 为目标 PostgreSQL 安装 {#install}

在 `pg_compression` 源码目录运行以下命令。先安装目标 PostgreSQL 的开发头文件和 PGXS。若机器上装了多个大版本，把 `pg_config` 换成目标版本的绝对路径。另需 zlib、libzstd 和 liblz4 的头文件与库。安装步骤需要对该 PostgreSQL 安装目录的写权限。

```bash
make PG_CONFIG=pg_config
make install PG_CONFIG=pg_config
```

以持有目标数据库 `CREATE` 权限的角色连接，在该库启用一次扩展。

```sql
CREATE EXTENSION pg_compression;
```

```sql
SELECT extversion, extnamespace::regnamespace AS schema
FROM pg_extension WHERE extname = 'pg_compression';
```

```text
0.1.0 | compression
```

由模式所有者向已有的业务角色授权。这里的角色名是 `app_reader`，业务 SQL 使用带模式名的函数。

```sql
GRANT USAGE ON SCHEMA compression TO app_reader;
```

## 写入并读回原始字节 {#round-trip}

```sql
WITH packet AS (
  SELECT compression.compress(decode('0041ff', 'hex'), 'zstd') AS body
)
SELECT compression.is_valid(body, 'zstd') AS valid,
       encode(compression.decompress(body, 'zstd'), 'hex') AS original_hex
FROM packet;
```

```text
t | 0041ff
```

用 `bytea` 列保存压缩结果。输入若是文本，先用 `convert_to` 选定字符集。解压后用相同字符集调用 `convert_from`。这样其他系统能按同一约定读写。

## 读取 Python 生成的压缩数据 {#external}

这段 gzip 样本来自扩展的互操作测试。明文中间有一个零字节，末尾是 255，用十六进制能看见完整内容。

```sql
SELECT encode(compression.decompress(decode(
  '1f8b08000000000002ffcb48cdc9c96728cf2fca49f90f00220462ad0c000000',
  'hex'), 'gzip'), 'hex') AS original_hex;
```

```text
68656c6c6f00776f726c64ff
```

[格式与级别](../frames/#levels) 说明如何选压缩级别，[识别与校验](../validation/) 演示如何处理截断的输入。
