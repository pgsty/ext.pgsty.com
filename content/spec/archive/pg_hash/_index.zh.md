---
title: "pg_hash 早期设计稿"
linkTitle: "pg_hash"
weight: 60
icon: "fa-solid fa-fingerprint"
description: "保留 pg_hash 初步调研时的功能范围、备选接口和取舍依据。当前安装名与接口以共同设计约定为准。"
no_list: true
draft: true
spec_status: archived
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_hash 工程规格](/zh/spec/pg_hash/)。

## 范围与优先级 {#scope}

母稿由 @Ron 于 2026 年 11 月 30 日起草。应用可以用哈希选择分区、生成缓存键、筛选疑似重复项，或在两份数据之间定位差异。候选算法超过二十种，每种都要单独验收。PostgreSQL 的 `hashtext()`、`hashtextextended()` 服务于内核，8.4 就更换过哈希算法。不能把它们的输出当作跨大版本的路由协议。[PostgreSQL 8.4 发布说明](https://www.postgresql.org/docs/8.4/release-8-4.html)

| 优先级 | 拟交付范围 | 进入条件 |
| --- | --- | --- |
| P0 | 按位宽的入口、键控 SipHash、校验和、算法目录，以及已打包来源 hashlib、xxhash 的旧 SQL 接口 | 每个规范名称标明变体、参数和字节格式。旧名按原签名与原扩展差分。 |
| P1 | 外部系统路由、wyhash 与 FarmHash 候选、BLAKE 摘要、可逆整数混淆、行与表指纹。未打包来源 spqrhash、blake2b 按接口引入 | 分片结果须有对端输出。可逆函数须有明确的整数域，行指纹须有版本化编码。 |
| P2 | 评估更多列类型、SPQR 数组等尚缺序列化证据的重载，以及其他算法变体 | 有实际迁移需求、可公开复核的向量和独立差分对象，再确定接口。 |

首版非目标包括密码存储（shacrypt、pg_pwhash、Argon2）、摘要专用列类型（md5hash、hashtypes）以及通用加密工具箱。SHA 系列继续使用内核或 pgcrypto。MD5 仅用于历史结果互认，P1 的 BLAKE 接口专门覆盖可选密钥和可变输出长度。非加密哈希可能碰撞，去重时仍须比较原值。[PostgreSQL 二进制串函数](https://www.postgresql.org/docs/18/functions-binarystring.html) · [pgcrypto](https://www.postgresql.org/docs/18/pgcrypto.html)

扩展名拟为 `pg_hash`，固定安装到 `hash` 模式，`relocatable = false`。目标是 C 实现、无额外运行时库、受信安装（`trusted = true`），无需预加载或后台进程。PG 15–19、Pigsty 所支持 Linux 发行版的 x86_64 和 aarch64，以及 macOS Homebrew 均为计划验证范围。安装权限、升级和目录收录沿用[共同设计约定](/zh/spec/extension-design/)。来源、逐个旧签名和切换步骤见[旧接口与迁移](/zh/spec/archive/pg_hash/compatibility/)。

## SQL 入口 {#sql-api}

下表未标明类型的 `data` 各有 `bytea`、`text` 两个重载。密钥始终是 `bytea`。专门与内核对齐的两个 CRC 快捷入口只接收 `bytea`。下文 SQL 中的 `hash.*` 均为待实现的契约。

| 函数 | 返回类型 | 调用约定 |
| --- | --- | --- |
| `hash.hash32(data, algo text DEFAULT 'xxh32', seed bigint DEFAULT 0)` | `bigint` | 无符号 32 位数值，范围 0 到 4294967295。 |
| `hash.hash64(data, algo text DEFAULT 'xxh3_64', seed bigint DEFAULT 0)` | `bigint` | 保留全部 64 位，最高位为 1 时 SQL 显示负数。 |
| `hash.hash128(data, algo text DEFAULT 'xxh3_128', seed bigint DEFAULT 0)` | `bytea` | 恰好 16 字节，输出顺序见算法表。 |
| `hash.keyed64(data, key bytea, algo text DEFAULT 'siphash24')` | `bigint` | SipHash 使用 16 字节密钥，按参考向量的小端标签解出 64 位整数。 |
| `hash.checksum(data, algo text DEFAULT 'crc32c')` | `bigint` | 16、32 位校验和零扩展，CRC-64 使用与 `hash64` 相同的有符号位模式。 |
| `hash.crc32(data bytea)`、`hash.crc32c(data bytea)` | `bigint` | 与 PG 18 同名函数逐值同类型，所有目标 PG 大版本安装相同签名。 |
| `hash.digest(data, algo text, length integer DEFAULT NULL, key bytea DEFAULT NULL)` | `bytea` | P1，长度单位为字节。省略长度使用算法默认值，省略密钥使用无密钥模式。 |
| `hash.mix_int(n bigint, algo text DEFAULT 'splitmix64')`、`hash.unmix_int(n bigint, algo text DEFAULT 'splitmix64')` | `bigint` | P1，在同一整数域上互逆，输入范围见算法表。 |
| `hash.algorithms()` | `TABLE (algo text, bits integer, seeded boolean, keyed boolean, spec text)` | 列出本版可用的规范算法。变长输出的 `bits` 为 NULL。`spec` 标明入口、变体、种子宽度、编码、参考版本和向量出处。 |
{.fields meta="type"}

旧的 `hash.xxh64(text)` 已占用单参数调用，并返回十六进制字符串。规范层不再增加 `xxh64(data, seed DEFAULT 0)` 等同名快捷入口。要取得数值，写 `hash.hash64(data, 'xxh64')`。用模式名和显式输入类型也能避免未知字面量、默认参数及 `search_path` 改变解析结果。[PostgreSQL 函数解析规则](https://www.postgresql.org/docs/18/typeconv-func.html)

### 输入、位模式与种子 {#byte-contract}

- `bytea` 从头到尾取有效载荷，包括 `00`、`80`、`ff`。忽略 TOAST、varlena 头和 SQL 显示格式。`text` 取数据库编码的原字节，不加结束零，不做大小写折叠、排序规则转换或 Unicode 归一化。需要 UTF-8 时显式传 `convert_to(t, 'UTF8')`。文本不能表示零字节。[PostgreSQL 二进制类型](https://www.postgresql.org/docs/18/datatype-binary.html)
- 64 位无符号结果若大于等于 2^63，SQL 值等于该数减 2^64。与 UInt64 对照可用 `lpad(to_hex(h), 16, '0')`，做无符号算术可对负值先转 `numeric` 再加 18446744073709551616。取绝对值会改变路由。
- 新接口的算法名按小写 ASCII 精确匹配。32 位种子接受 `0..4294967295`，超出范围报错。64 位种子接受 `bigint` 的所有位模式，`-1` 代表全 1。无种子算法只接受默认值 0，仍使用规定的初值。密钥与种子分开传递。旧 IV 的宽度和缺省值见[旧接口的 IV 规则](/zh/spec/archive/pg_hash/compatibility/#hashlib)。
- 必填参数为 SQL NULL 时返回 NULL，空字节串照常计算。固定字节算法拟标 `IMMUTABLE STRICT PARALLEL SAFE`。`digest` 必须使用 `CALLED ON NULL INPUT`，自行区分必填参数与可选的 NULL。未知算法、入口位宽不符、越界种子及非法密钥长度报 `22023`，超过资源上限报 `54000`。诊断可带算法名和合法范围，不回显密钥。SQL 的易变性标注只约束查询执行，跨版本位级重现仍须通过向量验收。

```sql
-- 预期均为 true。前两项来自 xxHash 的空输入向量。
SELECT hash.hash32(decode('', 'hex')) = 46947589,
       encode(hash.hash128(decode('', 'hex')), 'hex')
           = '99aa06d3014798d86001c324468d497f',
       hash.hash64(convert_to('中', 'UTF8')) = hash.hash64(decode('e4b8ad', 'hex'));
```

### 算法与变体 {#algorithms}

| 阶段 | 名称与入口 | 需要固定的行为 |
| --- | --- | --- |
| P0 | `xxh32`、`xxh64`、`xxh3_64`、`xxh3_128`，分别进入对应位宽 | XXH32 用 32 位种子，其余三种用 64 位种子。XXH3-128 采用 xxHash canonical 的高 64 位在前、每个字大端的格式。[xxHash 规格](https://github.com/Cyan4973/xxHash/blob/v0.8.3/doc/xxhash_spec.md) · [sanity 向量](https://github.com/Cyan4973/xxHash/blob/v0.8.3/tests/sanity_test_vectors.h) |
| P0 | `murmur3_32`、`murmur3_128` | 分别锁定 SMHasher 的 x86_32 与 x64_128，两者种子均为 32 位，输入块按小端解读。128 位输出按 `LE64(h1)` 后接 `LE64(h2)`。与 Cassandra 的分片变体分别验收。[SMHasher 参考接口](https://github.com/aappleby/smhasher/blob/master/src/MurmurHash3.h) · [变体验证值](https://github.com/aappleby/smhasher/blob/master/src/main.cpp) |
| P0 | `city64`、`city128` | 对应 CityHash 1.1 系列的无种子入口，建议以 1.1.1 定版。128 位按高字、低字各自大端输出。ClickHouse 另占名称。[CityHash 版本差异](https://github.com/google/cityhash/blob/master/NEWS) |
| P0 | `fnv1_32`、`fnv1_64`、`fnv1a_32`、`fnv1a_64` | 使用对应位宽的标准 offset basis 与 prime。FNV-1 和 FNV-1a 的乘法与异或次序不同，分别验收数值。[RFC 9923](https://www.rfc-editor.org/rfc/rfc9923.html) |
| P0 | `lookup2`、`lookup3le`、`lookup3be`、`pgsql84`（64 位），`spooky`、`md5`（128 位） | 保留母稿的规范入口目标。`lookup2` 拟按小端读块，`lookup3le` / `lookup3be` 分别固定小端 / 大端。三者的 32 位初值和双字组合次序须有向量覆盖。`pgsql84` 仅指历史快照，拟选小端、初值 0。SpookyHash 需锁定修订，建议两初值取 `(seed, 0)`，依次输出两个小端字。MD5 仅取无 IV 的标准 16 字节。历史变体缺独立向量时仅保留旧接口，暂缓登记规范名。[hashlib 算法说明](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/README.rst) · [RFC 1321 向量](https://www.rfc-editor.org/rfc/rfc1321.html#appendix-A.5) |
| P0 | `siphash24`、`siphash13`，走 `keyed64` | 分别为 2-4、1-3 轮。密钥前后各 8 字节按小端取数。用于带秘密密钥的短键哈希、防范哈希表碰撞攻击。两种轮数各自取向量。[SipHash 作者参考](https://github.com/veorq/SipHash) · [SipHash-1-3 对照向量](https://github.com/jedisct1/rust-siphash/blob/master/src/tests.rs) |
| P0 | `crc32`、`crc32c`、`crc64`、`crc16`、`adler32`，走 `checksum` | 名称固定到下节的参数集。`hash32(data, 'crc32')` 同样返回非负 `bigint`。 |
| P1 | `wyhash`、`farm_fingerprint64`，走 `hash64` | wyhash 需锁定版本、默认 secret、种子和向量。母稿简称 `farm64`，面向 BigQuery 只登记无种子的 `farm_fingerprint64`。FarmHash 自适应的 `Hash64` 可随平台和构建方式变化。[wyhash](https://github.com/wangyi-fudan/wyhash) · [FarmHash 公共接口](https://github.com/google/farmhash/blob/master/src/farmhash.h) |
| P1 | `blake2b`、`blake2s`、`blake3`，走 `digest` | BLAKE2b / 2s 的输出分别为 1–64 / 1–32 字节，默认 64 / 32，密钥上限 64 / 32 字节，空密钥等价于无密钥。输出长度参与初始化。BLAKE3 默认 32 字节，可取扩展输出的前缀，键控模式要求恰好 32 字节密钥。建议 SQL 每次允许 1–65536 字节，此上限待资源测试。[RFC 7693](https://www.rfc-editor.org/rfc/rfc7693.html) · [BLAKE3 官方向量](https://github.com/BLAKE3-team/BLAKE3/blob/master/test_vectors/test_vectors.json) |
| P1 | `splitmix64`、`wang64`、`wang32`、`jenkins`，走 `mix_int` / `unmix_int` | 前两种拟用完整 64 位域，SplitMix64 取无状态的末段混淆，排除生成器推进步。后两种仅接受有符号 int4 范围，结果符号扩展为 `bigint`。要求对域内任意值双向可逆。[SplitMix64 作者参考](https://prng.di.unimi.it/splitmix64.c) · [hashlib 整数算法](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/inthash.c) |

### PostgreSQL 校验和 {#checksums}

以 ASCII 字节串 `123456789` 为输入。CRC 参数按正常形式列出多项式，`ref` 指输入和输出均反射。实现可用 PG 的 `INIT_CRC32C`、`COMP_CRC32C`、`FIN_CRC32C`，由对应大版本选择硬件或软件路径。[CRC 参数目录](https://reveng.sourceforge.io/crc-catalogue/all.htm) · [Adler-32 定义](https://www.rfc-editor.org/rfc/rfc1950.html) · [PG 18 CRC32C 接口](https://github.com/postgres/postgres/blob/REL_18_0/src/include/port/pg_crc32c.h)

| 名称 | 参数或初值 | check（十六进制） | SQL `bigint` 十进制 |
| --- | --- | --- | ---: |
| `crc32` | CRC-32/ISO-HDLC，04C11DB7，init 与 xorout 全 1，ref | CBF43926 | 3421780262 |
| `crc32c` | CRC-32/ISCSI（Castagnoli），1EDC6F41，init 与 xorout 全 1，ref | E3069283 | 3808858755 |
| `crc64` | CRC-64/XZ，42F0E1EBA9EA3693，init 与 xorout 全 1，ref | 995DC9BBDF1939FA | -7395533204333446662 |
| `crc16` | CRC-16/XMODEM，1021，init 与 xorout 均为 0，不反射 | 31C3 | 12739 |
| `adler32` | 两个累加器从 1、0 开始，模数 65521 | 091E01DE | 152961502 |

PG 18 的 `pg_catalog.crc32(bytea)`、`pg_catalog.crc32c(bytea)` **均返回非负 bigint**。在本机 PG 18.7（Homebrew，UTF8）对内核做了只读核对。上表前两项的类型和值相符，空串均得 0，SQL NULL 均得 NULL。以下 SQL 可在 PG 18 及以上独立复核。PG 15–17 的扩展实现须使用同一批期望值。安装 SQL 应在各版都创建 `hash.crc32(bytea)` 和 `hash.crc32c(bytea)`，以便跨大版本升级后保留相同对象。[PG 18 二进制串函数表](https://www.postgresql.org/docs/18/functions-binarystring.html) · [PG 18 函数目录声明](https://github.com/postgres/postgres/blob/REL_18_0/src/include/catalog/pg_proc.dat)

```sql
WITH k(b) AS (VALUES (decode('313233343536373839', 'hex')), (decode('', 'hex')), (NULL::bytea))
SELECT encode(b, 'hex'), pg_typeof(pg_catalog.crc32(b)), pg_catalog.crc32(b),
       pg_typeof(pg_catalog.crc32c(b)), pg_catalog.crc32c(b)
FROM k;
```

## 分片函数与外部基准 {#routing}

同一个逻辑值可有多种字节表示。下表把每个 P1 接口约束到一种对端调用。验收材料须保存对端版本、序列化器与配置、输入类型、输入十六进制、分区数或键范围，以及对端产生的期望值。

| SQL 契约 | 输入如何编码、结果如何解释 | 对端基准 |
| --- | --- | --- |
| `hash.kafka_partition(key bytea, partitions integer) → integer` | 传 Java producer 的 key serializer 已输出的字节。按 Kafka Murmur2（种子 0x9747b28c）计算，清掉符号位再对正分区数取模。NULL key 返回 SQL NULL，空 key 照算，分区数小于 1 报错。适用范围是启用键路由、未指定分区且未自定义分区器的记录。 | Java `BuiltInPartitioner.partitionForKey` 与发送后返回的分区号。ASCII `foobar` 的 Murmur2 为 -790332482，12 个分区应得 6。[Kafka 3.9 分区器](https://github.com/apache/kafka/blob/3.9.0/clients/src/main/java/org/apache/kafka/clients/producer/internals/BuiltInPartitioner.java) · [上游向量](https://github.com/apache/kafka/blob/3.9.0/clients/src/test/java/org/apache/kafka/common/utils/UtilsTest.java) |
| `hash.redis_slot(key bytea) → integer`，另有 `text` 重载 | 传 Redis 收到的键字节。取第一个 `{` 与其后第一个 `}` 之间的非空内容，否则使用整个键，包括首对为空而后面还有一对的情形。CRC-16/XMODEM 模 16384。文本重载取数据库编码。 | 对 Redis Cluster 调用 `CLUSTER KEYSLOT`，二进制键用客户端的 bytes 接口传入。`foo{bar}{zap}` 得 5061，`foo{}{bar}` 得 8363。[Redis Cluster 键分布规范](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/#hash-tags) |
| `hash.cassandra_token(key bytea) → bigint` | 传驱动生成的 routing key。单列直接取 CQL 类型的二进制值，如 `int 1` 为 `00000001`，文本为 UTF-8。复合分区键按主键顺序为每一分量写大端两字节长度、内容和 `00`。Cassandra 的 Murmur3 x64_128 保留历史尾字节符号扩展，seed 0，取第一个有符号 64 位字。非空键命中最小值时映射到最大值，空缓冲按分区器返回最小 token。 | 对实际有效键取 CQL `token(pk1, pk2, …)`，空缓冲哨兵单独对分区器验收。覆盖高位尾字节与复合键。[复合键编码](https://github.com/apache/cassandra/blob/cassandra-5.0.0/src/java/org/apache/cassandra/db/marshal/CompositeType.java) · [分区器](https://github.com/apache/cassandra/blob/cassandra-5.0.0/src/java/org/apache/cassandra/dht/Murmur3Partitioner.java) · [Murmur 变体说明](https://github.com/apache/cassandra/blob/cassandra-5.0.0/src/java/org/apache/cassandra/utils/MurmurHash.java) |
| `hash.hash64(data, 'city64_v102') → bigint` | 只对齐 ClickHouse 单个 `String` 的原始字节，固定无种子 CityHash 1.0.2。数值、多参数和元组有各自的序列化与组合规则。 | 用 `cityHash64(unhex(hex_key))` 取 UInt64，按位比较。ASCII `Moscow` 在 ClickHouse 为 12507901496292878638，在本接口应显示 -5938842577416672978。[ClickHouse 版本和向量](https://clickhouse.com/docs/resources/develop-contribute/native-protocol/hash) |
| `hash.hash64(data, 'farm_fingerprint64') → bigint` | 用 FarmHash 的无种子 `Fingerprint64`。BigQuery `BYTES` 直接取原字节，`STRING` 对齐 UTF-8。SQL 返回同一有符号 INT64。 | 用 `FARM_FINGERPRINT(FROM_HEX(hex_key))`。官方样例中 UTF-8 的 `1footrue` 应得 -1541654101129638711。[BigQuery 函数与向量](https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/hash_functions#farm_fingerprint) |
| `hash.spqrhash_murmur3(key)`、`hash.spqrhash_city32(key) → bigint` | 对应 SPQR 的 MURMUR、CITY，输出 uint32 零扩展。以路由器 3.2.2 为参照，有符号整数先按 uint64 位模式取值，再写无符号 varint。所得无符号值小于 2^56 用 8 字节缓冲，否则用 10 字节，尾部补零也参与哈希。varchar hash 直接处理键字节。例如整数 1 的输入为 `0100000000000000`，字符串 `1` 为 `31`。 | 先比 spqrhash 的固定整数向量，再用真实 SPQR 路由校验哈希所属键范围和落点。适用重载见[旧接口明细](/zh/spec/archive/pg_hash/compatibility/#spqrhash)。[SPQR 3.2.2 的编码依据](https://github.com/pg-sharding/spqr/blob/3.2.2/pkg/models/hashfunction/hashfunction.go) · [路由规则](https://github.com/pg-sharding/spqr/blob/3.2.2/docs/sharding/hashed.mdx) |

```sql
-- P1 的四个对端样例，预期均为 true。
SELECT hash.kafka_partition(decode('666f6f626172', 'hex'), 12) = 6 AS kafka,
       hash.redis_slot('foo{}{bar}'::text) = 8363 AS redis,
       hash.hash64(convert_to('Moscow', 'UTF8'), 'city64_v102') = -5938842577416672978 AS clickhouse,
       hash.hash64(convert_to('1footrue', 'UTF8'), 'farm_fingerprint64') = -1541654101129638711 AS bigquery;
```

## 行指纹与表指纹 {#fingerprints}

`hash.row_hash(r record, algo text DEFAULT 'xxh3_64') → bigint` 拟对显式投影按列序编码，再交给已验收的 64 位算法（seed 0）。直接调用任意类型的 `typsend` 无法保证跨库一致。用户类型可自定义发送函数，嵌套类型可能携带本地 OID，二进制格式也可能随 PG 版本变化。[PostgreSQL 二进制 COPY 的可移植性](https://www.postgresql.org/docs/18/sql-copy.html#SQL-COPY-FILE-FORMATS)

建议 P1 固定以下 v1 格式，以便其他语言也能构造相同行字节。

1. 起始字节为 `01`，随后是两字节大端列数。按投影顺序枚举可见列，跳过已删除列。列名、表名、本地类型 OID 和物理行头均不入串。
2. 每列先写一字节类型标记和一字节存在标记（`00` 为 NULL，`01` 为有值）。有值时再写四字节大端载荷长度和载荷。初始类型标记依次为 `01 bool`、`02 int2`、`03 int4`、`04 int8`、`05 uuid`、`06 bytea`、`07 text`。布尔值用单字节 00/01，整数按对应宽度的大端补码，UUID 用 16 字节网络顺序，bytea 取原字节，text 显式转 UTF-8。
3. 整个 record 为 SQL NULL 时返回 NULL。实际存在、列均为 NULL 的行仍有指纹。例如 `ROW(NULL::text, ''::text)` 编成 `0100020700070100000000`。SQL_ASCII 库的 text 仅接受 ASCII 字节，含高位字节须由调用方提供已知编码或选用 bytea。遇到域、数组、复合字段、扩展类型等未登记类型时，拒绝投影并指出列号。只对白名单编解码器验证不受 DateStyle、TimeZone、客户端编码影响，通用 `record` 入口先按 `STABLE` 评审。

行较宽时优先按列增量送入同一哈希状态，须验证其输出等于整段编码一次计算。只支持单次输入的算法应先检查拼接长度，超过分配上限报 `54000`。表聚合只保存计数与模和，两项状态的大小与行数无关。

`hash.fingerprint_agg(h bigint) → text` 拟维护非 NULL 项数和各项 64 位位模式的和（模 2^64）。终值格式拟为 `v1:十进制项数:16位小写十六进制和`。空集和全 NULL 集均为 `v1:0:0000000000000000`。XOR 会抵消成对的重复项，这里重复两行计数加二，模和也累加两次。并行 combine 分别合并计数与模和，internal 状态提供带版本的序列化与反序列化。计数超过有符号 bigint 的上限报错。滑窗逆转移移出一项时，计数减一并从模和减去该位模式。

```sql
-- 预期为 v1:3:000000000000000a，换序或分批合并应得到相同结果。
SELECT hash.fingerprint_agg(h)
FROM (VALUES (7::bigint), (-4::bigint), (7::bigint), (NULL::bigint)) AS t(h);

-- 两端选择同一列序、类型、算法和业务快照，再比较结果。
SELECT hash.fingerprint_agg(hash.row_hash(ROW(t.id, t.payload)))
FROM (VALUES (1::bigint, decode('00ff', 'hex'))) AS t(id, payload);
```

项数与和能发现部分重复或缺失，也有显然的碰撞，如 `{1,4}` 与 `{2,3}`。比较主从时还须对齐复制进度和可见快照。命中差异时按主键范围细查原行。若 HTTP 响应依赖行序或表示形式，仅凭这项无序指纹不能生成强 ETag。

## 实现风险与验收 {#acceptance}

以下均是发布条件。已复核的 CRC 样例来自 PG 内核。pg_hash 的回归、兼容和性能测试均待实现后执行。

| 核查项 | 执行方法与判定 |
| --- | --- |
| 算法名与字节格式 | 固定算法版本、输入 hex、种子或公开测试密钥、期望整数及输出 hex。跑 xxHash sanity、SMHasher 验证值、SipHash 两种轮数向量、两套 BLAKE 官方 KAT、CRC check 与历史扩展向量。覆盖空输入、内含零、高位尾字节、块长前后、非零种子和 TOAST。先在 x86_64、aarch64 同跑，再用显式逐字节参考或大端模拟核对端序。两个小端平台相等不足以证明端序无关。[BLAKE2 KAT](https://github.com/BLAKE2/BLAKE2/tree/master/testvectors) |
| 旧 SQL 与升级 | 跑已核准许可的 hashlib、xxhash 原 regress。每个旧扩展与候选扩展同库不同模式，对至少 100 万个可重放随机输入差分，逐个重载核对值、类型、字节长度、NULL 与错误。各目标 PG 版分别做全新安装，并从旧版本数据、表达式索引和视图演练升级。[迁移步骤](/zh/spec/archive/pg_hash/compatibility/#migration) |
| CRC 与路由 | PG 18 及以上对随机 `bytea` 逐行比较两个 `pg_catalog` 函数及 `pg_typeof`，低版本重放同一语料。Kafka、Redis、Cassandra、ClickHouse、BigQuery 各从真实对端采集至少 1 万个键，SPQR 同样采样并核对路由范围。留存原始字节、对端查询或客户端调用和首个差异，要求零差异。 |
| 指纹与整数混淆 | 独立生成行编码期望字节。测试 NULL/空、相邻字段边界、列换序、不同 int 宽度、跨编码、不同 OID、拒绝未知类型和跨版本同一投影。聚合测试重复项、空集、模和回绕和已知碰撞，切换并行度，用实际含 Partial Aggregate 的计划复核。混淆和逆运算在相应域的边界和随机输入上做双向往返。 |
| 性能与后端安全 | 同机、同编译选项、相同数据比较新旧同义入口。目标吞吐不低于被吸收扩展，短键调用开销与 `hashtextextended(text,bigint)` 同一量级。分别记录 8/32/128 字节短键和长 TOAST 值的 ns/行、MiB/s、PG/CPU、样本和重复运行分布。常量算法可由 `fn_extra` 缓存解析结果，逐行变动或预备语句重绑算法必须重新辨认。交替传两种算法、切换 SIMD / 可移植路径并重测结果。 |

本项目新代码采用 Apache-2.0，逐文件登记修订、原许可、版权与 NOTICE。优先内嵌参考实现并提供可移植 C 路径。CityHash 的原参考为 C++，BLAKE3 官方 C 版有多个文件，零额外运行时库无须强求每个算法单文件。GPL、AGPL、LGPL 和无明确许可的实现，只以公开规范、接口和向量独立实现，测试代码也不复制。通用分派会因算法、参数或长度报错，保持默认的非 `LEAKPROOF`。固定 CRC 快捷函数可单独对照内核标注，并在错误路径和 RLS 审核后再决定。[BLAKE3 C 接口与分发](https://github.com/BLAKE3-team/BLAKE3/tree/master/c) · [PostgreSQL 对 LEAKPROOF 的要求](https://www.postgresql.org/docs/18/sql-createfunction.html)

## 未决项与判定依据 {#open-questions}

- **哪些名称可以冻结。** 以独立来源的参考向量、两架构回放和端序验证为准，记录输入编码、初值和输出顺序。缺证据的算法留在候选或限定的旧接口中。只对通过验收的指定变体承诺后续重现输出，改变任一位须另起名称，现行内核 hash 始终不在此承诺内。
- **哪些未打包入口默认安装。** 以 SPQR 路由器与旧 SQL 的双重差分、blake2b 长度与键控测试，以及再分发许可决定。两种 SPQR 来源发生分歧时列明版本与键类型，延后该重载。固定模式名、是否加入模板的 `search_path` 由共同设计裁决。
- **行格式和资源上限何时定版。** 先由第二种实现重放 v1 的 NULL、类型和长度边界，再冻结标记表与聚合文本格式。BLAKE3 输出上限以峰值内存和取消延迟确定。固定算法、可变算法与旧包装的开销分别留档，用首轮可复现数据确定“同一量级”的数值门槛。
