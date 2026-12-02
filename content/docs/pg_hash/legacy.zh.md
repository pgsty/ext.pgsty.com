---
title: "旧版 hashlib 与 xxhash 迁移"
description: "复算 hashlib 1.1 留下的路由值，或继续向旧 pg_xxhash 客户端提供相同格式。切换前逐项核对原 SQL 类型、IV 个数和字节布局。"
weight: 80
icon: fa-solid fa-clock-rotate-left
draft: true
---

## 按旧调用和列类型选择替换式 {#mapping}

| hashlib 1.1 调用 | pg_hash 表达式 |
| --- | --- |
| `hash_string(data, algorithm [, iv])` | `hash.legacy_hash32(data, algorithm [, iv])::bit(32)::integer` |
| `hash64_string(data, algorithm [, iv1 [, iv2]])` | `hash.legacy_hash64(data, algorithm [, iv1 [, iv2]])` |
| `hash128_string(data, algorithm [, iv1 [, iv2]])` | `hash.legacy_hash128(data, algorithm [, iv1 [, iv2]])` |
| `hash_int4(n, algorithm)` | `hash.legacy_int32(n, algorithm)::bit(32)::integer` |
| `hash_int8(n, algorithm)` | `hash.legacy_int64(n, algorithm)` |

表中的方括号表示可省略的参数。调用 `legacy_int32` 时保留原来的输入类型。字符串族支持的算法名为 `city64`、`city128`、`crc32`、`lookup2`、`lookup3`、`lookup3be`、`lookup3le`、`murmur3`、`md5`、`pgsql84`、`siphash24`、`spooky`。算法名区分大小写，复算旧列时照录原标识。

## 移除旧扩展前 {#retire}

先确认写入旧值的机器端序。`city64`、`city128`、`lookup2`、`lookup3`、`murmur3`、`pgsql84`、`spooky` 七种历史算法按 hashlib 1.1 的小端实现重算。若旧库来自大端机器，先取该库的落盘样本逐值核对，再切换读取路径。文本输入还要核对旧库的数据库编码。

