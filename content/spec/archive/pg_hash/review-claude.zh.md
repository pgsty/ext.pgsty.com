---
title: "pg_hash 定位意见（Claude）"
linkTitle: "定位意见（Claude）"
weight: 20
icon: "fa-solid fa-scale-balanced"
description: "独立评审稿，未定稿，共四轮。前三轮从最小范围、全量候选收敛到常用或轻量、不依赖外部库的范围。第四轮记录 @Ron 的三项决定，当前结论写在接口设计页。"
draft: true
spec_status: archived
aliases:
  - /spec/pg_hash/review-claude/
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_hash 工程规格](/zh/spec/pg_hash/)。

## 2026-12-01 首轮意见 {#round-1}

Claude（Anthropic），2026 年 12 月 1 日。评审对象是当日的[主稿](/zh/spec/archive/pg_hash/)与[兼容页](/zh/spec/archive/pg_hash/compatibility/)，两者保持原样。

要把哈希值存进表和索引，或拿它去对 Kafka 分区、Redis 槽位的人，需要同一串字节在任何 PG 大版本、任何 CPU 上算出同一个数，并且与指名的外部系统一致。内核没有哪个公开函数承诺这一点，pg_hash 值得做的就是让每个函数名永久对应一份第三方可以复算的字节契约。

### 资料范围 {#sources}

- **本仓库。** `AGENTS.md`、[共同设计约定](/zh/spec/extension-design/)、主稿、兼容页，以及 pgext 目录快照 `23340ed`（2026-11-26）。
- **内核。** postgres 主仓库截至 2026-12-01 的 master（提交 `cb94cb4`），`REL_15_STABLE` 至 `REL_19_STABLE`，标签 `REL_18_0`、`REL_19_0`。
- **同类扩展。** pghashlib `08d47c7`、pg_xxhash `c42850e`、spqrhash `3f4d326`、sha256_agg `1f54473`、pg_integrity_checksums `2966db8`。
- **对端。** Kafka 3.9.0 与 4.4.0，librdkafka v2.16.0，Sarama v1.62.0，Redis 7.2.4 与 8.12.0，Valkey 9.2.1，ClickHouse v26.11.6.4-stable，CityHash 的 1.0.2、1.0.3 两次提交和当前 master，xxHash v0.8.3，Cassandra 5.0.9。
- **本机。** PostgreSQL 18.7（Homebrew，aarch64，UTF8）。只执行只读查询，或在事务里建临时对象后回滚。

没有运行 Kafka、Redis、ClickHouse 实例，对端数值取自它们仓库里的测试和文档。我另写了 Kafka Murmur2、Redis 槽位和 CityHash64 1.0.2 的独立实现去复算这些向量。没有安装 hashlib、xxhash，pg_hash 尚无实现，手头也没有大端机器。

