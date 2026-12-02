---
title: "pg_hash 旧接口与迁移"
linkTitle: "旧接口与迁移"
weight: 10
icon: "fa-solid fa-code-compare"
description: "设计草案，未发布。按上游安装 SQL 核对旧函数的重载、IV、返回类型和字节序，并给出保留旧路由值的迁移步骤。"
draft: true
spec_status: archived
aliases:
  - /spec/pg_hash/compatibility/
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_hash 工程规格](/zh/spec/pg_hash/)。

## 对照版本与来源 {#sources}

本页依据 @Ron 于 2026 年 11 月 30 日起草的母稿。下文 `hash.` 是新扩展拟提供的模式，旧扩展的实际模式从数据库目录读取。“已打包”仅指作为来源的旧扩展在 PGSTY 目录有包。新入口和验收范围见[pg_hash 主规格](/zh/spec/archive/pg_hash/)。[PGSTY 扩展目录数据](https://github.com/pgsty/pgext/blob/23340ed9d2f92cf046e0c2427988a0c821437983/db/universe.csv)

| 来源 | 处理范围 | 许可证处理 |
| --- | --- | --- |
| hashlib 1.1，已打包 | P0，19 个独立 SQL 签名。固定上游修订 `08d47c7`。 | 包装层为 PostgreSQL License，随附算法还涉及公有领域、MIT、ISC 等。按文件登记，未列明的文件另核授权。[安装 SQL](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/sql/hashlib--1.1.sql) · [COPYRIGHT](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/COPYRIGHT) |
| xxhash 0.0.1，已打包 | P0，5 个十六进制入口和 5 个二进制入口。上游 0.0.2 安装 SQL 也声明这十个签名。 | pg_xxhash 包装为 MIT，内嵌 xxHash 为 BSD-2-Clause，发行物保留两份声明。[0.0.1 安装 SQL](https://github.com/hatarist/pg_xxhash/blob/v0.0.1/xxhash--0.0.1.sql) · [0.0.2 安装 SQL](https://github.com/hatarist/pg_xxhash/blob/c42850ecab8784d874d10bfb309a0acd25280c87/xxhash--0.0.2.sql) · [LICENSE](https://github.com/hatarist/pg_xxhash/blob/v0.0.1/LICENSE) |
| spqrhash 1.2，PGSTY 目录未打包 | P1，按 SQL 重载和路由器版本分别取证。 | 目录未标明统一许可。上游 COPYRIGHT 列出部分 PostgreSQL License 和公有领域文件，未覆盖整个目录。以公开 SQL 接口、规范与结果向量独立适配，禁止复制授权不明的实现和测试代码。[控制文件](https://github.com/pg-sharding/spqrhash/blob/3859461eb18f0c669d5ed016a38d15768da84ace/spqrhash.control) · [COPYRIGHT](https://github.com/pg-sharding/spqrhash/blob/3859461eb18f0c669d5ed016a38d15768da84ace/COPYRIGHT) |
| cardano-community/pg_blake2b，PGSTY 目录未打包 | P1，标签 v1.1 使用 SQL 扩展版本 1.0。 | 包装为 MIT，内嵌 BLAKE2 按各文件的声明选择许可并保留署名。[控制文件](https://github.com/cardano-community/pg_blake2b/blob/v1.1/blake2b.control) · [包装许可证](https://github.com/cardano-community/pg_blake2b/blob/v1.1/LICENSE) · [参考算法许可选项](https://github.com/cardano-community/pg_blake2b/blob/v1.1/blake2.h) |

## hashlib 的签名、IV 与整数 {#hashlib}

下表中 `D` 表示分别创建 `text`、`bytea` 两个重载。其余位置标注输入类型。上游通过不同元数创建独立函数，未为这些参数命名，也没有 SQL `DEFAULT`。旧接口按安装 SQL 保留同样的函数身份，显式 NULL 沿用 `STRICT`。

| 位宽 | `hash` 模式内的旧签名 | SQL 返回值 |
| --- | --- | --- |
| 32 位 | `hash_string(D, text)`、`hash_string(D, text, int4)` | `integer`，有符号 32 位。第三项是 IV。 |
| 64 位 | `hash64_string(D, text)`、`hash64_string(D, text, int8)`、`hash64_string(D, text, int8, int8)` | `bigint`，第三、四项依次是 iv1、iv2。 |
| 128 位 | `hash128_string(D, text)`、`hash128_string(D, text, int8)`、`hash128_string(D, text, int8, int8)` | `bytea`，长度 16 字节。两个 IV 的 SQL 类型均为 `bigint`。 |
| 整数 | `hash_int4(int4, text)`、`hash_int4(int8, text)`、`hash_int8(int8, text)` | 前两项返回 `integer`，最后一项返回 `bigint`。 |

字符串分派接受的 12 个区分大小写的旧名称为 `lookup2`、`lookup3`、`lookup3be`、`lookup3le`、`siphash24`、`murmur3`、`city64`、`city128`、`spooky`、`pgsql84`、`md5`、`crc32`。三个字符串入口均可分派这些名字，原算法的有效位数可能小于接口宽度。`hash128_string` 依次输出第一个、第二个 64 位字，各自按小端写出。短结果保留旧布局，例如 ASCII `abcdefg` 的 CRC 用此入口得到 `a66a2a31000000000000000000000000`。不能据输出长度推断有 128 位散列信息。[上游包装与位序](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/pghashlib.c) · [历史结果向量](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/test/expected/test_hash.out)

遗漏 IV 和显式传入 0 都须测试。`lookup2` 的 `hash_string`、`hash64_string` 在省略首个 IV 时用 3923095，`hash128_string` 的两个字初始为 0。旧 `lookup3` 根据 CPU 端序分派，`lookup3be`、`lookup3le` 显式选序。对于依赖主机端序的旧算法，迁移基准要记录原架构。新规范入口固定字节顺序，旧路径仍须重现目标旧环境的位模式。`pgsql84` 对应历史移植，不能用当前库的 `hashtext()` 或 `hashtextextended()` 代替。[hashlib 上游说明](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/README.rst) · [初值与原生端序分派](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/pghashlib.c)

整数入口的五个算法名也有输入域。两个 `hash_int4` 可选 `wang32`、`wang32mult`、`jenkins`。`int8` 输入先把高低 32 位异或折叠，这一步会丢信息。`hash_int8` 可选 `wang64`、`wang64to32`，后者截取低 32 位后符号扩展为 `bigint`。这两条降位路径均无法从结果恢复原始 64 位整数，不进入规范 `unmix_int`。[整数包装](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/pghashlib.c) · [Wang 与 Jenkins 实现依据](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/inthash.c)

```sql
-- 拟议兼容断言。输入相同，调用者可以观察到返回类型及符号的差别。
SELECT pg_typeof(hash.hash_string('a'::text, 'crc32')) = 'integer'::regtype,
       hash.hash_string('a'::text, 'crc32') = -390611389,
       hash.crc32(convert_to('a', 'UTF8')) = 3904355907::bigint;
```

## xxhash 的文本与二进制返回值 {#xxhash}

下列十个入口均只有一个 `text` 参数，取数据库编码字节，无种子或 secret 参数。带 `b` 的后缀指定二进制**返回值**。安装 SQL 对十六进制结果写 `varchar(n)`，PG 的函数返回类型是 `character varying`。迁移还须单独断言实际长度、小写及前导零。[上游安装 SQL](https://github.com/hatarist/pg_xxhash/blob/v0.0.1/xxhash--0.0.1.sql) · [上游输出样例](https://github.com/hatarist/pg_xxhash/blob/v0.0.1/README.md)

| 函数 | 十六进制结果 | 二进制函数 | `bytea` 长度 |
| --- | --- | --- | ---: |
| `hash.xxh32(text)` | `varchar(8)` | `hash.xxh32b(text)` | 4 |
| `hash.xxh64(text)` | `varchar(16)` | `hash.xxh64b(text)` | 8 |
| `hash.xxh3_64(text)` | `varchar(16)` | `hash.xxh3_64b(text)` | 8 |
| `hash.xxh3_128(text)` | `varchar(32)` | `hash.xxh3_128b(text)` | 16 |
| `hash.xxh128(text)` | `xxh3_128` 的别名，`varchar(32)` | `hash.xxh128b(text)`，同 `xxh3_128b` | 16 |

例如 ASCII 文本 `https://example.com` 的 `xxh64` 应返回 `b131752760b48654`，`xxh64b` 应返回这 8 个字节，`xxh128` 和 `xxh3_128` 均应返回 `4879d6aa9d88e9c7a169c008892d4829`。保留既有列类型或表达式索引时，应使用对应旧入口。应用改存 64 位整数，或要处理含零字节的数据时，再显式选用[按位宽的规范入口](/zh/spec/archive/pg_hash/#sql-api)。

## 未打包来源 {#optional-interfaces}

### spqrhash {#spqrhash}

在上游 SQL 1.1，`spqrhash_murmur3` 和 `spqrhash_city32` 各有 `int8`、`text`、`bytea`、`int8[]` 四种单参数重载。1.1 → 1.2 又各增加 `(id uuid)`，十个签名都返回 `int8`。母稿列了五个标量签名。建议 P1 同时评审漏列的 `spqrhash_murmur3(text)`，两个函数分别覆盖 `int8`、`bytea`、`text` 后才公布这六个重载。数组及 UUID 留到各自的证据齐备。[1.1 安装 SQL](https://github.com/pg-sharding/spqrhash/blob/3859461eb18f0c669d5ed016a38d15768da84ace/sql/spqrhash--1.1.sql) · [1.2 升级 SQL](https://github.com/pg-sharding/spqrhash/blob/3859461eb18f0c669d5ed016a38d15768da84ace/sql/spqrhash--1.1--1.2.sql)

整数的公开向量可先复核，例如 `spqrhash_murmur3(6575587962016455849::int8)` 应得 `3451235992::int8`。按路由器 3.2.2 的规则还原，输入为 `a9b9cdca99cdcba05b00`，末尾的 00 参与计算。再覆盖负数、0、127/128、2^56 前后与两个 int8 极值，保存原整数和路由器实际散列的字节。文本和二进制分别测试空值、高位字节及嵌入零的二进制键。SPQR 3.2.2 的 hashed UUID 取规范化小写、带连字符的文本字节。对于数组，先查明对应路由模式、元素边界、空数组与 NULL 元素处理，不能直接套用 PG 数组发送格式。仅当旧 SQL 与目标路由器都吻合，才为该版本、键类型声明兼容。[Murmur 整数向量](https://github.com/pg-sharding/spqrhash/blob/3859461eb18f0c669d5ed016a38d15768da84ace/test/expected/test_int8_murmur.out) · [City 整数向量](https://github.com/pg-sharding/spqrhash/blob/3859461eb18f0c669d5ed016a38d15768da84ace/test/expected/test_int8_city32.out) · [路由器序列化和验收](/zh/spec/archive/pg_hash/#routing)

### blake2b {#blake2b}

上游安装 SQL 同时提供以下两个签名。必填的 `data` 为 NULL 时返回 NULL。`digest_size` 为 NULL 表示 64 字节，合法值为 1–64 字节。`key` 为 NULL 表示无密钥，最长 64 字节。因此不能给整函数加 `STRICT`。保留命名参数、默认值和 `bytea` 返回值。差分须覆盖省参和显式 NULL、空输入、最短与最长输出、空密钥及边界外输入。比较变长结果时，把长度传给 BLAKE2b 初始化，截取完整摘要的前缀会得到不同结果。[v1.1 安装 SQL](https://github.com/cardano-community/pg_blake2b/blob/v1.1/blake2b--1.0.sql) · [上游样例](https://github.com/cardano-community/pg_blake2b/blob/v1.1/README.md) · [RFC 7693](https://www.rfc-editor.org/rfc/rfc7693.html)

```text
hash.blake2b(data bytea, digest_size integer DEFAULT NULL, key bytea DEFAULT NULL) → bytea
hash.blake2b(data text,  digest_size integer DEFAULT NULL, key bytea DEFAULT NULL) → bytea
```

### 仅借鉴用途的项目 {#other-sources}

| 项目 | 设计边界 |
| --- | --- |
| fnvhash（未明确许可） | 按公开 FNV 规范和向量独立实现 FNV-1 / FNV-1a。未承诺原函数名或任意既有持久化值。[上游接口](https://github.com/amutu/fnvhash) · [RFC 9923](https://www.rfc-editor.org/rfc/rfc9923.html) |
| hash64、vihash（PostgreSQL License） | 两者均有历史分片用途。前者的 `hash64(text)` 与本扩展默认 XXH3 不同，后者的 `vihashtext` 保留 PG 8.3 算法。母稿中的 `pgsql84` 不能自动替代两者。恢复旧布局需独立版本标识和向量。[hash64](https://github.com/theory/pg-hash64) · [vihash 说明](https://github.com/petere/pgvihash/blob/70e637321ab07746ecaebf6c47385b06c84c050c/README) |
| pg_etag（BSD-3-Clause）、pg_row_hashes（未明确许可） | 仅借鉴 ETag、行与无序集合比对用途。原有摘要、NULL 策略和 XOR 结果都需要由原项目解释。新格式的边界见[行指纹与表指纹](/zh/spec/archive/pg_hash/#fingerprints)。[pg_etag](https://github.com/ergo70/pg_etag/blob/444c21d9df4475179d9ee40ec07fcf51a48e5501/README.md) · [pg_row_hashes](https://github.com/ibotty/pg-row-hashes/blob/main/README.md) |

## 迁移演练 {#migration}

1. 在旧库保存扩展版本、模式、数据库编码、CPU 端序以及一份包含原列类型、键字节与旧结果的样本。下列查询列出旧函数和直接依赖对象。再查应用 SQL、动态 SQL、预备语句及库外路由配置，这些引用未必出现在 `pg_depend` 中。

   ```sql
   SELECT e.extname, e.extversion, n.nspname, p.proname,
          pg_get_function_arguments(p.oid) AS arguments,
          pg_get_function_result(p.oid) AS result,
          pg_describe_object(u.classid, u.objid, u.objsubid) AS dependent
   FROM pg_catalog.pg_extension AS e
   JOIN pg_catalog.pg_depend AS m
     ON m.refclassid = 'pg_catalog.pg_extension'::regclass AND m.refobjid = e.oid
    AND m.classid = 'pg_catalog.pg_proc'::regclass AND m.deptype = 'e'
   JOIN pg_catalog.pg_proc AS p ON p.oid = m.objid
   JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
   LEFT JOIN pg_catalog.pg_depend AS u
     ON u.refclassid = 'pg_catalog.pg_proc'::regclass AND u.refobjid = p.oid
   WHERE e.extname IN ('hashlib', 'xxhash', 'spqrhash', 'blake2b')
   ORDER BY 1, 3, 4, 5, 7;
   ```

2. 在副本或演练库保留旧扩展，另装候选 `pg_hash` 到 `hash`。先核查同名模式的归属与写权限。使用两侧的限定名并行计算，以 `IS DISTINCT FROM` 查差异，另比 `pg_typeof`、原始字节和有效位数。以下假定旧 xxhash 在 `public`，实际使用上一步查出的模式。预期返回零行。

   ```sql
   WITH sample(t) AS (VALUES (''::text), ('é'::text), (NULL::text))
   SELECT t
   FROM sample
   WHERE public.xxh64(t) IS DISTINCT FROM hash.xxh64(t)
      OR public.xxh128b(t) IS DISTINCT FROM hash.xxh128b(t)
      OR pg_typeof(public.xxh64(t)) <> pg_typeof(hash.xxh64(t));
   ```

3. 按依赖顺序把调用改为 `hash.` 限定名。视图和表达式索引绑定函数 OID，调整 `search_path` 不会把旧依赖转到新对象。用新表达式重建受影响的索引、生成列和物化视图，并复核约束。分区键或库外路由涉及已有数据时，先逐键比较落点，发现差异须单独设计搬迁。回切演练通过后再退役旧路径。[PostgreSQL 对象依赖](https://www.postgresql.org/docs/18/ddl-depend.html)
4. 在有旧数据的副本演练备份还原、扩展升级和 `pg_upgrade`，比较旧数据、目录签名与全新安装结果。按[主规格的差分门槛](/zh/spec/archive/pg_hash/#acceptance)完成验证，确认应用与目录依赖均已迁走，最后才以 `DROP EXTENSION … RESTRICT` 检查退役条件。遇到依赖提示时保留原扩展并定位调用方。[PostgreSQL DROP EXTENSION](https://www.postgresql.org/docs/18/sql-dropextension.html)
