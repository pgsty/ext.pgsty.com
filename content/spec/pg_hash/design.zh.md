---
title: "pg_hash 接口设计"
linkTitle: "接口设计"
weight: 25
icon: "fa-solid fa-pen-ruler"
description: "pg_hash 在固定的 hash 模式中提供哈希、校验和、消息认证和分桶函数。本文规定 PostgreSQL 15–19 的 57 个 SQL 签名，以及如何重算 hashlib 和 xxhash 用户已经存储的结果。"
date: 2026-12-02T00:00:00+08:00
author: "Codex"
draft: true
spec_status: maintained
---

## 范围与状态 {#about}

本文维护 `pg_hash` 0.1.0 的 25 个名称与 57 个签名。2026-12-01 初稿由 Claude 撰写，2026-12-02 由 Codex 按合集迁移审查修订。@Ron 确认收录 hashlib 历史算法、取消其旧 SQL 名，保留跳跃一致性分桶和文本的数据库编码语义。FarmHash 由设计者选定冻结的 Fingerprint64。首版用 C / PGXS 实现，SQL 扩展名为 `pg_hash`，control 固定 `schema = 'hash'`、`relocatable = false`，目标为 PG 15–19 同一份 SQL 对象清单。`trusted = true` 以安装及升级脚本通过审查为发布前提。[设计沿革](/zh/spec/archive/pg_hash/review-claude/) · [共同设计约定](/zh/spec/extension-design/)

调用者用限定名指定算法及输入类型。例如，下面两条查询在五个目标大版本上都采用同一写法，输入均为 ASCII 字节 `123456789`。

```sql
SELECT hash.crc(pg_catalog.decode('313233343536373839', 'hex'), 'CRC-32/ISO-HDLC'); -- 3421780262
SELECT hash.crc(pg_catalog.decode('313233343536373839', 'hex'), 'CRC-32/ISCSI');    -- 3808858755
```

## 设计规则 {#rules}