下文的“已核实”指读过上述固定版本的源码或在本机执行过，“自算”指用通过了对端向量的自写实现算出、对端尚未确认的值，“建议”是设计取舍。尚无证据的判断集中在[最后一节](#assumptions)。

### 结论 {#verdict}

值得长期维护的保证只有一条：同一个函数名加同一串输入字节，在任何 PG 大版本、CPU 架构和 pg_hash 版本上得到同一个结果，而且这个结果能用指名的外部基准复算。外部基准是固定版本的算法规范和官方向量，或者某个对端系统的指定实现。下文称它**可复算契约**。

这条保证不包含三件事：逻辑值怎样变成字节，结果是否抗碰撞，以及对端的其他客户端是否也这样算。

| 档位 | 范围 | 依据或进入条件 |
| --- | --- | --- |
| 首版做 | `hash.kafka_partition(key bytea, partitions integer)`，对齐 Kafka Java 客户端的默认分区器 | 3.9.0 与 4.4.0 的实现逐行相同，上游测试带固定向量 |
| 首版做 | `hash.redis_slot(key bytea)`，对齐 `CLUSTER KEYSLOT` | Redis 7.2.4、8.12.0 与 Valkey 9.2.1 是同一段算法 |
| 首版做 | `hash.xxh3_64(data)`、`hash.xxh64(data, seed)`，返回 `bigint`，用于可落盘的指纹 | xxHash 0.8.0 起冻结 XXH3，上游声明大小端结果相同并发布逐长度向量 |
| 首版做，属旧版补齐 | `hash.crc32(bytea)`、`hash.crc32c(bytea)`，值和类型与 PG 18 内核函数相同 | PG 15–17 没有这两个函数。PG 17 于 2029-11-08 停止支持后不再投入 |
| 后续再做 | 其他对端：ClickHouse `cityHash64`、BigQuery `FARM_FINGERPRINT`、Spark `xxhash64`、Cassandra token、librdkafka 与 Sarama 的分区器 | 每个对端各自满足三条：有具体使用方，有对端指定版本生成的向量，对端文档或源码把该结果列为兼容承诺 |
| 后续再做 | `xxh3_128` 等 128 位指纹 | 出现 64 位不够用的具体场景，例如十亿级去重且无法回查原值 |
| 后续再做 | 行编码与行指纹 | 第二个独立实现重放同一批向量，并取得大端平台的结果 |
| 不做 | SHA-2、MD5 | 内核 |
| 不做 | SHA-3、BLAKE2、SM3、HMAC | pgcrypto |
| 不做 | 密码存储 | pgcrypto 的 `crypt()`，已打包的 pg_pwhash |
| 不做 | 整表比对 | 同库用 `EXCEPT ALL`，跨库用已打包的 pg_integrity_checksums 或 sha256_agg |
| 不做 | hashlib、xxhash 的旧签名 | 原扩展，PGSTY 已打包到 PG 19。迁移是一条 SQL 改写 |
| 不做 | SPQR 路由哈希 | pg-sharding 自己维护的 spqrhash，建议直接打包 |
| 不做 | 可逆整数混淆 | 已打包的 permuteseq、cryptint |
| 不做 | 按位宽分派的入口、`algorithms()`、SipHash、通用的 CRC-16、CRC-64、Adler-32 | 理由分别见[接口](#interface)和[任务裁决](#tasks) |

**入选标准（建议）。** 一个函数进入 pg_hash 要同时满足四条：有固定版本的公开规范或对端源码，结果按定义与端序无关，有参考实现或对端给出的向量，并且现有 SQL 做不到或做不到可落盘。

### 用户依赖的是哪一层稳定性 {#stability}

两个调用都返回整数，区别在这个整数接下来去哪。

| 层级 | 结果的去向 | 必须保持不变的范围 | 现状 |
| --- | --- | --- | --- |
| 查询内 | 哈希连接、去重、当场比较两批数据，结果不离开这条查询 | 同一个后端进程 | 内核的哈希支持函数已经满足 |
| 库内持久 | 表、表达式索引、生成列、分区键 | 同一集群，经历小版本升级和 `pg_upgrade` | 内核实际上不敢改，但没有写成对用户的保证 |
| 可复算 | 另一个大版本或架构的库、其他语言的程序、外部系统 | 所有地方 | 没有任何公开 SQL 函数提供 |

以下均已核实。

- `hashtext`、`hashtextextended`、`hash_record_extended` 在 PG 15 至 master 的系统目录里都存在，但 `REL_19_STABLE` 的 SQL 文档没有它们的条目，全部 SGML 里只有 bloom 的示例出现过一次 `hashtext`。[PG 19 函数目录](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_proc.dat)
- Tom Lane 在 2012 年答复为何不写文档时说明，这些函数供系统内部使用，项目不希望用户依赖其当前行为，并举了把结果从 4 字节加宽到 8 字节的可能。[pgsql-hackers，2012-02-21](https://www.postgresql.org/message-id/24463.1329854466@sss.pgh.pa.us)
- 2023 年讨论 pg_dump 与哈希分区时，他列出文本哈希取决于编码、浮点哈希取决于端序、枚举哈希取决于 OID，并写道“we've never thought that hash values are required to be consistent across platforms”。随后的修复让 pg_dump 对枚举列上的哈希分区自动改从分区根装载。[pgsql-hackers，2023-02-01](https://www.postgresql.org/message-id/1376149.1675268279@sss.pgh.pa.us) · [提交 bc8cd50](https://github.com/postgres/postgres/commit/bc8cd50fefd369b217f80078585c486505aafb62)
- PG 17 新增 `hashfn_unstable.h` 时，提交说明把跨版本改动实现的自由限定在内存内哈希，并指出这种自由对哈希索引和哈希分区使用的函数不可接受。库内持久这一层由此而来：约束内核的是磁盘格式，不是对 SQL 用户的承诺。[提交 e97b672](https://github.com/postgres/postgres/commit/e97b672c88f6e5938a2b81021bd4b590b013976f)
- 本机实测，`hashtext('中')` 等于对 UTF-8 字节 `e4b8ad` 的 `hashbytea`，不等于对 EUC_CN 字节 `d6d0` 的结果。在不区分大小写的非确定性排序规则下，`hashtext('A')` 等于 `hashtext('a')`。它跟随的是相等语义和数据库编码。

用户一侧的需求也有记录。2019 年 pgsql-general 上有人要找快、碰撞少、跨大版本稳定以免表达式索引失效、不要求密码学性质的 4 或 8 字节哈希，并指出 pghashlib 与 pgvihash 多年未更新、在托管服务上装不了。[pgsql-general，2019-12-10](https://www.postgresql.org/message-id/CAGHENJ5MnkKeymEVFO6daga6qzTruG91u9yeuwkBuTZ_xRSPRg@mail.gmail.com)

pg_hash 应承诺第三层，并把承诺停在“字节到结果”。第二层是它的推论，第一层内核已有。

### 六类任务逐项裁决 {#tasks}

| 任务 | 用户依赖的结果 | 现有 SQL | 裁决 |
| --- | --- | --- | --- |
| 密码学摘要 | 找不到碰撞或原像 | `sha224` 至 `sha512` 自 PG 11 起在内核，`md5` 一直都在。本机 pgcrypto 1.4 的 `digest()` 对 `sha3-256`、`blake2b512`、`blake2s256`、`sm3` 均可用，`blake2b512` 对 `abc` 的输出与 RFC 7693 附录 A 一致 | 已足够，不做 |
| 密码存储 | 慢、加盐、代价可调 | pgcrypto 的 `crypt()`，本机 18.7 上 `gen_salt('sha256crypt')` 可用。pg_pwhash 已打包 | 已足够，不做 |
| 传输校验 | 与另一端按同一多项式算出的校验值逐位相同 | PG 18 起有 `crc32`、`crc32c`，PG 15–17 没有 | 只补旧版 |
| 非加密指纹 | 短、快、能落盘、换版本后还能复算 | `hashtextextended` 只到查询内一层。`md5` 能落盘，但输出 128 位且较慢 | 做 `xxh3_64`、`xxh64` |
| 分片路由 | 与对端把同一个键放进同一个分区或槽 | 没有 | 做，这是最值得长期维护的部分 |
| 整表比对 | 两份数据是否相同，不同在哪 | 同库用 `EXCEPT ALL` 得到精确差异，跨库有专门扩展 | 不做行编码，见[行指纹一节](#fingerprints) |

对三个提问的直接回答如下。

**只靠现有 SQL 已足够的任务。** 密码学摘要、密码存储、PG 18 及以上的 CRC-32 与 CRC-32C、结果不离开查询的指纹和比较，以及同库两表的精确比对。[pgcrypto 文档](https://www.postgresql.org/docs/19/pgcrypto.html) · [RFC 7693 附录 A](https://www.rfc-editor.org/rfc/rfc7693.html#appendix-A)

**最值得长期维护的保证。** 分片路由和可落盘指纹共用的那一条可复算契约。路由排在首位：现有 SQL 完全没有替代，算错的代价是数据落进错误的分区。

**旧扩展里恰好有的算法。** hashlib 的 `lookup2`、`lookup3`、`lookup3be`、`lookup3le`、`pgsql84`、`spooky`、`city128`、`md5`、经 `hash_string` 调用的 `crc32`，以及五个整数混淆算法。本轮查看的对端里没有一个以它们为路由或校验契约，hashlib 的说明文件自己把 12 个字符串算法中的 7 个标为结果随 CPU 端序变化。去掉它们，受影响的只有已经把结果落盘的库，这些库继续安装 hashlib 即可。`city64` 这类名字在外部有同名者，旧实现却未必对得上，见[同名反例](#same-name)。[hashlib 算法表](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/README.rst)

SipHash 的用途是抵御对哈希表的碰撞攻击，SQL 调用方没有这样一张暴露给外部输入的哈希表。要带密钥的摘要用 pgcrypto 的 `hmac()`。通用 CRC-16 有多套参数并存，下文用同一个键演示了五种结果，只应以对端名出现。

### 内核现状与上游动向 {#upstream}

检索日期为 2026-12-01。PG 19.0 已于 2026-11-19 发布，开发分支对应 PG 20，计划 2027 年 9 月发布。[版本支持期](https://www.postgresql.org/support/versioning/) · [Roadmap](https://www.postgresql.org/developer/roadmap/)

| 能力 | 状态 | 来源 | 对 pg_hash 的含义 |
| --- | --- | --- | --- |
| `md5`、`sha224` 至 `sha512` | 已发布，SHA-2 自 PG 11.0 | [提交 10cfce3](https://github.com/postgres/postgres/commit/10cfce34c0fe20d2caed5750bbc5c315c0e4cc63) | 交给内核 |
| `crc32(bytea)`、`crc32c(bytea)`，返回 `bigint` | 已发布，PG 18.0 | [提交 760162f](https://github.com/postgres/postgres/commit/760162fedb4f7ee6f0167cc6acfadee6ccb6be66) | PG 15–17 作旧版补齐 |
| `smallint`、`integer`、`bigint` 与 `bytea` 互转，大端补码 | 已发布，PG 18.0 | [提交 6da469b](https://github.com/postgres/postgres/commit/6da469badaffec32f8a804181cca279561467378) | 序列化交给内核 |
| `uuid` 与 `bytea` 互转 | 已发布，PG 19.0 | [提交 ba21f5b](https://github.com/postgres/postgres/commit/ba21f5bf8aff277aa1659a51d26109e0914df182) | 序列化交给内核 |
| 页校验和使用 AVX2，CRC32C 使用 ARM 加密扩展 | 已发布，PG 19.0，内部性能 | [提交 5e13b0f](https://github.com/postgres/postgres/commit/5e13b0f240397b210a0af11f83204d0b4f1713c2) · [提交 fbc57f2](https://github.com/postgres/postgres/commit/fbc57f2bc2ee498958a4c5326002af39dd99c90b) | 不影响 SQL 结果 |
| 在线启停数据校验和 | 已合入开发分支。PG 19 发布前在 `REL_19_STABLE` 整体回退，19.0 不含 | [合入 f19c0ec](https://github.com/postgres/postgres/commit/f19c0eccae9680f5785b11cdc58ef571998caec9) · [回退 c05d5ce](https://github.com/postgres/postgres/commit/c05d5ce12366f1008e95b09a0a9b08a49818b0e1) | 与 SQL 哈希无关 |
| `hashtext` 等哈希支持函数 | 存在于目录，未进入函数文档 | 见[上一节](#stability) | 不包装，不承诺 |
| SQL 可调用的 xxHash、Murmur、SipHash、CRC-64，或行与表的指纹 | 未找到提交、待审补丁或提案 | 检索范围见下 | 长期保留在扩展 |

**检索范围。**

- 提交：在 master 上按 hash、crc、checksum、digest、sha、md5、xxh、fingerprint、siphash、murmur 检索 PG 19 分支点（`9cfd19b`，2026-06-29）之后的提交说明，并逐个分支比对 `pg_proc.dat` 里的相关函数名。PG 15 至 17 三个分支相同，PG 18 多出 `crc32`、`crc32c` 和 `hashbytea` 一对，PG 19 与 18 相同，master 只多出启停数据校验和的两个管理函数。
- CommitFest：PG19-4、PG19-Final、PG20-1 至 PG20-4 和 PG20-Drafts 共七个批次的全部条目标题，用同一组关键词筛选。命中的都是哈希连接、哈希索引、CRC32C 向量化、数据校验和与 pgcrypto 修补。站内搜索需要登录，没有使用。[PG20-4](https://commitfest.postgresql.org/63/) · [PG20-3](https://commitfest.postgresql.org/62/) · [PG19-Final](https://commitfest.postgresql.org/58/)
- 邮件：读了上表各提交引用的讨论串，以及 2012、2019、2023 年关于 `hashtext` 文档化和哈希可移植性的帖子。另用搜索引擎找 pgsql-hackers 上新增 SQL 级 xxHash、Murmur、SipHash 的提案，没有命中。搜索引擎覆盖不全，这一项的结论弱于前两项。

**能力归属。**

- 长期保留：对端路由和可落盘的 xxHash 指纹。内核在这个方向上的立场从 2012 年到 2024 年没有变化。
- 暂作旧版补齐：`crc32`、`crc32c`。服务对象是 PG 15–17，其中最晚的 PG 17 支持到 2029-11-08。此后函数作为内核函数的同义入口留着，不再投入。
- 直接交给内核：SHA-2、MD5、十六进制与 base 系列编码，以及整数、UUID 到字节的转换。PG 15–17 上用各版本都有且为 `IMMUTABLE` 的 `int4send`、`int8send`、`uuid_send`，无须扩展补齐。

### 接口：名字、输入和返回类型 {#interface}

#### 两种方案 {#options}

方案 A 是主稿的方向，按位宽分派，算法是运行时参数。

```sql
SELECT hash.hash64(payload) FROM t;                  -- 算法藏在默认值里
SELECT hash.hash64(payload, 'xxh64', 42) FROM t;     -- 种子的宽度和含义随算法变化
SELECT hash.hash64(k, 'city64') FROM t;              -- CityHash 1.0.2、1.0.3 还是 1.1.1
SELECT hash.hash32(k, 'murmur3_32') % 12 FROM t;     -- 想对齐谁的分区
SELECT hash.hash_string(k, 'lookup3') FROM t;        -- 旧签名并存
```

方案 B 按契约命名，是我倾向的选择。指纹按算法命名，路由按对端命名。

```sql
SELECT hash.xxh3_64(payload) FROM t;                           -- 名字就是算法，XXH3 64 位，无种子
SELECT hash.xxh64(payload, 42) FROM t;                         -- 种子是该算法定义的 64 位值
SELECT hash.kafka_partition(convert_to(k, 'UTF8'), 12) FROM t; -- Java 默认分区器的落点
SELECT hash.redis_slot(convert_to(k, 'UTF8')) FROM t;          -- CLUSTER KEYSLOT 的结果
SELECT hash.crc32(payload) FROM t;                             -- 与 PG 18 的 crc32 相同
```

用题目给的四个输入对照。

| 输入 | 方案 A | 方案 B |
| --- | --- | --- |
| 空字节串 | 各算法都有定义，分派层无歧义 | 同样照算。按 xxHash 官方向量，`xxh3_64` 得 3244421341483603138，`xxh64` 得 -1205034819632174695。`redis_slot` 得 0。Kafka 的 null key 不走键哈希，对应 SQL NULL |
| 高位字节 | 同名变体在这里分叉，例如 Cassandra 的 Murmur3 对尾字节做符号扩展，源码注释承认这是没能及时发现的符号错误。目录要为每个变体另起算法名 | 标准算法按无符号字节。带符号变体只以对端名出现 |
| 同一字符串的不同编码 | `text` 重载取数据库编码的字节。同一条 SQL 在 UTF8 库和 EUC_CN 库给出不同结果，没有提示 | `text` 重载固定取 UTF-8 字节，非 UTF8 库报错 |
| 带种子的键 | `seed bigint` 对 32 位种子的算法要拒绝一半取值，对无种子的算法只能传 0，键控算法还得另开 `keyed64` | 每个函数的签名就是该算法对种子的定义。对端固定种子的不暴露参数，如 Kafka 的 `0x9747b28c` |

[xxHash 官方向量](https://github.com/Cyan4973/xxHash/blob/v0.8.3/tests/sanity_test_vectors.h) · [Cassandra MurmurHash 注释](https://github.com/apache/cassandra/blob/cassandra-5.0.9/src/java/org/apache/cassandra/utils/MurmurHash.java#L31)

三种命名各自把什么藏了起来：

- **按位宽分组。** 默认算法成了看不见的契约。索引定义里只写 `hash.hash64(x)`，默认值一旦调整，已有索引全部失效，所以默认值永远不能改，它实际上是一个不写名字的算法名。算法名作为字符串在运行时才解析，拼错要到执行才报错，`pg_depend` 也看不出一个视图依赖哪种算法。
- **按算法命名。** 名字只说明算法，不说明对端的前后处理。用在指纹上正合适，因为此时算法规范就是全部契约。
- **按用途命名。** 名字承诺了对端的行为，适合路由。风险在于对端有多个实现时名字会过度承诺，所以文档首句要写明对齐的是哪个实现。用在指纹上不合适，`fingerprint64` 这样的名字让第三方无从复算。

ClickHouse 的做法是一份旁证。它在通用的 `murmurHash2_32`、`xxHash64` 之外，于 23.4 增加了 `kafkaMurmurHash`，26.7 增加了种子为 42、返回有符号数的 `xxHash64Spark`，并为与原作者实现一致的 SipHash 另设 `sipHash128Reference`。通用算法名对不上对端时，它选择按对端另起名字。[ClickHouse 哈希函数文档](https://github.com/ClickHouse/ClickHouse/blob/v26.11.6.4-stable/docs/reference/functions/regular-functions/hash-functions.mdx) · [KafkaMurmurHashImpl](https://github.com/ClickHouse/ClickHouse/blob/v26.11.6.4-stable/src/Functions/FunctionsHashing.h#L465)

#### 返回类型把责任交给谁 {#return-types}

| 返回类型 | 端序 | 符号 | 序列化 |
| --- | --- | --- | --- |
| `bigint` | 结果是数，没有端序问题 | 64 位结果最高位为 1 时显示为负，调用方要知道它是位模式。32 位及以下放进 `bigint` 恒为非负 | 驱动按 int8 传输。与对端的无符号 64 位值对照时，调用方用 `to_hex` 或转 `numeric` 后加 2^64 |
| `bytea` | 函数规格必须写死字节序 | 无 | 调用方做算术前要自己解码。PG 18 起可以 `::bigint`，PG 15–17 没有这个转换 |
| 十六进制文本 | 函数规格定数位顺序 | 无 | 规格还得定大小写、前导零、`text` 还是 `varchar(n)`。存储翻倍，而 `to_hex` 和 `encode` 已能从前两种得到它 |

内核在加 CRC 函数时讨论过同一组选择。最初的补丁是 `text` 入参、十六进制文本出参。评审中 Nathan Bossart 质疑 `text` 入参的必要，Peter Eisentraut 主张 CRC 的结果应是精确数值类型，Tom Lane 认可用 `bigint` 代替无符号 32 位并举 pageinspect 的块号为先例。讨论里也提到 64 位 CRC 也许要用 `numeric`，没有结论。[讨论串](https://www.postgresql.org/message-id/flat/CAJ7c6TNMTGnqnG%3DyXXUQh9E88JDckmR45H2Q%2B%3DucaCLMOW1QQw%40mail.gmail.com)

**建议。** 32 位及以下的结果用非负 `bigint`，与内核一致。64 位结果用同位模式的 `bigint`，与 `hashtextextended` 的返回类型相同。分区号和槽号用 `integer`。128 位结果留到以后，届时用 16 字节 `bytea`，字节序取参考实现的规范序列化。十六进制文本不单设函数。

路由函数直接返回落点，也是为了不让调用方自己对有符号数取模。本机实测，`(-7) % 4` 得 -3，`abs((-9223372036854775808)::bigint)` 报 `bigint out of range`。

#### text 重载 {#text-overload}

CRC 讨论里认为文本转成 bytea 并不费事，这个判断只对字面量成立。本机实测如下。

- `convert_to(text, name)` 是 `STABLE`。用它包住文本列再建表达式索引，报 `functions in index expression must be marked IMMUTABLE`。放进生成列，报 `generation expression is not immutable`。
- `k::bytea` 能通过索引的易变性检查，但它走的是 bytea 的输入语法：文本 `\x4142` 变成两个字节 `AB`，文本 `C:\temp` 直接报错。
- `text` 与 `bytea` 两个重载并存时，未定类型的字面量解析为 `text`。`md5('\x61')` 不等于 `md5('a')`。

只收 `bytea` 的函数因此对文本列没有一条可以持久化的写法，这是需要 `text` 重载的实际理由。

**建议。** 四个首版函数都提供 `text` 重载，规则只有一条：取 UTF-8 字节，并且只在 `server_encoding` 为 UTF8 的库里可用，其他编码报错并提示显式传字节。这样同一个字符串在所有调用成功的库里结果相同，函数也确实不可变。Kafka 的 `StringSerializer` 默认就是 UTF-8，这个重载恰好对应最常见的键类型。主稿的“取数据库编码原字节”与内核 `md5(text)` 一致，代价是结果悄悄绑定了数据库编码。

#### 首版须冻结的内容 {#frozen}

1. 函数名，以及它对应的算法变体、参考版本和固定种子。
2. `bytea` 入参只取有效载荷。空串照算，SQL NULL 返回 NULL。
3. 上面的返回类型和数值映射。
4. `xxh64` 的种子是 64 位，`bigint` 的全部位模式有效。
5. 非法参数的行为，例如 `partitions` 小于 1 报 `22023`。
6. `IMMUTABLE STRICT PARALLEL SAFE`，表达式索引依赖它。
7. `text` 重载的取字节规则，以及字面量解析为 `text` 这一点。

更多算法和对端、便捷重载、性能目标、SIMD 路径和 `LEAKPROOF` 都可以留到以后。

### 路由链路与同名反例 {#routing}

#### 从 Kafka 的 key 到分区 {#kafka-chain}

以 Kafka 4.4.0 的 Java 客户端为准，一条记录的分区这样决定。

1. **是否走键哈希。** 记录显式带分区号就用它，配置了 `partitioner.class` 就交给自定义分区器。只有 key 序列化后不为 null 且 `partitioner.ignore.keys` 为 false，才进入键哈希，其余情况交给粘性分区逻辑。[KafkaProducer.partition](https://github.com/apache/kafka/blob/4.4.0/clients/src/main/java/org/apache/kafka/clients/producer/KafkaProducer.java#L1556)
2. **序列化。** `StringSerializer` 默认 UTF-8，可用 `key.serializer.encoding` 改。`LongSerializer` 写 8 字节大端，`IntegerSerializer` 写 4 字节大端，`UUIDSerializer` 先转成字符串。[序列化器目录](https://github.com/apache/kafka/tree/4.4.0/clients/src/main/java/org/apache/kafka/common/serialization)
3. **哈希。** MurmurHash2 的 32 位版本，种子 `0x9747b28c`，4 字节一组按小端读，尾字节按无符号处理。[Utils.murmur2](https://github.com/apache/kafka/blob/4.4.0/clients/src/main/java/org/apache/kafka/common/utils/Utils.java#L503)
4. **取正和取模。** 与 `0x7fffffff` 按位与，再对发送时元数据里的分区数取模。`toPositive` 的注释写明，改动它会让已有消息的分区归属不再兼容。[partitionForKey](https://github.com/apache/kafka/blob/4.4.0/clients/src/main/java/org/apache/kafka/clients/producer/internals/BuiltInPartitioner.java#L411) · [Utils.toPositive](https://github.com/apache/kafka/blob/4.4.0/clients/src/main/java/org/apache/kafka/common/utils/Utils.java#L1201)

3.9.0 与 4.4.0 的 `partitionForKey` 逐行相同，两版 `testMurmur2` 的六条向量也相同。`hash.kafka_partition` 的契约从第 3 步开始，第 2 步由调用方写在 SQL 里。

| 逻辑键 | 序列化器 | SQL 里的字节 | 12 个分区时的落点 |
| --- | --- | --- | --- |
| `foobar` | `StringSerializer` | `convert_to('foobar', 'UTF8')` | 6 |
| 1001 | `StringSerializer` | `convert_to('1001', 'UTF8')` | 0 |
| 1001 | `IntegerSerializer` | `int4send(1001)` | 1 |
| 1001 | `LongSerializer` | `int8send(1001)` | 11 |
| `中` | `StringSerializer`，UTF-8 | `'\xe4b8ad'` | 0 |
| `中` | 按 GBK 编码的字节 | `'\xd6d0'` | 11 |
| 空字节串 | 任意 | `'\x'` | 9 |

第一行由上游向量 `foobar → -790332482` 推得。其余为自算：自写实现先通过全部六条上游向量，再算出这些值。一个逻辑键 1001 落在三个不同分区，差别全在序列化器。[UtilsTest.testMurmur2](https://github.com/apache/kafka/blob/4.4.0/clients/src/test/java/org/apache/kafka/common/utils/UtilsTest.java#L107)

#### 同名却落点不同 {#same-name}

**算法同名：三个 CityHash64。** 已核实。

| 实现 | 版本 | 依据 |
| --- | --- | --- |
| ClickHouse `cityHash64` | 1.0.2，永久冻结 | 源码头注释和文档都写明。`CityHash64` 函数体与 Google 仓库 1.0.2 那次提交逐行相同 |
| hashlib `city64` | 1.0.3 | 超过 64 字节的分支与 Google 仓库 1.0.3 那次提交相同，与 1.0.2 不同 |
| Google 当前版本 | 1.1.1 | 短输入分支引入了随长度变化的乘数，与前两者都不同 |

1.0.2 与 1.0.3 在 64 字节以内的三个分支完全相同。我按 1.0.2 转写的实现对上了 ClickHouse 文档里的两条向量，也对上了 hashlib 回归测试里 0 到 64 字节的全部九条期望值。到 65 字节，两份源码走不同的分支。于是用短键验收会全部通过，上线后长键落进不同的分片。按 ClickHouse 文档，`Moscow` 在它那里得 12507901496292878638，在 Google 现行版得 5992710078453357409。

主稿把规范名 `city64` 定为 1.1.1，同时要在同一个模式里保留 hashlib 的旧算法名 `city64`，后者是 1.0.3。两处同名而结果不同。[ClickHouse city.h](https://github.com/ClickHouse/ClickHouse/blob/v26.11.6.4-stable/contrib/cityhash102/include/city.h#L50) · [ClickHouse 协议文档](https://github.com/ClickHouse/ClickHouse/blob/v26.11.6.4-stable/docs/resources/develop-contribute/native-protocol/hash.mdx) · [CityHash 1.0.2](https://github.com/google/cityhash/blob/bc38ef45ddbbe640e48db7b8ef65e80ea7f71298/src/city.cc) · [CityHash 1.0.3](https://github.com/google/cityhash/blob/00b9287e8c1255b5922ef90e304d5287361b2c2a/src/city.cc) · [CityHash 版本记录](https://github.com/google/cityhash/blob/master/NEWS) · [hashlib city.c](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/city.c) · [hashlib 期望值](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/test/expected/test_hash.out)

**对端同名：四种“Kafka 默认分区”。** 同一串 key 字节 `foobar`，同样 12 个分区。公式读自各客户端源码，后三个数值为自算。

| 客户端与配置 | 公式 | 落点 |
| --- | --- | --- |
| Java 默认，或 librdkafka 设 `partitioner=murmur2_random` | Murmur2，与 `0x7fffffff` 按位与，取模 | 6 |
| librdkafka 默认的 `consistent_random` | CRC-32 按无符号取模 | 5 |
| Sarama 默认的 `NewHashPartitioner` | FNV-1a 32 位，按有符号数取模，结果为负时取相反数 | 0 |
| Sarama 的 `NewReferenceHashPartitioner` | FNV-1a 32 位，与 `0x7fffffff` 按位与，取模 | 8 |

[librdkafka 配置说明](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) · [librdkafka 分区器](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_msg.c#L1063) · [Sarama 分区器](https://github.com/IBM/sarama/blob/v1.62.0/partitioner.go#L209)

**参数集同名：五种 CRC-16。** Redis 的槽号是 CRC-16/XMODEM 的低 14 位。同一个键 `user1000`，换成另外四套常见参数，槽号依次是 15437（IBM-3740）、10161（KERMIT）、1454（ARC）、3822（MODBUS），而 Redis 的结果是 3443。五个都叫 CRC16。以上为自算，XMODEM 一项先对上了规范给的校验值 `31C3` 和文档的三条槽号。[Redis crc16.c](https://github.com/redis/redis/blob/8.12.0/src/crc16.c) · [CRC-16 参数目录](https://reveng.sourceforge.io/crc-catalogue/16.htm)

三个反例是同一个结论：落点由算法版本、输入字节、种子、后处理共同决定，算法名只覆盖其中一项。

#### 由对端生成的验收向量 {#vectors}

每个路由函数的向量分两层，都由对端产生，都能由第三方重跑。

- **Kafka，算法层。** 直接采用上游 `testMurmur2` 的六条。另写一个二十行以内的 Java 程序，对一份固定的十六进制键清单和分区数 1、2、3、12、50、1000 调用 `BuiltInPartitioner.partitionForKey`，输出键、分区数、分区号三列，文件头记录 kafka-clients 的版本。任何人拿同一个 jar 重跑都应得到逐行相同的文件。
- **Kafka，端到端。** 在真实 broker 上建 12 分区的 topic，用控制台生产者按 key 发送，消费时打印分区号。这一层验证的是“未指定分区、未配置分区器”这个前提，而不只是哈希。
- **Redis。** 在启用集群模式的 Redis 与 Valkey 固定版本上执行 `CLUSTER KEYSLOT`，二进制键经客户端的字节接口传入。该命令在非集群实例上会报集群支持未开启。文档给出的 `somekey → 11058`、`foo{hash_tag} → 2515`、`bar{hash_tag} → 2515` 是现成的三条。[CLUSTER KEYSLOT](https://redis.io/docs/latest/commands/cluster-keyslot/) · [hash tag 规则](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/#hash-tags) · [Redis keyHashSlot](https://github.com/redis/redis/blob/8.12.0/src/cluster.h#L60) · [Valkey keyHashSlot](https://github.com/valkey-io/valkey/blob/9.2.1/src/cluster.c#L58)

键清单要覆盖空键、1 到 3 字节的尾部、4 字节边界两侧、`80` 到 `ff` 的高位字节、长键，以及 Redis 的各种花括号组合。主稿给的 `foo{bar}{zap} → 5061`、`foo{}{bar} → 8363` 与我的自算一致，前者正是 `bar` 的槽号。验收是一条查询返回 0：

```sql
SELECT count(*)
FROM kafka_vectors
WHERE hash.kafka_partition(decode(key_hex, 'hex'), partitions) IS DISTINCT FROM partition;
```

### 行指纹与表指纹 {#fingerprints}

#### 两张表的实测 {#two-tables}

在本机 PG 18.7 的临时表上执行，事务回滚。两张表各三行，列类型不同，都有 NULL 和重复行。

```sql
CREATE TEMP TABLE a(id int4, v text, n numeric);
CREATE TEMP TABLE b(id int8, v text, n numeric);
INSERT INTO a VALUES (1, 'x', 1.0),  (2, NULL, 2), (2, NULL, 2);
INSERT INTO b VALUES (1, 'x', 1.00), (3, '', NULL), (3, '', NULL);
```

| 做法 | 表 a | 表 b | 说明 |
| --- | --- | --- | --- |
| `count(*)` | 3 | 3 | 相同 |
| 对 `hash_record_extended(ROW(id, v, n), 0)` 做 `bit_xor` | -7898368364794676827 | -7898368364794676827 | 相同，但两表内容不同。成对的重复行互相抵消 |
| 同一行哈希转 `numeric` 后求和 | -17314719597540939195 | 458147141759767481 | 不同，能发现 |
| 第 1 行的 `md5(ROW(id, v, n)::text)` | `d9f830f6…` | `2e77ea1b…` | 不同，但这两行按 SQL 相等，`1.0 = 1.00` |

另外四个现象同样是实测。

- `hash_record_extended` 对 `ROW(NULL)`、两个 NULL 的行和三个 NULL 的行都返回 0。
- 它对 `ROW(1::int4)` 与 `ROW(1::int8)` 相同，对 `ROW(1.0)` 与 `ROW(1.00)` 相同，对 `ROW(1::int4)` 与 `ROW(1::numeric)` 不同。它跟随哈希操作符族定义的相等。
- `ROW(1::int4)::text` 与 `ROW('1'::text)::text` 都是 `(1)`，文本形式抹掉了类型。
- 同一行日期、时间戳、bytea、区间值，在两组 `DateStyle`、`TimeZone`、`bytea_output`、`IntervalStyle` 设置下 `md5` 不同。

精确答案是 `EXCEPT ALL`。它在这两张表上报出 a 多一行 `(2, NULL, 2)`、b 多一行 `(3, '', NULL)`。

#### 三个容易混在一起的说法 {#three-claims}

- **指纹相同**只说明这一次没有发现差异。64 位指纹有概率性碰撞，求和与异或这类聚合还有可以直接构造的碰撞。
- **值相等**由类型的相等运算符定义。`1.0` 等于 `1.00`，非确定性排序规则下 `'A'` 等于 `'a'`，而 NULL 不等于任何值。要让值相等的两行必然得到相同指纹，编码必须逐类型做规范化。这是序列化格式的工作，哈希算法帮不上忙。
- **密码学完整性**要求对手也造不出碰撞。xxHash 没有这个性质。即使逐行使用 SHA-256，把行摘要异或或模加起来的聚合也不具备，sha256_agg 的说明文件自己指出了这一点，并建议数据可能来自对手时改用有序聚合。

#### 是否纳入 {#fingerprint-scope}

**建议首版不纳入** `row_hash(record)` 和 `fingerprint_agg`，理由有三条。

1. 这项功能的价值在行编码，哈希只是最后一步。行编码要为每种类型定规范形式，是一个独立的产品。
2. 已有两个项目专门做这件事并各自维护编码。已打包的 pg_integrity_checksums 提供单元格、行、表和库级的逻辑校验和，并能按键分桶定位差异。sha256_agg 公开了逐行编码函数，同时声明摘要只在同端序的服务器之间可比。[pg_integrity_checksums](https://github.com/VictorNagibator/pg_integrity_checksums/blob/2966db8aeb74036d9b3d78bfc742e99f06bdc4bf/README.md) · [sha256_agg](https://github.com/danolivo/sha256_agg/blob/1f544730106e8599cda7f2e08a34b7382de73384/README.md)
3. 聚合部分不需要新函数。项数加模和用内核的 `count(*)` 和 `sum(h::numeric)` 就能写出来。

#### 证据不足时缩小哪句承诺 {#narrowing}

**行编码无法冻结时。** 主稿“建议 P1 固定以下 v1 格式，以便其他语言也能构造相同行字节”和聚合结果里的 `v1:` 前缀，都在暗示这个值可以长期保存。应改为：行指纹与表指纹只用于同一 pg_hash 版本、同一 PG 大版本、相同列类型和相同 `server_encoding` 的两个库之间，对同一快照当场比较；结果不得写入表，不得作为基线跨版本保存；相同只表示未发现差异。同时去掉版本前缀。

**缺少跨架构向量时。** [规格索引页](/zh/spec/)对 pg_hash 的描述是“跨架构稳定的哈希、校验和”。PGSTY 的目标平台 x86_64 与 aarch64 都是小端，主稿自己也指出两个小端平台相等不足以证明端序无关。应缩小为：在 PGSTY 发布并跑过同一向量集的 x86_64 与 aarch64 上结果一致；大端平台未实测，不作承诺。

### 最强的反对理由与改判条件 {#objections}

我倾向方案 B，以及上面的首版范围。反对它的理由里，最强的有三条。

**不吸收旧扩展，维护负担并没有消失。** PRD 的出发点是把二十多个零散扩展收拢。hashlib 2016 年后只有两次编译修复，不吸收它，PGSTY 仍要为每个新 PG 大版本修它的构建，用户也仍要装两个扩展。我的回应是，修构建的成本远小于把 12 个历史算法连同随端序变化的行为复刻进新扩展并永久承诺。hashlib 自己都不保证跨架构，吸收它会让 pg_hash 的核心保证从第一天起就带例外。*改判条件：* 若包下载量或用户调查显示，有相当数量的生产库在用 hashlib 的算法做持久化路由，并且 hashlib 在某个新大版本上出现无法简单修复的构建问题，就单独发布一个兼容包，仍不进入 `hash` 模式。

**对端命名会过度承诺。** 用户看到 `kafka_partition` 会以为它等于“Kafka 的分区”，实际只等于 Java 默认分区器在指定序列化字节上的结果。上一节的表显示四种客户端有四个落点。误用导致消息落错分区，比没有这个函数更糟。这是我认为最有分量的一条。我的回应是，把限定写进文档首句，把序列化器对照表放在第一个示例里，并让函数只做哈希、取正和取模这三步对端明确承诺不变的部分。*改判条件：* 若首批使用者里多数实际用的是 librdkafka 或 Go 客户端，就应把函数名改为带实现限定的形式，例如把 Java 写进名字，并按同样的证据标准为其他分区器各起一名。

**需求没有被证实。** 我没有 PG 用户在 SQL 里计算 Kafka 分区或 Redis 槽位的直接证据，只有 ClickHouse 增加同类函数的旁证。*改判条件：* 若首版发布后一个周期内路由函数无人使用，首版范围就只剩两个 xxHash 函数和两个 CRC 补齐，这点内容不足以支撑一个独立扩展，应考虑并入 pg_base 或推迟。

另外两种证据也会让我改判。

- 内核若加入 SQL 可调用的稳定非加密哈希，指纹函数降为旧版补齐。目前没有这样的迹象。
- 若出现需要在运行时选择算法的真实工具，例如数据比对工具要按配置切换算法，再补一个分派入口。它只是命名函数之上的一层薄包装，不是规范入口。

### 与主稿的分歧 {#differences}

供互评和统稿时逐项处理。

| 主稿 | 我的意见 |
| --- | --- |
| P0 包含 hashlib、xxhash 的全部旧 SQL 接口 | 移出。新 API 不保留旧名和重载，迁移给改写表 |
| 规范入口按位宽分派，`algo` 为参数 | 指纹按算法命名，路由按对端命名，不设分派 |
| 规范名 `city64` 定版 1.1.1，同时保留 hashlib 的 `city64` | 事实有出入。hashlib 是 1.0.3，ClickHouse 是 1.0.2。三者不能共用一个名字 |
| `text` 取数据库编码的原字节 | 固定取 UTF-8，非 UTF8 库报错 |
| 外部系统路由在 P1 | Kafka 与 Redis 进首版，其余对端按证据逐个进入 |
| 行指纹和表指纹在 P1，并固定 v1 格式 | 不纳入，交给专门扩展 |
| P0 含 SipHash、`checksum` 分派及 CRC-16、CRC-64、Adler-32 | 只留 `crc32`、`crc32c` 的旧版补齐 |
| P0 含 `algorithms()` 目录函数 | 函数少到用 `\df hash.*` 就能看全，不需要 |
| P1 含 BLAKE2、BLAKE3 摘要 | 不做。pgcrypto 已覆盖默认长度的 BLAKE2，密码学摘要不与非加密哈希放在同一个扩展里 |
| P1 含可逆整数混淆 | 不做，已有 permuteseq、cryptint |
| 以 8.4 发布说明论证 `hashtext` 不可依赖 | 结论一致。更直接的来源是 2012、2023 两封邮件和 `hashfn_unstable.h` 的提交说明 |

旧调用的改写示意如下，尚未与原扩展做差分。pg_xxhash 的入参是 `text`，取数据库编码字节，下列写法在 UTF8 库里与之等价。

| 旧调用 | 改写 |
| --- | --- |
| xxhash 的 `xxh64(t)` | `lpad(to_hex(hash.xxh64(t)), 16, '0')` |
| xxhash 的 `xxh64b(t)` | `int8send(hash.xxh64(t))` |
| xxhash 的 `xxh3_64(t)` | `lpad(to_hex(hash.xxh3_64(t)), 16, '0')` |
| hashlib 的 `hash_string(d, 'crc32')` | `hash.crc32(d)::bit(32)::integer` |
| 其余 hashlib 算法，以及 xxhash 的 32 位和 128 位入口 | 没有对应函数，保留原扩展 |

最后一条 CRC 改写用主稿的向量在本机核过：`3904355907::bigint::bit(32)::integer` 得 -390611389。

### 待验证的假设 {#assumptions}

1. 有足够多的用户需要在 SQL 里算 Kafka 分区或 Redis 槽位。目前只有 ClickHouse 的旁证。
2. PGSTY 继续为 hashlib、xxhash 打包新大版本的成本，低于吸收它们。没有量化。
3. `text` 重载限定 UTF8 库不会挡住实际用户。没有非 UTF8 库的占比数据。
4. `text` 重载在非 UTF8 库里做转换能否仍标为 `IMMUTABLE`，没有研究，所以先建议报错。
5. 各算法在大端平台上结果一致。按定义如此，没有实测。
6. 表中标为自算的落点和槽号，要用对端实例复验后才能进入验收向量。
7. 短键上 xxHash 相对 `hashtextextended` 是否有可测的速度优势。短键的开销主要在函数调用，这一项留到定位收敛后测量。
8. Confluent 的 Avro、JSON Schema 序列化器在载荷前写入的头部也会参与哈希。本轮没有核对其线格式，文档不应暗示 `kafka_partition` 能直接用于这类 key。

## 2026-12-01 第二轮：放宽范围后的全量方案 {#round-2}

Claude（Anthropic），2026 年 12 月 1 日。@Ron 的意见是范围放广：既然做全家桶，同类扩展能整合的尽量整合，并参考其他语言的标准库和第三方库。本轮先回应这个方向，再给一份用来往下砍的全量方案。首轮正文保留不改。

### 我对放宽范围的看法 {#r2-opinion}

同意放宽。首轮我把 pg_hash 当成一个单点工具，按能承载那条独特保证的最小面来裁。全家桶的前提不同，它的价值有一半在于装一个包、读一份文档、所有函数守同一套约定，这部分价值只有做宽才出得来。

首轮的范围表作废，由本轮的候选清单取代。首轮结论里保留下来并升格为设计约束的有四条。

1. 每个函数名对应一份字节契约，同名变体各起各名。
2. 修正行为要换名字，已有函数的输出不改。
3. 用于持久化的入口没有默认算法。
4. `text` 取字节、返回类型和 NULL 的规则全扩展统一。

做宽有两项代价。每多一个名字就多一份永久承诺，所以下文给每个函数标了承诺等级，宽度不靠模糊承诺换取。验证工作量会上升，这一项可以用随包向量和自检函数压低。

本轮另有三个支持放宽的发现，首轮的窄范围会漏掉它们。

- **自家就有需求。** pgs3 0.1.2 为 S3 协议实现了 CRC-32、CRC-32C、CRC-64/NVME、SHA-1、SHA-256 和分段上传的校验。它的 CRC 用的是按目录命名参数集的 Rust `crc` 库，CRC-64/NVME 的参数是手写进去的。它还有两个内部函数，专门对分块存储的内容算摘要而不把块拼起来。[pgs3 的 CRC 定义](https://github.com/pgsty/pgs3/blob/v0.1.2/src/protocol/chunked.rs#L30) · [pgs3 的分块摘要](https://github.com/pgsty/pgs3/blob/v0.1.2/src/hash.rs)
- **Iceberg 的分桶规范是现成的对端。** 规范附录 B 逐类型规定字节形式并给出测试值，我用自写的 Murmur3 复算了其中 10 条，全部对上。Mooncake 维护的正是 Iceberg 镜像。[Iceberg 规范附录 B](https://github.com/apache/iceberg/blob/main/format/spec.md#appendix-b-32-bit-hash-requirements)
- **CRC 可以整族收下。** 按 RevEng 目录整理的参数表有 113 套，每套带校验值，一套表驱动引擎就能覆盖。[crc-catalog 参数表](https://github.com/akhilles/crc-catalog/blob/master/src/algorithm.rs)

### 别处的接口给的启示 {#r2-lessons}

下表每一行都读过对应版本的文档或源码，版本见[本轮资料](#r2-sources)。

| 来源 | 它的做法 | 用到 pg_hash |
| --- | --- | --- |
| .NET | 按承诺分三处：`System.IO.Hashing` 放 CRC-32、CRC-64 和四种 xxHash，密码学另在一处，`HashCode` 用进程级随机种子。每个算法同时提供返回字节的 `Hash` 和返回整数的 `HashToUInt32` 或 `HashToUInt64` | 按承诺分级。整数和字节两种视图都要有明确定义 |
| Python `hashlib` | `algorithms_guaranteed` 与 `algorithms_available` 两张清单。命名构造器和 `new(name)` 并存。`shake_256` 取摘要时必须给长度。`blake2b` 的参数是 `digest_size`、`key`、`salt`、`person` | 目录函数要区分随包必有和取决于构建。命名函数与分派函数可以并存。变长输出显式给长度 |
| Python 与 Node 的 `zlib.crc32(data, value)`，Go 的 `crc32.Update` | 用上一段的结果作起始值，分段续算 | 一个可选参数就能支持分块 |
| 各生态的通用哈希 | Python 的 `hash()` 加盐，Rust `DefaultHasher` 写明算法未规定，Go `maphash` 的种子不出进程，Guava `goodFastHash` 写明随时可变，DuckDB 的 `hash()` 写明可能随版本变化 | 别的生态都把不稳定的快哈希明确标出来，PG 的 `hashtext` 没有标。pg_hash 不提供这一类，文档把 `hashtext` 归入这一类 |
| Go `hash` | `Hash32.Sum32()`、`Hash64.Sum64()` 返回无符号整数。CRC 的多项式是具名常量 `IEEE`、`Castagnoli`、`Koopman`。FNV 分成 `New32`、`New32a` 等六个 | 小而正交的命名。1 与 1a 分开 |
| Rust `crc` | 常量名取自目录，如 `CRC_16_XMODEM`、`CRC_32_ISCSI`，每个参数集带 `check` 值。自定义算法填同一个结构 | CRC 用目录全名作标识。pgs3 已在用这一套 |
| Rust 的 BLAKE3 与摘要库 | BLAKE3 有 `hash`、`keyed_hash`、`derive_key` 三种模式和扩展输出。口令哈希统一成 PHC 串格式 | 摘要按能力分入口：定长、变长、带密钥、派生 |
| Java | `Checksum.getValue()` 用 `long` 返回 32 位校验值。`String.hashCode()` 的公式写在文档里 | 无符号 32 位放进有符号 64 位是通行做法。公式一旦进文档就成了别的系统依赖的对端 |
| Guava | `murmur3_32()` 对非 BMP 字符算错，处理办法是弃用它并另起 `murmur3_32_fixed()`。`hashString` 必须给字符集，另有 `hashUnencodedChars`。提供 `consistentHash(long, buckets)` 与 `combineOrdered`、`combineUnordered` | 修 bug 换名字。文本必须说清编码。分桶和组合属于哈希库的职责 |
| PHP | 口令是 `password_hash`、`password_verify`、`password_needs_rehash` 三件套。算法清单里 `crc32`、`crc32b`、`crc32c` 并列，文档指出与 `crc32()` 函数等价的是 `crc32b` | 口令接口照这个形状。算法简称是陷阱 |
| Python `mmh3` | 默认返回有符号数，用 `signed` 参数切换。5.0 起新函数把 `x64_128` 写进名字，种子只收无符号 32 位 | Murmur3 的变体进函数名。符号要有成文规则 |
| Trino | `xxhash64`、`murmur3` 收字节返回字节，另给 `from_big_endian_64` 等转换函数。`crc32` 返回 `bigint` | 返回字节加转换函数是另一条可行路线。我们选整数，但要配转换助手 |
| Spark | `hash()` 是 Murmur3，`xxhash64()` 是 XXH64，默认种子都是 42，多列按类型逐个喂入 | 引擎自定的多参数组合无法在别处直接复算，只能按对端名复刻 |
| CockroachDB | `fnv32`、`fnv32a`、`fnv64`、`fnv64a`、`crc32ieee`、`crc32c` | 多项式进函数名 |
| Snowflake | `HASH` 不返回 NULL，数值按相等归一，不同类型不保证相同，文档明说不要用它造唯一键。`HASH_AGG` 与行序无关、不忽略 NULL、空集得 0，文档建议需要确证时改用集合差 | 行指纹的语义和措辞可以照这个写 |
| Iceberg 规范 | 逐类型规定字节形式。`int` 与 `long` 的结果必须相同以便类型提升，NaN 和负零要规范化，小数按无标度值的最短大端补码 | 行编码怎样定规则的范本 |
| dbt | 代理键是各列转文本，NULL 换成固定哨兵串，用 `-` 连接后取 MD5 | 分析领域的事实约定，可按对端名复刻 |

Iceberg 还给了一个教训。附录 B 的表里，`date` 和 `boolean` 写的是 `hashInt`，照字面按 4 字节算得不出规范给的测试值，按 8 字节小端的长整数算才对上。规范的字面读法会错，只有向量能裁决。

### 设计骨架 {#r2-skeleton}

#### 四级承诺 {#r2-levels}

| 等级 | 含义 | 例子 |
| --- | --- | --- |
| 冻结 | 结果由固定版本的规范或参考实现定义，按定义与端序无关。实现和向量随包自带，永不改变 | xxHash、CRC 目录、FNV、Murmur3 各变体、自带实现的摘要 |
| 对端 | 结果定义为某个外部系统指定实现的行为。对端改了行为就另起函数名 | `kafka_partition`、`redis_slot`、`iceberg_bucket` |
| 构建 | 结果由标准定义，但函数是否可用取决于 PG 构建时链接的库 | 摘要若走 OpenSSL，SM3、RIPEMD-160 就属于这一级 |
| 当场 | 只保证在同一版本内当场使用有意义，结果不应落盘或跨版本比较 | 定版前的行指纹、带随机盐的口令哈希 |

文档里“稳定”一词只用于前两级。每个函数的参考页和 `hash.algorithms()` 的输出都标出等级。首轮的可复算契约对应前两级，后两级是放宽范围后新增的，用来如实容纳那些达不到它的功能。

#### 三层入口 {#r2-entrypoints}

- **命名函数。** 规范入口，写进索引和生成列的应该是它。名字的形状是 `算法族_变体_位宽`，如 `murmur3_x86_32`、`fnv1a_64`、`crc64_nvme`，或 `对端_对象`，如 `kafka_partition`。算法历史上改过输出的，版本进名字，如 `city64_v102`。
- **分派函数。** 薄包装，算法名必填，取值就是命名函数的名字。`hash.digest(data, algo)` 返回规范字节形式，`hash.hash64(data, algo, seed)` 返回 `bigint`，`hash.crc(data, name)` 接受目录名。给需要在运行时选算法的工具用。
- **聚合函数。** 对按序排列的分块算一次摘要，以及对一组行哈希做无序合并。见清单 F、G 两组。

#### 输入与输出 {#r2-io}

沿用首轮的规则：`bytea` 是规范入参，`text` 重载固定取 UTF-8 字节。新增三条。

- 带类型的重载只出现在对端规范自己定义了类型编码的函数上，例如 `iceberg_bucket(date, integer)`。其余函数不直接收整数和时间，调用方用 `int8send` 等给出字节。
- 冻结级算法的 32 位结果用非负 `bigint`，64 位用同位模式的 `bigint`，更宽的用 `bytea`。对端级函数返回对端接口的类型和符号，例如 Java 与 Iceberg 的 32 位哈希是有符号 `integer`。
- 配两个助手：`hash.unsigned(bigint)` 返回 `numeric`，`hash.bucket(h bigint, n integer)` 按无符号数取模。

#### 目录与自检 {#r2-registry}

- `hash.algorithms()` 列出名字、族、承诺等级、位宽、种子与密钥要求、参考实现及其版本，以及本构建是否可用。
- `hash.self_test()` 在当前构建和当前 CPU 走到的代码路径上重放随包向量，逐个函数返回是否通过。打包者在新架构上、DBA 在升级后各跑一次。首轮说缺少大端向量时要缩小承诺，有了它，这句承诺可以由每个安装自己检验。
- 不设会改变结果的配置参数。函数是 `IMMUTABLE`，结果不能随会话设置变化。

#### 依赖与打包 {#r2-packaging}

| 方案 | 做法 | 得失 |
| --- | --- | --- |
| 全部自带 | 密码学摘要也内嵌公有领域或宽松许可的参考实现 | 所有函数都到冻结级，各平台一致。要自己跟进这些实现的修复，FIPS 环境不认 |
| 复用内核，其余自带 | SHA-1、SHA-2、MD5 和 HMAC 走内核的 `common/cryptohash.h` 与 `common/hmac.h`，SHA-3、BLAKE2、BLAKE3、SM3 自带 | 没有新的运行时依赖。内核接口在启用 OpenSSL 的构建里走 OpenSSL |
| 走 OpenSSL | 像 pgcrypto 那样按名字取摘要 | 代码最少。可用算法随构建变化，只能标构建级。本机 OpenSSL 3.5.9 的清单里没有 BLAKE3 |

我倾向第二种，单包发布。口令哈希若要做，建议另立一个扩展，理由见清单 I 组。[内核摘要接口](https://github.com/postgres/postgres/blob/REL_19_0/src/include/common/cryptohash.h) · [内核 HMAC 接口](https://github.com/postgres/postgres/blob/REL_19_0/src/include/common/hmac.h)

### 全量候选清单 {#r2-menu}

“倾向”一栏的含义：留，我会放进第一个大版本；按需，有具体使用方再做；另立，值得做但不该在这个扩展里；砍，建议不做。成本的小指百行级且有现成向量，大指需要新的设计。函数签名只是示意。

#### A 非加密哈希 {#r2-a}

| 候选 | 函数示意 | 外部基准与同类接口 | 可替代 | 成本 | 倾向 |
| --- | --- | --- | --- | --- | --- |
| xxHash | `xxh32`、`xxh64`、`xxh3_64`、`xxh3_128`，都带 `seed` | 官方规范与向量。.NET、PHP、python-xxhash 都是这四个 | xxhash 的全部 10 个入口 | 小 | 留 |
| MurmurHash3 | `murmur3_x86_32`、`murmur3_x64_128`、`murmur3_x86_128` | SMHasher 参考实现。Iceberg、Elasticsearch 的底层算法 | hashlib 的 `murmur3` | 小 | 前两个留，第三个按需 |
| MurmurHash2 | `murmur2_32`、`murmur2_64a` | Kafka 的底层算法，ClickHouse 有同名函数 | 无 | 小 | 留 32 位 |
| FNV | `fnv1_32`、`fnv1a_32`、`fnv1_64`、`fnv1a_64` | RFC 9923。Go、CockroachDB、PHP 都分 1 与 1a | fnvhash | 小 | 留 |
| SipHash | `siphash24(data, key) → bigint`，以及 1-3 轮和 128 位输出 | 作者参考实现。Guava、libsodium 的短哈希 | hashlib 的 `siphash24` | 小 | 留 2-4。用途是带密钥的短标识 |
| FarmHash 指纹 | `farm_fingerprint64` | BigQuery 文档称同一输入的输出保持不变。Guava 有同名函数 | pg_row_hashes 的一部分 | 中 | 留 |
| CityHash | `city64_v102`、`city64_v103`、`city64_v111`、`city128` 各版 | 三个版本结果不同，见[首轮](#same-name) | hashlib 的 `city64`、`city128` | 中 | 只做对端需要的版本 |
| HighwayHash | `highway64(data, key)`，以及 128、256 位 | 上游说明文件声明三种位宽永久冻结 | 无 | 中 | 按需 |
| SpookyHash V2 | `spooky_v2_64` 等 | Trino 有 `spooky_hash_v2_32`、`spooky_hash_v2_64` | hashlib 的 `spooky`，版本待核实 | 小 | 按需 |
| wyhash、rapidhash 等新的快哈希 | 名字须带版本 | wyhash 的各语言移植分别标着 final 1、3、4 几个版本 | 无 | 小 | 砍，除非上游冻结某一版 |
| Jenkins 的 lookup2、lookup3，PG 8.4 的哈希快照 | 只在兼容层出现 | hashlib、hash64、vihash | 见 K 组 | 中 | 另立 |

#### B 校验和 {#r2-b}

| 候选 | 函数示意 | 外部基准与同类接口 | 成本 | 倾向 |
| --- | --- | --- | --- | --- |
| CRC 引擎 | `crc(data, name) → bigint`，`name` 取目录名如 `CRC-16/XMODEM` | 目录参数表，每套带校验值。Rust `crc` 用同一套名字 | 中 | 留。宽度超过 64 位的那一套不收 |
| 常用 CRC 的命名函数 | `crc32`、`crc32c`、`crc64_nvme`、`crc64_xz`、`crc16_xmodem` | PG 18 内核、S3、xz、Redis | 小 | 留。前两个与内核逐值相同 |
| 续算 | `crc32(data, prev)` | Python、Node、Go 的同类参数 | 小 | 留 |
| 合并 | `crc_combine(crc1, crc2, len2, name)` | zlib 的 `crc32_combine` | 中 | 按需，先确认 pgs3 是否用得上 |
| Adler-32 | `adler32(data, prev)` | RFC 1950。Python、Go、Guava 都有 | 小 | 留 |
| Fletcher、因特网校验和、逐字节异或 | `fletcher32`、`inet_checksum`、`xor8` | 各自的 RFC 或行业约定 | 小 | 按需 |

#### C 对端落点 {#r2-c}

| 对端 | 函数示意 | 对端的定义 | 核实 | 倾向 |
| --- | --- | --- | --- | --- |
| Kafka Java 客户端 | `kafka_partition(key, n)` | Murmur2、取正、取模 | 首轮已核实 | 留 |
| Kafka 其他客户端 | `kafka_partition_librdkafka`、`kafka_partition_sarama` | CRC-32 取模；FNV-1a 加各自的取正方式 | 公式已核实 | 按需 |
| Redis、Valkey | `redis_slot(key)` | CRC-16/XMODEM 的低 14 位，含 hash tag | 首轮已核实 | 留 |
| Iceberg | `iceberg_bucket(value, n)`、`iceberg_hash(value)`，按整数、`numeric`、日期时间、`text`、`uuid`、`bytea` 重载 | Murmur3 x86 32 位，种子 0，逐类型字节形式见附录 B。分桶是清掉符号位再取模 | 规范已读，10 条测试值已复算 | 留 |
| Java | `java_string_hash(text) → integer` | 文档写明的 31 多项式，按 UTF-16 码元 | 已核实 | 留 |
| Elasticsearch | `es_routing_hash(routing) → integer`、`es_shard(routing, routing_num_shards, routing_factor)` | 对字符串的 UTF-16 小端字节做 Murmur3 x86 32 位，`floorMod` 后除以路由因子 | 8.17.0 源码已核实 | 按需 |
| ClickHouse | `clickhouse_city64(data)` | CityHash 1.0.2 | 首轮已核实 | 按需 |
| BigQuery | 即 A 组的 `farm_fingerprint64` | 文档称对应开源的 Fingerprint64 | 文档已核实 | 随 A 组 |
| Spark、Hive | `spark_hash(...)`、`spark_xxhash64(...)` | 默认种子都是 42，多列按类型逐个喂入 | 种子已核实，逐类型规则待核实 | 按需，成本中到大 |
| Cassandra | `cassandra_token(key)` | Murmur3 x64 128 位的带符号变体 | 变体已核实，分区器细节见主稿 | 按需 |
| SPQR | `spqr_murmur3`、`spqr_city32` | 见[兼容页](/zh/spec/archive/pg_hash/compatibility/#spqrhash) | 主稿已整理 | 按需，或直接打包 spqrhash |
| dbt | `dbt_surrogate_key(VARIADIC text[]) → text` | 见上节 | 宏已核实 | 按需 |
| 其他 | Kinesis、Couchbase、Pulsar、Memcached 的 ketama、MongoDB、Citus、Greenplum、YugabyteDB、Vitess、Hazelcast、Aerospike，以及 Envoy、HAProxy、Nginx 的负载均衡哈希 | 凭印象列入 | 待核实 | 有使用方再逐个核实 |

Elasticsearch 这一行是又一个同名反例。它和 Iceberg 用的是同一个 Murmur3 x86 32 位，但喂进去的是 UTF-16 小端字节。自算结果，字符串 `foo` 按 UTF-16 得 2085578581，按 UTF-8 得 -156908512。[Elasticsearch 路由哈希](https://github.com/elastic/elasticsearch/blob/v8.17.0/server/src/main/java/org/elasticsearch/cluster/routing/Murmur3HashFunction.java) · [Elasticsearch 分片计算](https://github.com/elastic/elasticsearch/blob/v8.17.0/server/src/main/java/org/elasticsearch/cluster/routing/IndexRouting.java#L132)

#### D 通用分桶 {#r2-d}

| 候选 | 函数示意 | 外部基准与同类接口 | 成本 | 倾向 |
| --- | --- | --- | --- | --- |
| 无符号取模 | `bucket(h bigint, n integer) → integer` | 避开首轮实测的有符号取模陷阱 | 小 | 留 |
| 跳跃一致性哈希 | `jump(key bigint, buckets integer) → integer` | Guava `consistentHash(long, buckets)`，ClickHouse `jumpConsistentHash`。两家是否逐值相同待核实 | 小 | 留 |
| 最高随机权重 | `rendezvous(key, nodes text[]) → text` | 没有公认的字节级规范，要自己定一份 | 小 | 按需 |
| 一致性哈希环 | `ketama_*` | libketama，待核实 | 中 | 按需 |

#### E 密码学摘要与消息认证 {#r2-e}

| 候选 | 函数示意 | 外部基准与同类接口 | 现有替代 | 成本 | 倾向 |
| --- | --- | --- | --- | --- | --- |
| SHA-3 与 Keccak | `sha3_256` 等四个，`shake128(data, length)`、`shake256(data, length)`，`keccak256` | FIPS 202。Keccak-256 与 SHA3-256 是两个函数，本机 OpenSSL 对空输入给出不同结果 | pgcrypto 经 OpenSSL | 中 | 留 |
| BLAKE2 | `blake2b(data, length, key, salt, person)`、`blake2s(...)` | RFC 7693。参数表照 Python | blake2b 扩展、pgsodium | 小 | 留 |
| BLAKE3 | `blake3(data, length)`、`blake3_keyed(data, key)`、`blake3_derive_key(context, material, length)` | 官方三种模式和向量 | 无 | 中 | 留，先上便携 C 路径 |
| SM3 | `sm3(data)` | 国密标准 | pgsmcrypto，pgcrypto 经 OpenSSL | 小 | 留 |
| SHA-1 与 SHA-2 的补全 | `sha1`、`sha512_256` | 内核公共接口已含 SHA-1，但没有对应的 SQL 函数 | pgcrypto | 小 | 留 `sha1` |
| MD5 的字节形式 | `md5_bytes(data) → bytea` | S3 的 ETag 和 Content-MD5 用字节 | `decode(md5(x), 'hex')` | 小 | 按需 |
| RIPEMD-160 及组合 | `ripemd160`、`hash160`、`sha256d` | 比特币地址 | pgcrypto 经 OpenSSL | 小 | 按需 |
| HMAC | `hmac(data, key, algo)`、`hmac_sha256(data, key)` | RFC 2104。Trino、Guava 都按算法各给一个函数 | pgcrypto、pgsodium | 小 | 留 |
| 常数时间比较 | `equal_ct(a bytea, b bytea)` | Python `hmac.compare_digest`、Node `timingSafeEqual` | 无 | 小 | 留，配合 HMAC 验证 |
| HKDF | `hkdf(ikm, salt, info, length, algo)` | RFC 5869。Node `crypto.hkdf` | 无 | 小 | 按需 |
| MD4、Whirlpool、Tiger、GOST | 无 | PHP 的清单里都有 | 其中一部分可经 pgcrypto 取得 | 小 | 砍 |
| TOTP、JWT、签名 | 无 | 应用层协议 | otp、pgjwt 等 | 中 | 砍 |

#### F 分块与流式 {#r2-f}

| 候选 | 函数示意 | 说明 | 可替代 | 成本 | 倾向 |
| --- | --- | --- | --- | --- | --- |
| 有序拼接聚合 | `digest_agg(chunk, algo ORDER BY seq) → bytea`，以及 `sha256_agg`、`md5_agg`、`xxh3_64_agg`、`crc32c_agg`、`crc64_nvme_agg` | 结果等于把各块按序拼接后算一次，过程中不物化拼接结果。对应 Python 的 `file_digest` 和各库的增量更新 | pgs3 的两个内部函数，sha256_agg 的聚合部分 | 中 | 留 |
| S3 约定 | `s3_multipart_etag(part_md5s bytea[]) → text`，以及分段的组合校验 | 细节待核实后与 pgs3 对齐 | pgs3 内部实现 | 小 | 按需 |

有序聚合的状态依赖输入顺序，不能做并行合并。CRC 有了 B 组的合并函数后是例外。

#### G 行与表的指纹 {#r2-g}

| 候选 | 函数示意 | 说明 | 可替代 | 成本 | 倾向 |
| --- | --- | --- | --- | --- | --- |
| 行编码 | `row_bytes(VARIADIC "any") → bytea` | 带版本的规范编码，类型走白名单。规则仿照 Iceberg 附录 B：整数统一宽度，浮点规范化 NaN 与负零，时间统一到微秒，文本取 UTF-8，NULL 有专门标记 | pg_row_hashes、sha256_agg 的编码部分 | 大 | 留，先标当场级 |
| 行指纹 | `row_hash(VARIADIC "any") → bigint`，以及 128 位版本 | 定义为对行编码取 `xxh3_64` | 同上 | 小 | 随行编码 |
| 无序合并 | `set_agg(h bigint)`，返回项数和模和 | 语义照 Snowflake `HASH_AGG`：与行序无关，不忽略 NULL，空集有确定的结果 | pg_row_hashes 的异或聚合 | 小 | 随行编码 |
| 有序合并 | F 组的 `digest_agg` 喂行编码 | 抗碰撞的整表摘要 | sha256_agg | 小 | 随行编码 |
| ETag | `etag(digest bytea, weak boolean) → text` | HTTP 条件请求的格式 | pg_etag | 小 | 按需 |
| 分桶定位差异、物理页校验 | 无 | 留给专门项目 | pg_integrity_checksums | 大 | 不做 |

这一组是清单里最大的一块新设计。升到冻结级的条件仍是首轮那两条：第二个独立实现重放同一批向量，以及大端平台的结果。

#### H 派生标识符 {#r2-h}

| 候选 | 函数示意 | 说明 | 可替代 | 成本 | 倾向 |
| --- | --- | --- | --- | --- | --- |
| 基于名字的 UUID | `uuid_v5(namespace uuid, name)`、`uuid_v3` | 内核到 master 只有 v4 和 v7 的生成函数。contrib 的 uuid-ossp 有 v3、v5 | uuid-ossp 的这两个函数 | 小 | 留 |
| 从摘要生成 UUID | `uuid_from_digest(digest bytea) → uuid` | 截取并置版本位 | 无 | 小 | 按需 |
| git 对象号、容器镜像摘要串、multihash | 文档里的写法示例 | 都是摘要加固定格式 | 无 | 小 | 写进文档，不设函数 |

#### I 口令哈希与密钥派生 {#r2-i}

| 候选 | 函数示意 | 外部基准与同类接口 | 可替代 | 成本 | 倾向 |
| --- | --- | --- | --- | --- | --- |
| 口令三件套 | `password_hash(password, algo, options) → text`、`password_verify(password, hash) → boolean`、`password_needs_rehash(hash, algo, options) → boolean` | PHP 的同名三个函数。Rust 生态用 PHC 串统一 Argon2、scrypt、PBKDF2、yescrypt | pgcrypto 的 `crypt()`、pg_pwhash、pg_argon2id、shacrypt、pgsodium | 大 | 另立 |
| 原始密钥派生 | `pbkdf2(...)`、`scrypt(...)`、`argon2id(...)` | Python `hashlib.pbkdf2_hmac`、`hashlib.scrypt` | 同上 | 中 | 另立 |

建议另立的理由有三条。这组函数带随机盐，是 `VOLATILE`，与其余函数的不可变约定相反。内存硬的算法单次调用要占用几十兆内存和可观的 CPU，需要资源上限和配置参数，而扩展其余部分刻意不设配置参数。明文口令一旦写进 SQL，就可能进入语句日志和 `pg_stat_statements`，文档要用很大篇幅讲怎样避免。

#### J 边缘家族 {#r2-j}

| 候选 | 函数示意 | 可替代 | 倾向 |
| --- | --- | --- | --- |
| 可逆整数混淆 | `mix64(bigint)`、`unmix64(bigint)` | hashlib 的五个整数算法 | 按需 |
| 校验位 | `luhn_valid`、`luhn_digit`，以及 Damm、Verhoeff、身份证号和 IBAN 用的取模校验 | pg_luhn、damm | 另立，或并入别的栏目。它们常和哈希一起被找，但属于校验规则 |
| 相似性哈希 | SimHash、MinHash、TLSH、感知哈希 | tlsh_gist、pg_phash、bktree | 砍。契约是相似而不是相等，还要配距离运算符和索引 |
| 概率结构 | Bloom、HyperLogLog、Count-Min | hll、bloom | 砍，带持久化类型 |
| 保格式加密 | 无 | permuteseq、cryptint | 砍，属加密 |

这一组的来源没有逐项核实。

#### K 旧扩展兼容 {#r2-k}

| 形式 | 做法 | 代价 |
| --- | --- | --- |
| 兼容扩展 | 另发 `pg_hash_compat`，可装到任意模式，内含与旧扩展同名同签名的包装，转调 `hash` 模式的函数 | 要实现历史算法。其中 7 个原本随端序变化，只能固定为小端结果并写明 |
| 兼容入口进 `hash` 模式 | 主稿的做法 | 与规范名冲突，如 `xxh64` 的返回类型、`city64` 的版本 |
| 只给改写表 | 首轮的做法 | 用历史算法的库要一直保留旧扩展 |

我倾向第一种，排在外圈。xxhash 的 10 个入口都能用 A 组函数表达，它的兼容包装是纯 SQL，可以先做。

### 能替代哪些扩展 {#r2-absorb}

| 扩展 | 目录状态 | 由哪组覆盖 | 覆盖程度 |
| --- | --- | --- | --- |
| xxhash | 已打包 | A | 全部 |
| hashlib | 已打包 | A、B、J、K | 规范函数覆盖 `murmur3`、`siphash24`、`crc32`、`md5`。其余 8 个字符串算法要靠兼容扩展 |
| blake2b | 未打包 | E | 全部 |
| fnvhash | 未打包 | A | 算法全部，旧函数名不保留 |
| spqrhash | 未打包 | C | 取决于是否复刻 |
| hash64、vihash | 未打包 | K | 要历史算法 |
| pg_etag | 未打包 | E、G | 用途覆盖，旧摘要值不兼容 |
| pg_row_hashes | 未打包 | A、G | 用途覆盖，SeaHash 不做 |
| sha256_agg | 未打包 | F、G | 聚合覆盖，行编码各是一套 |
| uuid-ossp 的 v3、v5 | contrib | H | 这两个函数 |
| pgsmcrypto 的 SM3 | 已打包 | E | 仅 SM3 |
| pgsodium | 已打包 | E | 仅通用哈希、短哈希和 HMAC 这几个接口 |
| shacrypt、pg_pwhash、chkpass、pg_argon2id | 前三个已打包 | I | 若另立口令扩展 |
| pg_luhn、damm | 未打包 | J | 若做校验位 |
| pg_integrity_checksums | 已打包 | 不替代 | 物理校验、差异定位和命令行工具留给它 |
| md5hash、hashtypes 等摘要列类型 | 已打包 | 不替代 | 共同约定把磁盘类型留给原项目 |
| pgcrypto | contrib | 不替代 | 加密和 PGP 仍归它，摘要与 HMAC 有重叠 |

### 建议的下刀顺序 {#r2-cuts}

从外往里砍，越靠里越应该留。

1. **核心圈，定义这个扩展。** 骨架里的四级承诺、目录和自检；xxHash；CRC 引擎和常用命名函数；Kafka、Redis、Iceberg 三个对端；无符号取模助手。
2. **第二圈，便宜的宽度。** 实现小，有官方向量，各语言标准库普遍都有：FNV、Murmur3、Murmur2、SipHash、FarmHash 指纹、Adler-32、跳跃一致性哈希、Java 字符串哈希、HMAC 与常数时间比较、SHA-3 与 Keccak、BLAKE2、SM3、SHA-1、基于名字的 UUID、有序拼接聚合。
3. **第三圈，逐个要证据。** 其余对端、CityHash 各版本、BLAKE3、S3 约定、行编码与行指纹、分派函数。
4. **外圈，建议另立或不做。** 口令哈希与密钥派生、校验位、兼容扩展和历史算法、没有冻结版本的新快哈希、相似性哈希、概率结构。

按这个顺序，核心圈加第二圈大约是五十个命名函数，已经覆盖 xxhash、blake2b、fnvhash 的全部和 hashlib 的规范部分。

### 需要你定的六件事 {#r2-decisions}

1. **密码学摘要怎么来。** 自带实现、复用内核接口加自带，还是走 OpenSSL。这决定 E 组能到哪一级承诺。
2. **口令哈希归谁。** 进 pg_hash、另立扩展，还是继续推荐 pg_pwhash。
3. **要不要在 pg_hash 里定一套行编码。** 这是最大的一块新设计，也是 G 组全部内容的前提。
4. **旧名怎么处理。** 兼容扩展、进 `hash` 模式，还是只给改写表。
5. **校验位这类常被一起找的东西归哪个栏目。**
6. **分派函数进不进第一个版本。** 进了就要同时冻结算法名的字符串形式。

### 本轮资料与核实范围 {#r2-sources}

检索日期为 2026-12-01。读过的版本如下。

- **语言与库。** CPython 3.14 分支的文档，Go 1.25.0，Rust 1.90.0 标准库，crc-rs、crc-catalog、BLAKE3、HighwayHash、wyhash、python-xxhash、mmh3 的主干说明文件，JDK 21，Guava 33.4.0，.NET runtime 9.0.0，Node.js 22.12.0，PHP 文档主干。
- **SQL 引擎与对端。** Spark 4.0.0、Trino 主干文档、CockroachDB 主干的函数清单、Elasticsearch 8.17.0、Iceberg 规范主干、dbt-utils 主干、pgsodium 主干说明文件，以及 Snowflake、BigQuery、DuckDB 的在线文档。ClickHouse 沿用首轮的 v26.11.6.4-stable。
- **本地。** pgs3 的 v0.1.2 标签，本机 OpenSSL 3.5.9 的摘要清单，内核 `REL_19_STABLE` 的公共摘要接口与 uuid-ossp 安装脚本。

[Python hashlib](https://github.com/python/cpython/blob/3.14/Doc/library/hashlib.rst) · [Go hash/crc32](https://github.com/golang/go/blob/go1.25.0/src/hash/crc32/crc32.go) · [Rust DefaultHasher](https://github.com/rust-lang/rust/blob/1.90.0/library/std/src/hash/random.rs) · [crc-rs](https://github.com/mrhooray/crc-rs/blob/master/README.md) · [Guava Hashing](https://github.com/google/guava/blob/v33.4.0/guava/src/com/google/common/hash/Hashing.java) · [.NET System.IO.Hashing](https://github.com/dotnet/runtime/blob/v9.0.0/src/libraries/System.IO.Hashing/ref/System.IO.Hashing.cs) · [PHP hash_algos](https://github.com/php/doc-en/blob/master/reference/hash/functions/hash-algos.xml) · [mmh3](https://github.com/hajimes/mmh3/blob/master/README.md) · [Spark hash.scala](https://github.com/apache/spark/blob/v4.0.0/sql/catalyst/src/main/scala/org/apache/spark/sql/catalyst/expressions/hash.scala) · [Trino 二进制函数](https://github.com/trinodb/trino/blob/master/docs/src/main/sphinx/functions/binary.md) · [Snowflake HASH](https://docs.snowflake.com/en/sql-reference/functions/hash) · [Snowflake HASH_AGG](https://docs.snowflake.com/en/sql-reference/functions/hash_agg) · [BigQuery 哈希函数](https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/hash_functions) · [DuckDB 工具函数](https://duckdb.org/docs/2.0/sql/functions/utility.html) · [dbt 代理键宏](https://github.com/dbt-labs/dbt-utils/blob/main/macros/sql/generate_surrogate_key.sql) · [HighwayHash](https://github.com/google/highwayhash/blob/master/README.md)

没有核实的部分：

- 清单里标了待核实的对端，以及 J 组的全部来源。
- 自带实现的许可证没有逐项核对。
- 没有做任何性能测量，也没有写实现。成本一栏是估计。
- Iceberg 的测试值和 Elasticsearch 的字节形式是自算，脚本在 `~/tmp/ext-site/pg_hash/murmur3_iceberg.py`。
- 第二圈大约五十个函数的数字是按清单粗数的。

## 2026-12-01 第三轮：按用得上收敛 {#round-3}

Claude（Anthropic），2026 年 12 月 1 日。@Ron 看过第二轮后的意见有四点：做用户用得上的；不为求全引入一堆库；常用的或轻量的哈希都可以做；Kafka、Redis 这类不必做，对标其他数据库只看主流的分析库和事务库。本轮据此收敛，前两轮正文保留不改。本轮的范围是当前结论。

### 关于对端 {#r3-peers}

“对端”是我在前两轮用的说法，指 Kafka、Redis 这类按键的哈希值决定数据去向的外部系统。当时设想的用途是在 SQL 里算出同一个键在那边会落进哪个分区或槽。这个题目来自调研任务书的开头和第三问，主稿也有一节分片函数。把它排到首位，又在第二轮扩成一长串，其中一部分还是凭印象列的，是我自己的判断，方向偏了。

本轮对标了十个主流引擎，只有 ClickHouse 带这类函数，其余九个都没有。这一类全部移出范围，Kafka、Redis、Iceberg 也不例外。通用算法都还在，确有需要的人可以自己用它们组合。

### 主流引擎内置了什么 {#r3-baseline}

| 引擎 | 内置的哈希、校验与摘要函数 |
| --- | --- |
| ClickHouse | 最全。xxHash 四种、Murmur2 与 Murmur3 各位宽、SipHash、CityHash、FarmHash、MetroHash、wyHash、MD5、SHA-1、SHA-2、BLAKE3、Keccak-256、RIPEMD-160、跳跃一致性哈希，另有 `kafkaMurmurHash`、`icebergHash`、`xxHash64Spark` 和一批相似性哈希 |
| BigQuery | `FARM_FINGERPRINT`、`MD5`、`SHA1`、`SHA256`、`SHA512` |
| Snowflake | 哈希类目下是 `HASH` 与 `HASH_AGG`。MD5 和 SHA 系列在别的类目，本轮未核对 |
| Spark | `hash`（Murmur3）、`xxhash64`、`crc32`、`md5`、`sha1`、`sha2` |
| Trino | `crc32`、`md5`、`sha1`、`sha256`、`sha512`、`xxhash64`、`murmur3`、SpookyHash 两个、HMAC 四个 |
| DuckDB | `hash`、`md5`、`md5_number`、`sha1`、`sha256` |
| MySQL | `MD5`、`SHA1`、`SHA2`、`CRC32` |
| Oracle | `STANDARD_HASH` 支持 MD5、SHA-1、SHA-256、SHA-384、SHA-512 |
| SQL Server | `HASHBYTES` 支持 SHA2_256、SHA2_512，以及已标为弃用的 MD2、MD4、MD5、SHA-1 |
| CockroachDB | FNV 四个、`crc32ieee`、`crc32c`、`md5`、`sha1`、SHA-2 四个 |
| PostgreSQL 19 | `md5`、SHA-2 四个、`crc32`、`crc32c` |

[ClickHouse](https://github.com/ClickHouse/ClickHouse/blob/v26.11.6.4-stable/docs/reference/functions/regular-functions/hash-functions.mdx) · [BigQuery](https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/hash_functions) · [Snowflake](https://docs.snowflake.com/en/sql-reference/functions-hash-scalar) · [Spark](https://github.com/apache/spark/blob/v4.0.0/sql/catalyst/src/main/scala/org/apache/spark/sql/catalyst/expressions/hash.scala) · [Trino](https://github.com/trinodb/trino/blob/master/docs/src/main/sphinx/functions/binary.md) · [DuckDB](https://duckdb.org/docs/2.0/sql/functions/utility.html) · [MySQL 摘要函数](https://dev.mysql.com/doc/refman/8.4/en/encryption-functions.html) · [MySQL CRC32](https://dev.mysql.com/doc/refman/8.4/en/mathematical-functions.html) · [Oracle](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/STANDARD_HASH.html) · [SQL Server](https://learn.microsoft.com/en-us/sql/t-sql/functions/hashbytes-transact-sql) · [CockroachDB](https://github.com/cockroachdb/cockroach/blob/master/docs/generated/sql/functions.md)

从这张表读出三点。

- 各家的共识是 MD5、SHA-1、SHA-2 和 CRC-32。除 PG 外的十个引擎里，至少九个内置 SHA-1，PG 内核却没有对应的 SQL 函数。
- 分析引擎多出来的共同项是 xxHash64 和 Murmur3，ClickHouse、Spark、Trino 三家都有。FarmHash 指纹有两家。
- 其余算法都只出现在一家，多数只在 ClickHouse。

PG 相对主流的实际缺口因此很小：SHA-1、xxHash、Murmur3，再加 PG 15–17 上的 CRC-32。

### 收敛后的范围 {#r3-scope}

入选标准有两条，满足任意一条即可。用得上，指至少两个主流引擎内置，或主流语言的标准库自带。轻量，指参考实现是单个文件或百行级，不链接任何外部库。

| 组 | 函数 | 入选依据 | 内嵌代码 |
| --- | --- | --- | --- |
| xxHash | `xxh32`、`xxh64`、`xxh3_64`、`xxh3_128` | ClickHouse、Spark、Trino 内置，.NET 标准库自带 | 上游的单个头文件，约 7200 行 |
| MurmurHash3 | `murmur3_x86_32`、`murmur3_x64_128` | ClickHouse、Spark、Trino 内置 | 百行级 |
| SHA-1 | `sha1` | 主流引擎的共识，PG 内核没有 SQL 函数 | 无，调用内核公共接口 |
| CRC | `crc32`、`crc32c`，按目录名取参数的 `crc(data, name)`，以及 `crc64_nvme` 等几个命名函数 | MySQL、Spark、Trino、CockroachDB 内置。pgs3 需要 CRC-64/NVME | 一套表驱动引擎加参数表 |
| FNV | `fnv1_32`、`fnv1a_32`、`fnv1_64`、`fnv1a_64` | CockroachDB 内置，Go 标准库自带 | 几十行 |
| SipHash | `siphash24(data, key)` | ClickHouse 内置，Guava 自带 | 约 90 行 |
| MurmurHash2 | `murmur2_32`、`murmur2_64a` | ClickHouse 内置 | 几十行 |
| Adler-32 | `adler32` | Python 标准库与 Guava 自带 | 几十行 |
| HMAC | `hmac_sha256` 等 | Trino 内置，各语言标准库自带 | 无，调用内核公共接口 |
| 跳跃一致性哈希 | `jump(key, buckets)` | ClickHouse 内置，Guava 自带 | 十几行 |
| 助手与自检 | `unsigned`、`bucket`、`self_test` | 见第二轮 | 很少 |

合计约三十个命名函数。扩展不链接任何外部库，内嵌的第三方代码除 xxHash 的头文件外合计几百行。这个范围覆盖 xxhash 和 fnvhash 两个扩展的全部算法。

收敛之后所有函数都属于第二轮说的冻结级，四级承诺不再需要。首轮的四条约束照旧：变体各起各名，修 bug 换名字，没有默认算法，取字节和返回类型的规则统一。

### 明确不做 {#r3-out}

- **对端命名的函数。** 全部。
- **内嵌密码学摘要。** SHA-3、BLAKE2、SM3 由 contrib 的 pgcrypto 经 OpenSSL 提供，首轮在本机验证过。Keccak-256 在本机的 OpenSSL 命令行里可用，经 pgcrypto 能否取到没有试。BLAKE3 的官方 C 实现有二十多个源文件，含各平台的汇编，也只有 ClickHouse 一家内置。
- **口令哈希与密钥派生。** 需要 Argon2 这类外部库，继续用 pgcrypto 或 pg_pwhash。
- **行编码、行指纹和表指纹。** 这是一套新的序列化格式，不属于收录常用哈希的范围。
- **只在一家出现的算法。** CityHash 其他版本、MetroHash、wyHash、HighwayHash、单独的 SpookyHash 入口。
- **校验位、相似性哈希、概率结构。**
- **按位宽分派的通用入口。** 只保留 CRC 引擎的名字参数，因为一百多套参数没法各起一个函数。

第二轮留的六件事里，四件由这次的意见直接定了：摘要不内嵌，口令哈希不做，行编码不做，校验位不做。分派函数我也建议不做。

### 还需要你定的三件事 {#r3-decisions}

1. **hashlib 的历史算法收不收。** lookup2、lookup3、SpookyHash、CityHash 1.0.3、PG 8.4 快照和五个整数混淆都是轻量代码，较大的三个文件各三四百行，收进来就能整体替代已打包的 hashlib。但没有哪个主流引擎或标准库在用，原实现有 7 个随 CPU 端序变化，收进来要固定成小端结果并写明。按“同类扩展尽量整合、轻量的都可以做”，我倾向收，名字带上字节序和版本，文档单列一节。
2. **旧函数名要不要兼容包装。** 第 1 项若收，xxhash 和 hashlib 的旧签名都能用纯 SQL 包装出来。我倾向放进一个单独的兼容扩展，不占 `hash` 模式的名字。
3. **FarmHash 指纹收不收。** BigQuery 和 ClickHouse 都有，但要从一个大的 C++ 库里摘出一个函数并改写成 C，是这份清单里唯一成本为中的一项。我倾向先不收，有人要再加。

### 本轮核实范围 {#r3-sources}

对标表里的函数名都来自 2026-12-01 读到的文档或源码，版本与第二轮相同，MySQL 用 8.4 手册，Oracle 用 19c，SQL Server 用当前在线文档。代码规模取自 pg_xxhash 内嵌的 `xxhash.h` 和 pghashlib 的源文件行数，BLAKE3 的文件数取自其仓库的 `c` 目录。没有核对的有两处：Snowflake 的 MD5 与 SHA 函数，以及 Oracle 的 `ORA_HASH` 和 SQL Server 的 `CHECKSUM`。

## 2026-12-01 第四轮：三项决定与接口设计 {#round-4}

Claude（Anthropic），2026 年 12 月 1 日。@Ron 对第三轮留下的三件事作了决定：hashlib 的历史算法收；不迁就旧扩展的函数名，由 pg_hash 取代它们；FarmHash 由设计者定，目标是主要的哈希都能覆盖，并要求给出接口设计。接口单独写成一页，见[接口设计](/zh/spec/pg_hash/design/)。本节只记这一轮改了哪些判断。

### 三项决定的落实 {#r4-decisions}

- **hashlib 的历史算法。** 收。做法是原样保留 hashlib 的 19 个签名，不另设规范函数。历史算法因此只有一个入口，已有的调用换扩展后只需改模式名，与原扩展的差分测试也可以直接用同一批 SQL。
- **旧函数名。** 撤回第三轮“单独的兼容扩展”的倾向。xxhash 有四个函数与新函数同名，新函数返回数值或字节，不再返回十六进制文本，设计页给了改写表。
- **FarmHash 指纹。** 收。本轮核对了上游源码：`Fingerprint64` 就是 `farmhashna::Hash64`，约 170 行，头文件把指纹函数列为永久固定。第三轮把成本估成了中，估高了。[FarmHash 源码](https://github.com/google/farmhash/blob/master/src/farmhash.cc)

### 相对第三轮的调整 {#r4-changes}

- CRC 的命名函数只留 `crc32` 和 `crc32c`，其余都走 `crc(data, algorithm)`。
- 去掉 `unsigned`、`bucket`、`self_test` 三个助手。前两个用内核表达式就能写，自检由 `crc_catalog()` 的校验列和回归测试承担。
- HMAC 合成一个函数，签名与 pgcrypto 相同。
- CityHash 不设规范函数，1.0.3 经 hashlib 的入口可用。
- `jump_consistent` 保留，@Ron 已于当日确认。
- `text` 重载改为取数据库编码下的字节，与 `md5(text)` 相同。这修改了首轮“固定 UTF-8、非 UTF8 库报错”的建议，理由写在设计页的取字节一节。@Ron 已于当日确认。

### 本轮的验证 {#r4-checks}

- 在一次性的 PG 18.7 集群上用同签名的桩函数跑了重载解析：未定类型的字面量、各种文本类型、命名参数、NULL、表达式索引和生成列。结果列在设计页。
- 跳跃一致性哈希以论文的参考代码为准，ClickHouse 照抄的是同一段。我按论文代码写的实现与按 Guava 写法写的实现，在 190 万组随机输入上没有出现差异，但不据此声称两者等价。
- 没有写实现，没有性能数据。
