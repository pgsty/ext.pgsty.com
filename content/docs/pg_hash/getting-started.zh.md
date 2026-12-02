---
title: "快速开始"
description: "安装 pg_hash 后，从一串已知字节开始计算，对照文本和二进制两种输入。跨系统共享结果时，要约定输入编码和输出字节序。"
weight: 10
icon: fa-solid fa-rocket
draft: true
---

## 为目标 PostgreSQL 安装 {#install}

在 `pg_hash` 源码目录运行以下命令。先安装目标 PostgreSQL 的开发头文件和 PGXS。若机器上装了多个大版本，把 `pg_config` 换成目标版本的绝对路径。独立算法随扩展分发，HMAC 使用 PostgreSQL 的密码学实现。安装步骤需要对该 PostgreSQL 安装目录的写权限。

```bash
make PG_CONFIG=pg_config
make install PG_CONFIG=pg_config
```

以持有目标数据库 `CREATE` 权限的角色连接，在该库启用一次扩展。

```sql
CREATE EXTENSION pg_hash;
```

```sql
SELECT extversion, extnamespace::regnamespace AS schema
FROM pg_extension WHERE extname = 'pg_hash';
```

```text
0.1.0 | hash
```

由模式所有者向已有的业务角色授权。这里的角色名是 `app_reader`，业务 SQL 使用带模式名的函数。

```sql
GRANT USAGE ON SCHEMA hash TO app_reader;
```

## 固定要哈希的字节 {#bytes}

```sql
SELECT hash.xxh64('abc'::text) AS from_text,
       hash.xxh64(decode('616263', 'hex')) AS from_bytes,
       hash.xxh64(convert_to('abc', 'UTF8'), seed => 42) AS seeded;
```

```text
4952883123889572249 | 4952883123889572249 | 1423657621850124518
```

文本重载按数据库编码读取字节。协议约定 UTF-8 时，显式传 `convert_to(value, 'UTF8')`。已有二进制内容时传 `bytea` 列，或用 `decode(hex, 'hex')` 构造。无类型字符串字面量通常选中文本重载。大小写、空白及 Unicode 的不同表示都会进入计算。

## 按协议序列化结果 {#output}

```sql
SELECT hash.xxh64(''::bytea) AS signed_value,
       encode(int8send(hash.xxh64(''::bytea)), 'hex') AS network_hex,
       hash.xxh64(''::bytea, NULL) AS null_seed;
```

```text
-1205034819632174695 | ef46db3751d8e999 | NULL
```

32 位结果用非负 `bigint` 表示。64 位结果使用有符号 `bigint` 的全部位，出现负数是正常情况。`int8send` 可写出八字节大端表示。128 位函数直接返回 `bytea`，具体排列见各算法页。有默认种子的函数省略种子时取零。带参标量函数的任一实参显式传 NULL，结果为 NULL。