1. **名称与解析。** `compression`、`codec`、`hash`、`agg` 各模式以限定名提供公开接口，模式内按参数区分重载。PG 18 起内核已提供 `crc32`、`crc32c`。本扩展在所有版本均通过 `hash.crc` 提供这两个参数集。[内核 CRC 声明][core-crc]
2. **固定算法与算法集合。** XXH64、SipHash-2-4 等固定算法各有函数名。CRC 按 RevEng 参数集、HMAC 按摘要算法分派，两者都必填 `algorithm text`。历史五族按旧算法表分派，以便重算既有值。参数顺序为数据、伴随数据或密钥、必填算法名、可选种子或 IV。需要审计索引选择了哪种算法时，固定函数看函数名，分派函数还要看索引表达式中的实参。
3. **输入与返回。** 字节输入以 `bytea` 的有效载荷为准，对应的 `text` 重载读取数据库编码的字节。哈希结果按位宽返回 `bigint` 或 `bytea`；分桶返回 `integer`，算法目录返回行集。十六进制、网络序字节和旧有符号整数由调用端显式转换。见[输入](#input)和[返回值](#output)。
4. **省略与 NULL。** 56 个带参标量函数都声明 `IMMUTABLE STRICT PARALLEL SAFE`。任一实参显式为 SQL NULL，直接返回 NULL。规范种子可省略，缺省值为 0；历史 IV 用不同元数的重载保留旧规则。无参目录声明 `IMMUTABLE PARALLEL SAFE`，没有可传 NULL 的参数。全部 57 个签名均使用默认 `LEAKPROOF = false`。
5. **稳定性。** 算法及变体、字节序、种子、CRC 参数表随扩展版本固化。改变已有输入的结果须另取函数名或算法标识。调用过程无需 GUC、可写登记表、预加载、后台进程或额外安装的扩展。

## 函数一览 {#reference}

首版共 **25 个公开名称、57 个 SQL 签名**。通用哈希 14 名 / 28 签名，校验和及目录 3 / 5，摘要和 HMAC 2 / 4，分桶 1 / 1，历史哈希 5 / 19。规范接口共 38 个签名。`data` 展开为 `bytea`、`text` 两个具体输入类型；带 `DEFAULT` 的函数在目录中只算一个签名。下表参数名也是命名调用的契约。

### 通用哈希 {#ref-hash}

| 函数 | 返回 | 算法与种子 |
| --- | --- | --- |
| `hash.xxh32(data, seed bigint DEFAULT 0)` | `bigint` | XXH32，32 位种子 |
| `hash.xxh64(data, seed bigint DEFAULT 0)` | `bigint` | XXH64，64 位种子 |
| `hash.xxh3_64(data, seed bigint DEFAULT 0)` | `bigint` | XXH3 的 64 位输出，64 位种子 |
| `hash.xxh3_128(data, seed bigint DEFAULT 0)` | `bytea` | XXH3 的 128 位输出，64 位种子 |
| `hash.murmur3_x86_32(data, seed bigint DEFAULT 0)` | `bigint` | MurmurHash3 x86_32，32 位种子 |
| `hash.murmur3_x64_128(data, seed bigint DEFAULT 0)` | `bytea` | MurmurHash3 x64_128，32 位种子 |
| `hash.murmur2_32(data, seed bigint DEFAULT 0)` | `bigint` | MurmurHash2，32 位种子 |
| `hash.murmur2_64a(data, seed bigint DEFAULT 0)` | `bigint` | MurmurHash64A，64 位种子 |
| `hash.fnv1_32(data)`、`hash.fnv1a_32(data)` | `bigint` | FNV-1、FNV-1a，各自的 32 位初值 |
| `hash.fnv1_64(data)`、`hash.fnv1a_64(data)` | `bigint` | FNV-1、FNV-1a，各自的 64 位初值 |
| `hash.farm_fingerprint64(data)` | `bigint` | FarmHash 固定的 Fingerprint64 |
| `hash.siphash24(data, key bytea)` | `bigint` | SipHash-2-4，两个数据重载的密钥都是 16 字节 |

### 校验和 {#ref-checksum}

| 函数 | 返回 | 含义 |
| --- | --- | --- |
| `hash.crc(data, algorithm text)` | `bigint` | 按必填的规范名或别名选取固定参数集 |
| `hash.crc_algorithms()` | `TABLE(...)` | 每个参数集一行，九列的类型和 NULL 约定见 [CRC 目录](#crc) |
| `hash.adler32(data)` | `bigint` | RFC 1950 的 Adler-32 |

### 摘要与消息认证 {#ref-digest}

| 函数 | 返回 | 含义 |
| --- | --- | --- |
| `hash.sha1(data)` | `bytea` | SHA-1 原始摘要，20 字节 |
| `hash.hmac(data bytea, key bytea, algorithm text)` | `bytea` | RFC 2104 HMAC |
| `hash.hmac(data text, key text, algorithm text)` | `bytea` | 数据与密钥均按数据库编码取字节 |

HMAC 接受 `md5`、`sha1`、`sha224`、`sha256`、`sha384`、`sha512`，依次返回 16、20、28、32、48、64 字节。算法名按 ASCII 大小写匹配，空名、外部提供方附加的名字或未知名字报 `22023`。`hash.hmac` 与 pgcrypto 的值对照只覆盖双方支持且运行环境允许的算法、相同数据字节与密钥字节。pgcrypto 还会向 OpenSSL 查找摘要；本扩展的六项取自 PostgreSQL 的服务端枚举。[内核摘要枚举][core-hashes] · [pgcrypto 的摘要查找][crypto-provider] · [RFC 2104](https://www.rfc-editor.org/rfc/rfc2104)

### 分桶 {#ref-bucket}

`hash.jump_consistent(key bigint, num_buckets integer) → integer`。`key` 的全部 64 位均参与计算，负键按同一无符号位型处理。`num_buckets` 必须大于 0，否则报 `22023`。合法结果位于 0 至 `num_buckets - 1`。

### 历史路由与落盘值 {#ref-hashlib}

下表每对圆括号对应一个参数列表。`D` 分别展开为 `text` 和 `bytea`，其余类型和形参名按表原样使用。五族共 19 个签名，全部没有 SQL `DEFAULT`（`pronargdefaults = 0`）。省略 IV 时解析到参数较少的重载。每个旧签名的替换表达式见[迁移表](#migration)。

| 公开函数 | 输入及重载 | 返回 | 签名数 |
| --- | --- | --- | ---: |
| `hash.legacy_hash32` | `(data D, algorithm text)`、`(data D, algorithm text, iv integer)` | `bigint`，低 32 位零扩展 | 4 |
| `hash.legacy_hash64` | `(data D, algorithm text)`、`(data D, algorithm text, iv1 bigint)`、`(data D, algorithm text, iv1 bigint, iv2 bigint)` | `bigint`，保留 64 位 | 6 |
| `hash.legacy_hash128` | `(data D, algorithm text)`、`(data D, algorithm text, iv1 bigint)`、`(data D, algorithm text, iv1 bigint, iv2 bigint)` | `bytea`，16 字节 | 6 |
| `hash.legacy_int32` | `(n integer, algorithm text)`、`(n bigint, algorithm text)` | `bigint`，低 32 位零扩展 | 2 |
| `hash.legacy_int64` | `(n bigint, algorithm text)` | `bigint`，保留 64 位 | 1 |

## 取字节 {#input}

`bytea` 取全部有效载荷，包括零字节；空串按零字节长消息计算。`text` 按数据库编码取字符串的原始字节，忽略排序规则，无终止零、大小写折叠或 Unicode 归一化。这是 @Ron 于 2026-12-01 确认的输入契约，与内核 `md5(text)` 一致；数据库编码在建库时确定。跨库协议可以统一指定 UTF-8，如 `hash.xxh64(pg_catalog.convert_to(t, 'UTF8'))`。例如 é 在 LATIN1 是 `e9`，在 UTF8 是 `c3a9`；HMAC 的文本密钥跨库时也要按协议转成字节。`convert_to` 在内核中标为 `STABLE`；需要对统一编码后的字节建表达式索引时，可以先将该 `bytea` 存入普通列，再对列调用哈希函数。[内核读取 text 的实现][core-md5] · [字符集转换的易变性][core-convert]

原设计在 PG 18.7 用同形的 `xxh64` 桩核对过名称解析。下表是解析结果，算法值另按[参考向量](#vectors)验收。

| 调用或实参 | 解析结果 |
| --- | --- |
| `hash.xxh64('abc')`、`hash.xxh64('abc', seed => 42)` | 选 `text` 重载 |
| `hash.xxh64('\x00ff')` | 默认 `standard_conforming_strings = on` 时对六个文本字符求值 |
| `hash.xxh64('\x00ff'::bytea)` | 对 `00 ff` 两个字节求值 |
| `varchar`、`char(n)`、`name` 或基于 `text` 的域 | 可转换到 `text` 重载，按转换后的文本求值 |
| `bigint`、`uuid`、`jsonb`、`timestamptz` | 无相应重载；按协议显式用 `int8send(id)`、`uuid_send(u)` 或文本表示 |
| `hash.xxh64(NULL)`、`hash.xxh64('abc', NULL::bigint)` | 返回 SQL NULL |

## 返回值 {#output}

- 32 位及以下的哈希和校验值零扩展到 `bigint`，CRC 的 33–63 位结果也非负。64 位结果原样放入有符号 `bigint`，最高位为 1 时 SQL 显示负数。`to_hex(h)` 可读出十六进制，`int8send(h)` 给出 8 个大端字节。
- 还原历史 `int4` 时用 `h::bit(32)::integer`，其中 `h` 是 0 到 4294967295 的 `bigint`。结果等价于最高位为 1 时先减去 4294967296，再转 `integer`；例如 `4294967295::bigint::bit(32)::integer` 得 −1。直接将该值转 `integer` 会溢出。[内核的位串转换][core-bits]
- `xxh3_128` 按 xxHash 规范先写高 64 位再写低 64 位，各自大端。`murmur3_x64_128` 按参考小端实现写 `h1`、`h2`，每个字小端。`legacy_hash128` 遵循下文的旧输出布局。SHA-1 与 HMAC 按各自标准的摘要字节顺序返回。[xxHash 规范][xx-spec] · [MurmurHash3 参考实现][murmur3] · [Guava 的 128 位结果](https://github.com/google/guava/blob/v33.4.0/guava/src/com/google/common/hash/Murmur3_128HashFunction.java#L179-L190)

## 种子与密钥 {#seed}

八个带 `seed` 的规范哈希函数采用 `seed bigint DEFAULT 0`，参数位置可参照内核算子类支持函数 `hashtextextended(key, seed)`。该内核函数的种子必填，此处将 0 规定为 SQL 缺省值。32 位种子接受 0 至 4294967295，越界报 `22023`。64 位种子接受 `bigint` 的全部位型，−1 表示全 1。FNV、FarmHash 指纹、CRC、Adler-32 和 SHA-1 各用算法规定的初值。[内核哈希声明][core-seed]

`siphash24` 的密钥必须恰为 16 字节，前 8 字节按小端读作 `k0`，后 8 字节按小端读作 `k1`；其他长度报 `22023`。HMAC 接受任意长度的非 NULL 密钥，包括空串。历史 IV 的有效范围与规范 `seed` 不同，见[历史位型](#hashlib)。

## CRC 目录 {#crc}

`hash.crc(data, algorithm)` 在 PG 15–19 共用一张编译进扩展的表。首版冻结 2026-12-02 读取的 RevEng `all.htm`，原件 SHA-256 为 `18b47f524998ae38890ed5f83d2feb17fa97a0130aff1df2b1af7e29ed269e5d`。113 个具名参数模型中取宽度不超过 64 的 112 个，余下一个是 `CRC-82/DARC`。规范名和同一目录列明的别名都可输入，按 ASCII 大小写比较，空白不剥除；空名、未知名或未收录的模型报 `22023`。已有规范名、别名及其参数一经发布即冻结。[RevEng 参数目录][reveng]

`hash.crc_algorithms()` 无输入参数，按以下顺序返回九个 OUT 列。

```sql
RETURNS TABLE (
    name text, aliases text[], width integer, poly bigint, init bigint,
    refin boolean, refout boolean, xorout bigint, check_value bigint
)
```

目录中 `pronargs = 0`、`proretset = true`、`prorettype = record`，九个 `proargmodes` 均为 `t`（`RETURNS TABLE` 列），`proisstrict = false`。每个规范名恰有一行，九列都非 NULL。无别名时 `aliases` 为 `'{}'::text[]`，有别名时，数组保留冻结目录的拼写和列出顺序，不含 NULL、重复项或规范名本身。`poly` 为省略最高次项的生成多项式，`init` 和 `xorout` 是初值和输出异或值，`refin`、`refout` 是输入、输出反射标志。位字段与 `check_value` 遵循 `crc` 的 `bigint` 位型规则。`check_value` 是对 ASCII 字节 `123456789` 的结果。目录不读取系统表、GUC、外部文件或运行时库清单，因此标 `IMMUTABLE`；需要稳定显示顺序的调用写 `ORDER BY name COLLATE "C"`。下面的验收查询应返回 `true`。

```sql
SELECT count(*) = 112
   AND count(DISTINCT c.name) = 112
   AND count(*) FILTER (WHERE c IS NOT NULL) = 112
   AND bool_and(pg_catalog.array_position(c.aliases, NULL::text) IS NULL)
   AND bool_and(hash.crc(pg_catalog.decode('313233343536373839', 'hex'), c.name)
                IS NOT DISTINCT FROM c.check_value) AS catalog_ok
FROM hash.crc_algorithms() AS c;
```

例如 `CRC-32/ISO-HDLC` 一行的 `aliases` 为 `{CRC-32,CRC-32/ADCCP,CRC-32/V-42,CRC-32/XZ,PKZIP}`，`width` 为 32，`poly` 为 79764919，`init`、`xorout` 均为 4294967295，`refin`、`refout` 均为 true，`check_value` 为 3421780262（`0xcbf43926`）。`CRC-32/ISCSI` 的 `poly` 为 517762881，`check_value` 为 3808858755（`0xe3069283`）。PG 18、19 可用同一个 `bytea` 对照 `pg_catalog.crc32(d)`、`pg_catalog.crc32c(d)`；PG 15–17 用相同的目录向量。两个调用在五个版本上始终写成 `hash.crc(d, 'CRC-32/ISO-HDLC')` 和 `hash.crc(d, 'CRC-32/ISCSI')`。验收还要逐个把别名代入，检查它与规范名的结果相同。[内核声明与返回类型][core-crc]

## hashlib 的历史位型 {#hashlib}

软件包 `pg_hashlib` 的 SQL 扩展名是 `hashlib`。重算基准固定为 1.1 的安装 SQL 和实现 `08d47c7`。旧 SQL 参数均未命名，所有重载均为 `STRICT`。新 `hash` 模式只创建[五个历史族](#ref-hashlib)，算法名按旧实现逐字节、区分大小写匹配。以下初值指送入算法的工作字，算法实际使用哪些位由旧实现决定。[安装 SQL][hlib-sql] · [算法名查找][hlib-lookup]

| 历史族 | 算法与输入 | 省略 IV 和结果位型 |
| --- | --- | --- |
| `legacy_hash32` | 数据为 `text` 或 `bytea`，必填算法名。显式 `iv` 接受整个有符号 `int4` 域，负值按旧 C 有符号扩展后写入 64 位工作字（−1 对应 64 个 1） | 省略时 `lookup2` 的首字为 3923095，其他算法为 0。取结果首字的低 32 位，零扩展为 `bigint` |
| `legacy_hash64` | 同两种数据类型。显式 `iv1`、`iv2` 分别保留传入 `bigint` 的全部 64 位 | 首 IV 省略时按上述算法表取初值，第二 IV 省略时为 0。首结果字按同位型返回 `bigint` |
| `legacy_hash128` | 同两种数据类型和两个 `bigint` IV | 两个工作字起始均为 0，仅显式给出的 IV 覆盖对应位置，`lookup2` 在此也从 0 开始。依次输出结果字 `io[0]`、`io[1]`，各 8 字节小端 |
| `legacy_int32` | `integer` 路径直接处理 32 位；`bigint` 路径先把高、低 32 位异或，取低 32 位，再调用同一个 32 位算法 | 无 IV，32 位结果零扩展为 `bigint`。迁移已有 `bigint` 列应保留其类型 |
| `legacy_int64` | 输入为 `bigint`，完整 64 位交给 64 位算法 | 无 IV，保留旧 `int8` 的全部结果位，包括 `wang64to32` 的旧 SQL 返回类型 |

三个字节族均接受 `city64`、`city128`、`crc32`、`lookup2`、`lookup3`、`lookup3be`、`lookup3le`、`murmur3`、`md5`、`pgsql84`、`siphash24`、`spooky`。整数 32 位族只接受 `wang32`、`wang32mult`、`jenkins`，64 位族只接受 `wang64`、`wang64to32`。旧 C 对未知名直接调用 `elog(ERROR)`，PostgreSQL 默认赋予 `XX000`。新入口对同一输入报 `22023`。按 SQLSTATE 分支的调用方需要相应修改，这是 `hashlib` 整包迁移的条件。[内核默认错误码][core-elog] · [XX000 的定义][core-xx000] · [初值与算法表][hlib-algs] · [旧错误分支][hlib-error] · [32/64 位 IV][hlib-iv] · [128 位输出][hlib-128] · [整数宽度和折叠][hlib-int]

持久化值的基线是 PGSTY 发布的 x86_64、aarch64 小端结果。上游标记 `city64`、`city128`、`lookup2`、`lookup3`、`murmur3`、`pgsql84`、`spooky` 七项随 CPU 端序变化；来自大端机器的旧值需另作来源验证。历史 CityHash 取 1.0.3。验收以旧实现的变体、截断和输出布局为准，相同的算法字符串在规范接口中可能代表不同的变体或不同的 IV。[上游算法及端序表][hlib-readme]

## 与旧扩展的对应 {#migration}

### hashlib 1.1 的 19 个签名 {#migration-hashlib}

左栏的 `old` 指旧扩展实际安装的模式。下例给出各表达式的实参类型；替换 `SELECT` 列表中的表达式即可检查表内任一行。`t` 和 `b` 分别演示文本和二进制输入，`i` 是 `int4`，`p`、`q` 是 `int8`。旧库中显式传 NULL 的位置在新调用中照传，依靠 `STRICT` 保留 NULL；省略的 IV 维持省略。以下都是设计验收用 SQL。

```sql
WITH v(t,b,a,i,p,q,n4,n8,a32,a64) AS (
    VALUES ('abc'::text, pg_catalog.decode('616263','hex'), 'lookup2'::text,
            -1::integer, -1::bigint, 2::bigint, 7::integer, 4294967297::bigint,
            'wang32'::text, 'wang64'::text)
)
SELECT hash.legacy_hash32(t,a)::bit(32)::integer FROM v;
```

| 旧调用 | 新 SQL 表达式，保留原结果类型 |
| --- | --- |
| `old.hash_string(t,a)` | `hash.legacy_hash32(t,a)::bit(32)::integer` |
| `old.hash_string(b,a)` | `hash.legacy_hash32(b,a)::bit(32)::integer` |
| `old.hash_string(t,a,i)` | `hash.legacy_hash32(t,a,i)::bit(32)::integer` |
| `old.hash_string(b,a,i)` | `hash.legacy_hash32(b,a,i)::bit(32)::integer` |
| `old.hash64_string(t,a)` | `hash.legacy_hash64(t,a)` |
| `old.hash64_string(b,a)` | `hash.legacy_hash64(b,a)` |
| `old.hash64_string(t,a,p)` | `hash.legacy_hash64(t,a,p)` |
| `old.hash64_string(b,a,p)` | `hash.legacy_hash64(b,a,p)` |
| `old.hash64_string(t,a,p,q)` | `hash.legacy_hash64(t,a,p,q)` |
| `old.hash64_string(b,a,p,q)` | `hash.legacy_hash64(b,a,p,q)` |
| `old.hash128_string(t,a)` | `hash.legacy_hash128(t,a)` |
| `old.hash128_string(b,a)` | `hash.legacy_hash128(b,a)` |
| `old.hash128_string(t,a,p)` | `hash.legacy_hash128(t,a,p)` |
| `old.hash128_string(b,a,p)` | `hash.legacy_hash128(b,a,p)` |
| `old.hash128_string(t,a,p,q)` | `hash.legacy_hash128(t,a,p,q)` |
| `old.hash128_string(b,a,p,q)` | `hash.legacy_hash128(b,a,p,q)` |
| `old.hash_int4(n4,a32)` | `hash.legacy_int32(n4,a32)::bit(32)::integer` |
| `old.hash_int4(n8,a32)` | `hash.legacy_int32(n8,a32)::bit(32)::integer` |
| `old.hash_int8(n8,a64)` | `hash.legacy_int64(n8,a64)` |

这五组分别有 4、6、6、2、1 个签名。`hash.legacy_hash32(t,'lookup2')`、`hash.legacy_hash32(t,'lookup2',0)`、`hash.legacy_hash32(t,'lookup2',NULL::integer)` 应分别走算法初值、显式零、SQL NULL 三条路径。`hash.legacy_int32(4294967297::bigint,'wang32')` 的折叠输入应为 0。旧回归中 `hash_string('a','crc32')` 得 −390611389，新 32 位结果为 3904355907，经 `::bit(32)::integer` 应重现该负值。[旧回归第 7–11 行][hlib-signed] · [旧 19 个声明][hlib-sql] · [旧整数实现][hlib-int]

### xxhash 0.0.1 的 10 个签名 {#migration-xxhash}

以下 `t` 均为 `text`，旧函数的种子为 0。文本按数据库编码输入，五个十六进制结果用小写、保留前导零，最外层 `::varchar` 保留旧 SQL 类型。旧函数的 `varchar(8/16/32)` 在 PostgreSQL 函数目录中记录为 `varchar`；`lpad` 和 `encode` 的结果类型都是 `text`。[旧安装 SQL][xx-sql] · [内核 lpad][core-lpad] · [内核 encode][core-encode]

| 旧调用 | 新 SQL 表达式，保留原结果类型 |
| --- | --- |
| `old.xxh32(t)` | `pg_catalog.lpad(pg_catalog.to_hex(hash.xxh32(t)), 8, '0')::varchar` |
| `old.xxh64(t)` | `pg_catalog.lpad(pg_catalog.to_hex(hash.xxh64(t)), 16, '0')::varchar` |
| `old.xxh3_64(t)` | `pg_catalog.lpad(pg_catalog.to_hex(hash.xxh3_64(t)), 16, '0')::varchar` |
| `old.xxh3_128(t)` | `pg_catalog.encode(hash.xxh3_128(t), 'hex')::varchar` |
| `old.xxh128(t)` | `pg_catalog.encode(hash.xxh3_128(t), 'hex')::varchar` |
| `old.xxh32b(t)` | `substring(pg_catalog.int8send(hash.xxh32(t)) FROM 5)` |
| `old.xxh64b(t)` | `pg_catalog.int8send(hash.xxh64(t))` |
| `old.xxh3_64b(t)` | `pg_catalog.int8send(hash.xxh3_64(t))` |
| `old.xxh3_128b(t)` | `hash.xxh3_128(t)` |
| `old.xxh128b(t)` | `hash.xxh3_128(t)` |

二进制结果长 4、8、16 字节。旧 32/64 位函数按网络字节序输出；旧 128 位文本使用 canonical 编码，二进制函数实际把内存中的四个 32 位字倒序发送。表中两个 128 位二进制改写按目标小端平台成立。[旧 32 位输出][xx32] · [旧 64 位输出][xx64] · [旧 128 位输出][xx128]

### 包的去留与并存 {#migration-packages}

截至 2026-12-02，指定 pgext 快照的哈希组在 PGSTY 目标小端平台上为 **1 个整包改写候选、1 个条件迁移、0 个缺入口、0 个实际下架**。只看公开函数是否都有改写，覆盖 **2/2 个包、29/29 个旧签名**。[固定目录快照][pgext]

| 已打包来源 | 有改写的旧签名 | 整包判定及理由 |
| --- | ---: | --- |
| `xxhash`（包 `pg_xxhash`） | 10/10 | 唯一整包候选。五个文本结果保留 `varchar`，五个二进制结果在目标小端平台有对应字节布局，待旧新差分。[旧安装 SQL][xx-sql] · [128 位布局][xx128] |
| `hashlib`（包 `pg_hashlib`） | 19/19 | 条件迁移。合法输入均有位型改写，未知算法的 SQLSTATE 从 `XX000` 变为 `22023`。只调用合法算法，或已调整错误处理的应用可迁移。与 `pg_base58` 使用相同的错误契约判据。[旧错误分支][hlib-error] · [合集迁移口径](/zh/spec/extension-design/#migration) |

下架验收须分模式运行旧新差分，比较 `pg_typeof`、值或原始字节、NULL 及错误，核对已有路由值，再迁移绑定旧 OID 的视图、表达式索引、生成列和应用 SQL。备份恢复与剩余依赖验收通过后，才决定旧包的退出时间。[依赖与恢复约定](/zh/spec/extension-design/#migration)

`xxh32`、`xxh64`、`xxh3_64`、`xxh3_128` 是规范算法名，与旧包的十六进制函数恰好同名。旧一参函数与新带缺省种子的两参函数在同一模式可以创建，短调用会报 `42725`；使用不同模式并限定新旧两边的名字，可以比较真实结果。`pgcrypto` 也是外部扩展，比较 `hmac` 时同样限定来源模式。

`fnvhash` 的 `fnv132(x)`、`fnv1a32(x)` 可分别改用 `hash.fnv1_32(x)`、`hash.fnv1a_32(x)`；FNV-0 及旧 64 位文本格式仍由旧项目承担。`pgcrypto.digest(x,'sha1')` 可改用 `hash.sha1(x)`，受支持的 `hmac(d,k,algorithm)` 可改用 `hash.hmac(d,k,algorithm)`。`fnvhash` 在指定快照中未打包，pgcrypto 是另有职责的 contrib 扩展，两项仅计为函数级对照。[fnvhash 的旧重载][fnv-old] · [pgcrypto 安装 SQL][crypto-sql]

## 聚合、校验位与首版边界 {#non-goals}

有序字节流的摘要取决于拼接顺序。小输入可先按唯一顺序拼接，再调用固定摘要函数。下面假设 `chunk` 是 `bytea`，`(seq, id)` 唯一确定顺序。空分隔符不插入字节，`string_agg` 跳过 NULL 块。只有一个零长度块时仍会计算空消息的摘要。

```sql
SELECT hash.sha1(pg_catalog.string_agg(chunk, ''::bytea ORDER BY seq, id))
FROM chunks;
```

空组或全是 NULL 时，上式返回 NULL。协议将空组定义为空消息时，可在外层摘要之前用 `COALESCE(pg_catalog.string_agg(chunk, ''::bytea ORDER BY seq, id), ''::bytea)`。拼接要在内存中形成一个完整的 `bytea`，受 PostgreSQL 单值大小和可用内存限制。首版不收有序增量哈希聚合；后续有需要跨越单值大小的真实字节流时，由 `pg_hash` 评估。旧 `sha256_agg` 对编码后的各行计算摘要，自有行编码契约。[内核字节拼接聚合][core-stringagg] · [旧聚合与行编码][ordered-old]

无序行集或整表指纹也在首版范围外。跨库复算须先规定每列的类型和长度边界、NULL 的编码及重复行的重数。`bit_xor(hash.xxh3_64(b))` 会抵消出现偶数次的相同值，例如 `{a,b,b}` 与 `{a}` 得到同一结果。依赖无序行指纹的用户继续使用原项目。[内核整数异或聚合][core-xor] · [pg_row_hashes 的异或聚合][unordered-old]

独立校验位用于生成或验证号码，例如 Luhn，归 `pg_hash` 下一批待证，有具体用户及向量后再定入口。Base58Check、Bech32、Bech32m 的内嵌校验随格式的编解码一起由 `codec` 负责。首版 57 个签名不含这两类校验位，也不含聚合。[合集范围](/zh/spec/extension-design/#scope)

普通 MD5 和 SHA-2 摘要由 PostgreSQL 内核提供。SHA-3、BLAKE2、SM3 等可向配置相应 OpenSSL 提供方的 pgcrypto 查询；`pg_hash` 首版只收[列出的摘要和 HMAC](#ref-digest)。历史 CityHash 1.0.3 通过 `legacy_*` 字节族提供，持久化的 FarmHash 指纹使用 `farm_fingerprint64`。其他系统专有的分区规则和通用无符号整数类型在范围外。

## 实现、权限与资源 {#objections}

扩展用 C / PGXS 实现。xxHash 和历史算法固定来源版本，随分发物保留相应许可及署名。SHA-1 调用 PostgreSQL 的 `pg_cryptohash_*`，HMAC 调 `pg_hmac_*`；运行环境不允许所选摘要时向调用方报错，不改用其他算法。安装无需另加动态库、预加载模块或后台服务。扩展创建本页列出的函数，在固定模式内提供服务，无持久化状态。[内核摘要接口][core-hashes] · [内核 HMAC 接口][core-hmac] · [安装与授权](/zh/spec/extension-design/#installation)

首版保留 PostgreSQL 的默认 `LEAKPROOF = false`，适用于全部 57 个签名，包括目录函数。内核给自己的 `md5`、`sha256` 和 CRC 函数单独标记了 `LEAKPROOF`；这里的算法名、种子范围、密钥长度、桶数会触发参数检查。标量按单次输入处理，长值可能需要解 TOAST，没有扩展级内存 GUC。并行 worker 可以独立求值；取消、资源不足或摘要提供方失败要传回调用者。[内核函数属性][core-leak]

## 参考向量 {#vectors}

以下是实现和迁移验收使用的期望值。文本样例只含 ASCII，`\x` 表示 `bytea` 的十六进制显示。非 ASCII、零字节和不同数据库编码另按[输入契约](#input)验收。

| 函数 | 固定输入与期望值 |
| --- | --- |
| `xxh32`、`xxh64`、`xxh3_64`、`xxh3_128` | 空输入、种子 0，依次为 46947589、−1205034819632174695、3244421341483603138、`\x99aa06d3014798d86001c324468d497f`。长输入及非零种子取 [xxHash v0.8.3 向量][xx-vectors] |
| `murmur3_x86_32`、`murmur3_x64_128`、`murmur2_32`、`murmur2_64a` | SMHasher 整组测试的 verification code 依次为 `B0F57EE3`、`6384BA69`、`27864C1E`、`1F0D3804`。[SMHasher 算法表][sm-check] |
| `fnv1_32`、`fnv1a_32`、`fnv1_64`、`fnv1a_64` | 分别按 FNV-1、FNV-1a 的先乘后异或、先异或后乘规则验值。`fnv1a_32('foobar')` 为 3214735720。[RFC 9923](https://www.rfc-editor.org/rfc/rfc9923.html) |
| `farm_fingerprint64` | BigQuery 样例的 ASCII 字节 `1footrue` 得 −1541654101129638711。[FarmHash 的固定指纹][farm] · [BigQuery 样例][bq-farm] |
| `siphash24` | 密钥为顺序字节 `00` 至 `0f`，空输入得 8246050544436514353。其余长度逐条比 [SipHash 参考向量][sip-vectors] |
| `crc`、`crc_algorithms` | 对目录的 112 行分别核对九列和 ASCII `123456789` 的结果，ISO-HDLC 为 3421780262，ISCSI 为 3808858755；别名应得同值。[CRC 目录验收](#crc) |
| `adler32` | ASCII `123456789` 得 152961502。[RFC 1950](https://www.rfc-editor.org/rfc/rfc1950#section-2.2) |
| `sha1` | ASCII `abc` 得 `\xa9993e364706816aba3e25717850c26c9cd0d89d`。[RFC 3174 测试程序](https://www.rfc-editor.org/rfc/rfc3174#section-7.3) |
| `hmac` | 密钥为 20 个 `0b` 字节，消息为 ASCII `Hi There`，`sha256` 得 `\xb0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7`。六种摘要分别跑相应的 [RFC 2202](https://www.rfc-editor.org/rfc/rfc2202) 和 [RFC 4231](https://www.rfc-editor.org/rfc/rfc4231#section-4.2) 向量 |
| `jump_consistent` | 按论文的无符号 64 位键迭代，键 256、桶数 1024 得 520。另验负键、单桶和非法桶数。[参考算法](https://arxiv.org/abs/1406.2294v1) |
| `legacy_hash32/64/128`、`legacy_int32/64` | 对每个有效算法和每个旧签名复算，覆盖无 IV、显式 0、负值、显式 NULL、两个不同 IV、结果符号位为 1、`int8` 高低字不同，以及 128 位输出的两个字。按字节比较现有落盘值。[旧回归输出][hlib-tests] · [19 条改写](#migration-hashlib) |

## 发布验收与后续范围 {#open}

1. 在 PG 15–19 比对安装成员、参数名、参数类型、返回类型、缺省表达式和函数属性。以业务角色检查固定模式的 `USAGE` 和函数 `EXECUTE`，覆盖未定类型字面量、绑定参数、命名调用和显式 NULL。核对 `hash.crc` 与内核 CRC 的限定调用和输入类型。
2. 对照上述向量，分别验证 UTF8 与非 UTF8 库的文本输入、跨库显式编码和长 `bytea`。将逐算法结果、CRC 目录和普通执行与并行执行的结果逐值比较。
3. 在目标小端架构按[两份迁移表](#migration)核对 19 + 10 个旧签名。保存值、类型、错误及持久化依赖的差分结果，验证备份恢复。`pg_hash/ACCEPTANCE.md` 已记录 112 个 CRC 模型、29 条改写、70 个 Linux 组合与 Homebrew 的逐值核验，另列特定主机的吞吐及内存基线。本次复验在 M1 上运行 arm64 容器，在 M3 上运行原生 x86_64 容器，并在两台宿主机上分别对照优化前后的 CRC。七种受端序影响的历史算法仅验证了小端存量值。首次公开发行与旧包供应另行决定。
4. SipHash-1-3、SipHash 的 128 位输出、Murmur3 x86_128、独立校验位或通用 CityHash 如需立项，应提供具体调用方与固定向量。它们不计入首版清单。

[core-crc]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/include/catalog/pg_proc.dat#L8056-L8061
[core-hashes]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/include/common/cryptohash.h#L19-L37
[crypto-provider]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/contrib/pgcrypto/openssl.c#L160-L170
[core-md5]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/backend/utils/adt/cryptohashfuncs.c#L34-L50
[core-convert]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/include/catalog/pg_proc.dat#L3947-L3955
[core-bits]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/backend/utils/adt/varbit.c#L1586-L1663
[core-seed]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/include/catalog/pg_proc.dat#L1269-L1272
[core-lpad]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/include/catalog/pg_proc.dat#L3733-L3735
[core-encode]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/include/catalog/pg_proc.dat#L6260-L6263
[core-stringagg]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/include/catalog/pg_proc.dat#L5234-L5237
[core-xor]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/include/catalog/pg_proc.dat#L8813-L8815
[core-hmac]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/include/common/hmac.h#L20-L28
[core-leak]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/include/catalog/pg_proc.dat#L8056-L8081
[xx-spec]: https://github.com/Cyan4973/xxHash/blob/e626a72bc2321cd320e953a0ccf1584cad60f363/doc/xxhash_spec.md#L347-L368
[murmur3]: https://github.com/aappleby/smhasher/blob/07bb4de10a63e8cc2e1724865454eba635742383/src/MurmurHash3.cpp#L255-L332
[reveng]: https://reveng.sourceforge.io/crc-catalogue/all.htm
[hlib-sql]: https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/sql/hashlib--1.1.sql#L2-L57
[hlib-lookup]: https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/pghashlib.c#L79-L134
[hlib-error]: https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/pghashlib.c#L141-L147
[hlib-algs]: https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/pghashlib.c#L42-L72
[hlib-iv]: https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/pghashlib.c#L162-L228
[hlib-128]: https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/pghashlib.c#L239-L275
[hlib-int]: https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/pghashlib.c#L282-L329
[hlib-readme]: https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/README.rst#L86-L130
[core-elog]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/backend/utils/error/elog.c#L462-L469
[core-xx000]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/src/backend/utils/errcodes.txt#L498-L502
[hlib-signed]: https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/test/expected/test_hash.out#L7-L11
[hlib-tests]: https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/test/expected/test_hash.out
[xx-sql]: https://github.com/hatarist/pg_xxhash/blob/a12dac0d75f5e166d56780c158cf054e0732e2fd/xxhash--0.0.1.sql#L6-L21
[xx32]: https://github.com/hatarist/pg_xxhash/blob/a12dac0d75f5e166d56780c158cf054e0732e2fd/pg_xxhash.c#L22-L46
[xx64]: https://github.com/hatarist/pg_xxhash/blob/a12dac0d75f5e166d56780c158cf054e0732e2fd/pg_xxhash.c#L52-L79
[xx128]: https://github.com/hatarist/pg_xxhash/blob/a12dac0d75f5e166d56780c158cf054e0732e2fd/pg_xxhash.c#L123-L160
[pgext]: https://github.com/pgsty/pgext/blob/23340ed9d2f92cf046e0c2427988a0c821437983/db/universe.csv#L348-L349
[fnv-old]: https://github.com/amutu/fnvhash/blob/f536e411fa8b23cca1fd664e017c80ee6df42448/fnvhash--1.0.sql#L1-L59
[crypto-sql]: https://github.com/postgres/postgres/blob/5c839a2a08b9b87a349be97371fac6c5a2873b10/contrib/pgcrypto/pgcrypto--1.3.sql#L6-L24
[ordered-old]: https://github.com/danolivo/sha256_agg/blob/1f544730106e8599cda7f2e08a34b7382de73384/sha256_agg--1.0.sql#L19-L34
[unordered-old]: https://github.com/ibotty/pg-row-hashes/blob/a654208eba84d767f8d25656ab01d154a86d594c/src/xor_agg.rs#L8-L28
[xx-vectors]: https://github.com/Cyan4973/xxHash/blob/e626a72bc2321cd320e953a0ccf1584cad60f363/tests/sanity_test_vectors.h
[sm-check]: https://github.com/aappleby/smhasher/blob/07bb4de10a63e8cc2e1724865454eba635742383/src/main.cpp#L71-L80
[farm]: https://github.com/google/farmhash/blob/9d99331eb762e9ee22fd97d15a594525ad98310a/src/farmhash.h#L145-L153
[bq-farm]: https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/hash_functions#farm_fingerprint
[sip-vectors]: https://github.com/veorq/SipHash/blob/32d067603b93b47828700880649198e0bfbbcffa/vectors.h#L3-L14