将改写表达式与存量列逐行比较，同时核对 SQL 返回类型。如果应用捕获未知 hashlib 算法名的错误，将对应的 SQLSTATE 分支从 `XX000` 调整为 `22023`。改写引用旧函数的生成列表达式，重建表达式索引，更新视图定义。这些对象通过 OID 绑定旧函数。复核重算结果后，在迁移演练中用 `DROP EXTENSION ... RESTRICT` 检查剩余依赖。[迁移合同](/zh/spec/pg_hash/design/#migration)

在每个旧库运行以下查询，列出直接依赖这两个扩展成员函数的对象。应用代码中的调用需另行盘点。

```sql
SELECT e.extname, p.oid::regprocedure AS old_function,
       pg_catalog.pg_describe_object(d.classid, d.objid, d.objsubid) AS dependent
FROM pg_catalog.pg_extension e
JOIN pg_catalog.pg_depend member
  ON member.refclassid = 'pg_catalog.pg_extension'::regclass
 AND member.refobjid = e.oid AND member.deptype = 'e'
 AND member.classid = 'pg_catalog.pg_proc'::regclass
JOIN pg_catalog.pg_proc p ON p.oid = member.objid
JOIN pg_catalog.pg_depend d
  ON d.refclassid = 'pg_catalog.pg_proc'::regclass AND d.refobjid = p.oid
WHERE e.extname IN ('hashlib', 'xxhash')
ORDER BY e.extname, old_function, dependent;
```

## 保留有符号结果以及 IV 的省略方式 {#iv}

```sql
SELECT hash.legacy_hash32('a', 'crc32') AS unsigned32,
       hash.legacy_hash32('a'::bytea, 'crc32')::bit(32)::integer AS old_int4,
       hash.legacy_hash32('abc', 'lookup2')
         <> hash.legacy_hash32('abc', 'lookup2', 0) AS zero_changes_value,
       hash.legacy_hash32('abc'::bytea, 'lookup2', 0)
         = hash.legacy_hash32('abc'::text, 'lookup2', 0) AS same_ascii;
```

```text
3904355907 | -390611389 | t | t
```

旧列若为有符号 int4，同一位型在新接口中可能表现为正数。先转 `bit(32)` 再转 integer，就能恢复旧值。32 位和 64 位的 lookup2 省略 IV 时用 3923095，128 位入口省略两个 IV 时从两个零字开始。显式传 NULL 会返回 NULL。迁移时保留旧表达式传入的 IV 个数和顺序。

## 逐个核对 64 位和 128 位重载 {#width}

```sql
WITH input(t, b) AS (VALUES ('abc'::text, decode('616263', 'hex')))
SELECT hash.legacy_hash64(t, 'spooky') = hash.legacy_hash64(b, 'spooky') AS no_iv,
       hash.legacy_hash64(t, 'spooky', 7) = hash.legacy_hash64(b, 'spooky', 7) AS one_iv,
       hash.legacy_hash64(t, 'spooky', 7, 11) = hash.legacy_hash64(b, 'spooky', 7, 11) AS two_ivs
FROM input;
```

```text
t | t | t
```

```sql
WITH input(t, b) AS (VALUES ('abcdefg'::text, decode('61626364656667', 'hex')))
SELECT encode(hash.legacy_hash128(b, 'lookup2'), 'hex') AS stored_hex,
       hash.legacy_hash128(t, 'lookup2') = hash.legacy_hash128(b, 'lookup2') AS no_iv,
       hash.legacy_hash128(t, 'spooky', 7) = hash.legacy_hash128(b, 'spooky', 7) AS one_iv,
       hash.legacy_hash128(t, 'spooky', 7, 11) = hash.legacy_hash128(b, 'spooky', 7, 11) AS two_ivs
FROM input;
```

```text
2c76e6b9ef60e9610000000000000000 | t | t | t
```

旧 128 位输出依次写出第一个、第二个工作字，每个字各用小端序。短输出算法的高位可能为零。迁移时直接与旧库取出的二进制样本逐字节比较。

## 保留整数折叠与混合规则 {#integers}

```sql
SELECT hash.legacy_int32(4294967297::bigint, 'wang32')
         = hash.legacy_int32(0::integer, 'wang32') AS folded,
       hash.legacy_int64(42::bigint, 'wang64') AS mixed64;
```

```text
t | 1098236396662648698
```

32 位算法可选 `wang32`、`wang32mult`、`jenkins`。若输入为 bigint，先将高低各 32 位异或。64 位入口可选 `wang64` 或 `wang64to32`。表达式索引、路由列和客户端接口都应保留旧系统期望的结果类型。

## 保持 pg_xxhash 的文本与二进制格式 {#xxhash-wire}

```sql
SELECT lpad(to_hex(hash.xxh32('')), 8, '0')::varchar AS old_xxh32,
       encode(substring(int8send(hash.xxh32('')) FROM 5), 'hex') AS old_xxh32b_hex,
       encode(int8send(hash.xxh64('')), 'hex') AS old_xxh64b_hex;
```

```text
02cc5d05 | 02cc5d05 | ef46db3751d8e999
```

旧 64 位文本入口对 XXH64 或 XXH3-64 的结果做 `lpad(to_hex(...),16,'0')::varchar`。二进制入口用 `int8send`。旧 128 位接口有 `xxh3_128` 和 `xxh128` 两种拼写，`hash.xxh3_128` 的结果可直接用于二进制接口，文本接口再做 `encode(...,'hex')::varchar`。扩展仓库的 `test/migration.tsv` 收录了保持旧 SQL 类型的全部 29 条改写。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `hash.legacy_hash32(data bytea, algorithm text)` | `bigint` | <span id="legacy_hash32"></span>复算字节的 32 位 hashlib 值，采用原有的默认初值。 |
| `hash.legacy_hash32(data bytea, algorithm text, iv integer)` | `bigint` | 复算字节的 32 位 hashlib 值，显式传入第一个 IV。 |
| `hash.legacy_hash32(data text, algorithm text)` | `bigint` | 复算文本的 32 位 hashlib 值，采用原有的默认初值。 |
| `hash.legacy_hash32(data text, algorithm text, iv integer)` | `bigint` | 复算文本的 32 位 hashlib 值，显式传入第一个 IV。 |
| `hash.legacy_hash64(data bytea, algorithm text)` | `bigint` | <span id="legacy_hash64"></span>复算字节的 64 位 hashlib 值，采用原有的默认初值。 |
| `hash.legacy_hash64(data bytea, algorithm text, iv1 bigint)` | `bigint` | 复算字节的 64 位 hashlib 值，显式传入第一个 IV。 |
| `hash.legacy_hash64(data bytea, algorithm text, iv1 bigint, iv2 bigint)` | `bigint` | 复算字节的 64 位 hashlib 值，显式传入两个 IV。 |
| `hash.legacy_hash64(data text, algorithm text)` | `bigint` | 复算文本的 64 位 hashlib 值，采用原有的默认初值。 |
| `hash.legacy_hash64(data text, algorithm text, iv1 bigint)` | `bigint` | 复算文本的 64 位 hashlib 值，显式传入第一个 IV。 |
| `hash.legacy_hash64(data text, algorithm text, iv1 bigint, iv2 bigint)` | `bigint` | 复算文本的 64 位 hashlib 值，显式传入两个 IV。 |
| `hash.legacy_hash128(data bytea, algorithm text)` | `bytea` | <span id="legacy_hash128"></span>复算字节的 128 位 hashlib 值，采用原有的默认初值。 |
| `hash.legacy_hash128(data bytea, algorithm text, iv1 bigint)` | `bytea` | 复算字节的 128 位 hashlib 值，显式传入第一个 IV。 |
| `hash.legacy_hash128(data bytea, algorithm text, iv1 bigint, iv2 bigint)` | `bytea` | 复算字节的 128 位 hashlib 值，显式传入两个 IV。 |
| `hash.legacy_hash128(data text, algorithm text)` | `bytea` | 复算文本的 128 位 hashlib 值，采用原有的默认初值。 |
| `hash.legacy_hash128(data text, algorithm text, iv1 bigint)` | `bytea` | 复算文本的 128 位 hashlib 值，显式传入第一个 IV。 |
| `hash.legacy_hash128(data text, algorithm text, iv1 bigint, iv2 bigint)` | `bytea` | 复算文本的 128 位 hashlib 值，显式传入两个 IV。 |
| `hash.legacy_int32(n bigint, algorithm text)` | `bigint` | <span id="legacy_int32"></span>先将 bigint 的高低各 32 位异或，再用历史 32 位整数算法计算。 |
| `hash.legacy_int32(n integer, algorithm text)` | `bigint` | 使用指定的历史 32 位整数混合算法。 |
| `hash.legacy_int64(n bigint, algorithm text)` | `bigint` | <span id="legacy_int64"></span>对 bigint 执行历史整数算法 wang64 或 wang64to32。 |
{.fields meta="type"}
