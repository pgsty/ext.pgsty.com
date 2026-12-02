---
title: "快速开始"
description: "启用 pg_codec 后，先验证输入的 Base64 字符串，再按约定选出统一写法。示例适用于 PostgreSQL 15–19。"
weight: 10
icon: fa-solid fa-rocket
draft: true
---

## 为目标 PostgreSQL 安装 {#install}

在 `pg_codec` 源码目录运行以下命令。先安装目标 PostgreSQL 的开发头文件和 PGXS。若机器上装了多个大版本，把 `pg_config` 换成目标版本的绝对路径。运行时只依赖 PostgreSQL。安装步骤需要对该 PostgreSQL 安装目录的写权限。

```bash
make PG_CONFIG=pg_config
make install PG_CONFIG=pg_config
```

以持有目标数据库 `CREATE` 权限的角色连接，在该库启用一次扩展。

```sql
CREATE EXTENSION pg_codec;
```

```sql
SELECT extversion, extnamespace::regnamespace AS schema
FROM pg_extension WHERE extname = 'pg_codec';
```

```text
0.1.0 | codec
```

由模式所有者向已有的业务角色授权。这里的角色名是 `app_reader`，业务 SQL 使用带模式名的函数。

```sql
GRANT USAGE ON SCHEMA codec TO app_reader;
```

## 保留坏数据的同时读出有效值 {#read}

```sql
WITH incoming(id, s) AS (VALUES (1, 'Zg=='), (2, 'Zg'), (3, '!'))
SELECT id, codec.is_valid(s, 'base64') AS readable,
       CASE WHEN codec.is_valid(s, 'base64')
            THEN encode(codec.decode(s, 'base64'), 'hex') END AS payload_hex
FROM incoming ORDER BY id;
```

```text
1 | t | 66
2 | t | 66
3 | f | NULL
```

前两行解出同一个字节。有的协议还限定唯一写法，此时用 `strict => true` 并传入写端的格式选项。持久化查询中写全 `codec.encode` 和 `codec.decode`，PostgreSQL 在 `pg_catalog` 中也有同名函数。

## 统一发给下游的写法 {#write}

```sql
SELECT codec.encode(codec.decode('Zg', 'base64'), 'base64') AS padded,
       codec.is_valid('Zg', 'base64', strict => true) AS matches_default,
       codec.is_valid('Zg', 'base64', strict => true, pad => false) AS matches_unpadded;
```

```text
Zg== | f | t
```

输入值、格式或基数这类必填参数为 NULL，结果也是 NULL。可选参数显式传 NULL 时取默认行为。八种字节格式的写法见[字节编解码](../bytes/)。
