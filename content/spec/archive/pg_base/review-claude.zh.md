---
title: "pg_base 定位意见（Claude）"
linkTitle: "定位意见 · Claude"
description: "独立评审稿，尚未合入主稿。pg_base 面向在 SQL 里生成和解析对外标识的后端开发者：内核只管几种字节格式，UUID 短码、整数进制、百分号编码和数字短码散落在五个行为各异的旧扩展里。它的价值是按字节、整数、UUID 三种输入，分别给出“写出唯一、读回可验、PG 15–19 结果相同”的保证。"
weight: 20
icon: "fa-solid fa-scale-balanced"
draft: true
spec_status: archived
aliases:
  - /spec/pg_base/review-claude/
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_codec 工程规格](/zh/spec/pg_codec/)。

**首轮 · 2026-12-01 · Claude（Fable 5.2）。** 本稿只评定位和范围，[主稿](/zh/spec/archive/pg_base/)与[兼容页](/zh/spec/archive/pg_base/compatibility/)保持原样。文中“实测”指我在 PostgreSQL 18.7 和 19.0 上跑出的结果，“源码”指对应标签的代码，“建议”和“假设”是尚无实现可验的判断。函数名都是示意。

第二轮追加在[文末](#r2)，讨论改名和扩大范围，并修正了本轮的三处结论。[第三轮](#r3)记录了范围与名字的决定：扩展定名 `pg_codec`，标识生成排除。

## 首版范围 {#scope}

### 首版做 {#scope-now}

| 入口（示意名） | 首版内容 | 留在扩展里的理由 |
| --- | --- | --- |
| `base.encode` / `base.decode`，`bytea ↔ text` | `base64url`、`base32hex`、`base32`、`base58`（Bitcoin 字母表）、`percent` | 前两种是 PG 15–18 的补齐，输出与 PG 19 逐字节相同。后三种内核没有，开发分支也没有。 |
| `base.int_encode` / `base.int_decode`，`bigint ↔ text` | 基数 2–36，以及按 ASCII 升序的 62 进制 `0-9A-Za-z` | 内核只有 2、8、16 进制的输出函数。 |
| `base.uuid_encode` / `base.uuid_decode`，`uuid ↔ text` | 定宽的 `base32hex`（26 位）、`crockford32`（26 位，即 ULID 文本）、`base58` 和 `base62`（各 22 位）。解码只收规范文本。 | 内核评审没有采纳 UUID 专用函数，并认为实验性编码应先在扩展里尝试。 |
| `base.percent_encode` / `base.percent_decode`，UTF-8 文本 | `component` 和 `form` 两种模式 | 2012 年和 2019 年的两次提案都没有进内核。 |
| `base.sqids_encode` / `base.sqids_decode` | Sqids 规范算法，默认屏蔽词表随扩展冻结 | 官方移植是未打包的 Rust 扩展。 |

所有入口共用两条约定：每种格式只有一种输出文本；严格校验的定义是“重新编码后与输入逐字节相同”。

### 后续做，各有触发条件 {#scope-later}

| 能力 | 做的条件 |
| --- | --- |
| Hashids 读写：两个新名函数，原样带入 `hashids.c` 1.2.1 | PGSTY 决定不再为新的 PG 大版本构建 `pg_hashids` 之前必须就绪。或者出现既不能安装原扩展、又无法把旧码物化成表的用户。 |
| 单行、带填充的 RFC 4648 Base64（需要另起格式名） | 有负载证明 `translate(encode(x,'base64'), E'\n', '')` 的额外拷贝是瓶颈，或有人需要对入库文本做规范校验。 |
| Base58Check、Bech32、Bech32m、Ripple 字母表 | 有链上数据用户给出要解析的地址类型和查询。三者带校验和或前缀，是协议格式。 |
| Base36、Base62 的字节格式，Flickr 字母表，整数的 Base58 和 Crockford | 指出要互通的对端和它的公开向量。 |
| Base45、Z85、ASCII85、z-base-32 | 同上。 |

### 明确不做 {#scope-never}

| 能力 | 交给谁 |
| --- | --- |
| `hex`、MIME `base64`、`escape`、`uuid ↔ bytea`、`uuidv7()`、2/8/16 进制输出 | 内核。PG 15–18 没有 `uuid::bytea`，用 `uuid_send(u)` 和 `encode(b,'hex')::uuid`。 |
| `base36`、`base62` 等列类型及其运算符、索引 | 原类型扩展。新表用 `bigint` 或 `uuid` 列，对外显示时再编码。 |
| 授权、保密、签名、不可猜测的令牌 | 行级安全与应用鉴权、`pgcrypto`、`gen_random_uuid()`。 |
| 旧扩展的函数名和重载：Hashids 20 个、URL 4 个、`base58_*`、`bigbase62_encode` | [一条 SQL 改写](#rewrite)。 |
| `%uXXXX`、`uri` 模式、整串 URL 的解析和规范化 | 继续用 `url_encode`，或放在应用层。 |
| quoted-printable、Punycode 与 IDNA、basE91、格式自动探测 | 应用层或专用库。 |

## 两种方案 {#options}

**方案甲是主稿的格式目录。** 一个扩展收全五个来源，P0 有十三种字节格式，普通解码逐项对齐 PG 19.0，旧函数同名保留。

**方案乙是本稿的最小集。** 入口按输入类型分三组，首版只做内核长期没有的能力和两种补齐格式，宽容范围由扩展自己列出。

```sql
-- 甲：主稿
SELECT base.uuid_encode(id);                              -- 省略格式即 base62
SELECT base.decode('YQ==Yg', 'base64url');                -- \x6162，对齐 PG 19.0
SELECT base.decode_strict('Zg==', 'base64url');           -- \x66，带填充也算严格
SELECT base.encode('\x0001', 'base62');                   -- '01'，扩展自定的字节约定
SELECT base.id_decode_once(code, 'salt', 8);              -- 同名接管 pg_hashids

-- 乙：本稿
SELECT base.uuid_encode(id, 'base32hex');                 -- 必须写格式
SELECT base.decode('YQ==Yg', 'base64url');                -- 报错：填充之后还有数据
SELECT base.decode('Zg==', 'base64url', strict => true);  -- 报错：规范文本是 'Zg'
SELECT base.int_encode(1, 62);                            -- '1'，字节入口不提供 base62
SELECT old.id_decode_once(code, 'salt', 8);               -- 旧链接仍由 pg_hashids 或映射表读取
```

**我倾向方案乙**，理由有三条。

- 用户需求集中在对外标识。pgext 目录里 `pgx_ulid`、`pg_uuidv7`、`pg_idkit`、`pg_hashids` 分别有 502、428、424、324 个 star，`pg_base58` 和 `base62` 只有 2 个和 3 个。star 是弱证据，但方向一致。[目录](https://github.com/pgsty/pgext/blob/main/db/universe.csv)
- “对齐 PG 19.0 的宽容行为”对齐的是一个还在变动的目标。`base64` 的填充放宽已在 19 周期内收回，填充后数据的修复正在待审，见[内核现状](#core)。
- 同名接管旧函数换不来原样替换。主稿自己已经要改 `hash_decode` 的溢出行为和 `url_decode` 的非法字节处理，而固定 schema 又要求每个调用点改限定名。

**最强的反对理由是同名不同行为。** 方案乙的 `base.decode(s,'base64url')` 会拒绝同一台 PG 19.0 上 `pg_catalog.decode` 接受的输入。实测 `search_path = base, public` 时，未限定的 `encode(...)` 仍然解析到 `pg_catalog`，用户很容易在两套函数间来回切换。内核评审中有人报告过 `base32hex` 接受残缺尾组，作者的答复是有意为之。我的回应是分歧只落在报错与否：两边都接受的输入解出相同字节，编码输出逐字节相同。

第二个反对理由来自合集目标。五个旧包只要还装着，目录里的 `superseded_by` 就写不上。

**下列证据会让我改判。**

- BUG #19702 的修复最终没有回补 19.x，或者内核文档把这些宽容写成约定：普通解码改为逐项对齐内核。
- Pigsty 仓库的下载量或用户库盘点显示，有相当数量的库在用 20 个 Hashids 签名，且调用端无法改写：提供同名入口。
- PGSTY 决定从 PG 20 起冻结 `pg_hashids`：Hashids 读路径进首版。
- 有具名对端在用保留前导零的 Base36 或 Base62 字节编码，并有公开向量：加入字节入口。

## 证据范围 {#evidence}

检索和实测都在 2026-12-01 完成。

| 来源 | 范围 |
| --- | --- |
| 内核源码 | 克隆 `postgres/postgres`，`master` 位于 `cb94cb4124c`。对照 `REL_15_STABLE` 至 `REL_19_0` 的格式表、函数目录和转换目录。PG 15–17 只读了源码，没有运行。 |
| 实测环境 | PostgreSQL 18.7（Homebrew，macOS arm64）和 19.0（官方镜像，Debian 13，aarch64）。 |
| 旧扩展 | Pigsty trixie 源的 `pg_hashids` 1.3、`url_encode` 1.2.5、`base36` 1.1.1、`base62` 0.0.1、`pg_base58` 0.0.1，都装在 PG 19.0 上。 |
| 对端 | Python 3.14.8、Go 1.27.4、Node 26.13.0 的标准库。 |
| 上游计划 | CommitFest 搜索需要登录，我下载了 2024-11 至 PG20-4 共 14 期的公开列表并按标题筛选。pgsql-hackers 用 postgresql.org 的列表搜索查了 `base58`、`base62`、`base32 encode`、`percent-encoding`、`urlencode`、`to_base`。 |
| 没做的事 | Sqids 只读了规范和官方移植的源码，没有运行。pg_base 还没有实现，本稿的预期输出都未经扩展本身验证。 |

[官方 Roadmap](https://www.postgresql.org/developer/roadmap/) 只给发布节奏，没有功能清单。PG 20 计划在 2027 年 9 月发布。

## 内核现状与分工 {#core}

| 能力 | 首次发布 | 提交 | 对 pg_base 的含义 |
| --- | --- | --- | --- |
| `hex`、`base64`、`escape` | 早于 PG 15 | — | 交给内核 |
| `'0x1f'::int` 等非十进制整数输入 | 16 | [6fcda9aba83](https://github.com/postgres/postgres/commit/6fcda9aba83) | 交给内核 |
| `to_bin()`、`to_oct()` | 17 | [260a1f18dae](https://github.com/postgres/postgres/commit/260a1f18dae) | 交给内核 |
| `uuidv7()`、`uuidv4()` | 18 | [78c5e141e9c](https://github.com/postgres/postgres/commit/78c5e141e9c) | 交给内核 |
| `bytea` 与 `int2`、`int4`、`int8` 互转 | 18 | [6da469badaf](https://github.com/postgres/postgres/commit/6da469badaf) | 交给内核，它保留的是字节长度 |
| `base64url` | 19 | [e1d917182c1](https://github.com/postgres/postgres/commit/e1d917182c1) | 旧版补齐 |
| `base32hex` | 19 | [497c1170cb1](https://github.com/postgres/postgres/commit/497c1170cb1) | 旧版补齐 |
| `uuid` 与 `bytea` 互转 | 19 | [ba21f5bf8af](https://github.com/postgres/postgres/commit/ba21f5bf8af) | 交给内核 |
| `min(uuid)`、`max(uuid)`，UUIDv6 时间戳提取 | 开发分支 | [2e606d75c0b](https://github.com/postgres/postgres/commit/2e606d75c0b)、[451871b740d](https://github.com/postgres/postgres/commit/451871b740d) | 与编码无关 |

开发分支的格式表仍是 PG 19 的五项：`hex`、`base64`、`base64url`、`base32hex`、`escape`。函数目录里没有百分号编码、任意基数或 UUID 短码函数。[master 上的 encode.c](https://github.com/postgres/postgres/blob/cb94cb4124c1284092b53564894cbf372787989d/src/backend/utils/adt/encode.c)

| 状态 | 事项 |
| --- | --- |
| 已回补 PG 19 | `base64url` 的提交曾顺带放宽 `base64` 的填充检查。这被当作 bug 修掉，PG 19.0 已包含。[5f57f58179b](https://github.com/postgres/postgres/commit/5f57f58179b) |
| 待审补丁 | BUG #19702：`decode('YQ==Yg==','base64')` 返回 `\x6162`。Daniel Gustafsson 计划把 `base64` 的修复只放 master，`base64url` 部分回补 19.x。截至 2026-11-15 的最后一封邮件，补丁还没有提交。[CommitFest 7535](https://commitfest.postgresql.org/patch/7535/) · [线程](https://www.postgresql.org/message-id/flat/19702-9ed4a131fcfadb9d%40postgresql.org) |
| 邮件讨论，2025-10 至 2026-03 | `base32hex` 起初的提案是 `uuid_to_base32hex()`。评审改成“通用 `encode` 加 `uuid ↔ bytea` 转换”，理由是专用函数会越加越多，而 `decode(text, text)` 不能按返回类型重载。Jelte Fennema-Nio 认为实验性编码应先在扩展里尝试，标准化之前不给某种 UUID 文本格式特殊地位。线程提到 Crockford，没有提到 Base58 和 Base62。评审者 Chengxi Sun 报告过 `decode('0','base32hex')` 返回空串，作者答复是有意为之，提交者认为这与 `base64` 的处理一致。[线程](https://www.postgresql.org/message-id/flat/CAJ7c6TOramr1UTLcyB128LWMqita1Y7%3Darq3KHaU%3Dqikf5yKOQ%40mail.gmail.com) |
| 邮件讨论，2012 与 2019–2020 | 2012 年 Tom Lane 反对把 URL 编码放进 `encode/decode`，认为这是文本到文本的变换，且实际需求为零。2019 年的 `'uri'` 格式补丁于 2020-07-29 以 Returned with Feedback 关闭。Daniel Gustafsson 的意见是保留字符取决于 scheme 和位置，RFC 3986 与 WHATWG 互不兼容，建议改叫 percent-encoding。[2012 线程](https://www.postgresql.org/message-id/flat/20120425191452.GA12571%40isc.upenn.edu) · [2019 线程](https://www.postgresql.org/message-id/flat/CAPwPebtwJnjjt%3DeUUsmL1zZ6w3jVnA1cVjEzhBoucCYTJc9D2w%40mail.gmail.com) |
| 邮件讨论，2018 | `pg_formatbase` 的作者提议贡献任意基数的格式化代码，Craig Ringer 建议做成内核的 `to_base` 和 `from_base`。线程里没有后续补丁。[线程](https://www.postgresql.org/message-id/flat/CAPVvHdMtkMJ-7%2BX7koio9i4rsvgKww6GwEyofkSrBOJd-jhFpQ%40mail.gmail.com) |
| 没有找到 | 14 期 CommitFest 的标题里没有标准 Base32、Base58、Base62、URL 编码或任意基数的条目。pgsql-hackers 对 `base58` 和 `base62` 的搜索没有结果。 |

由此得到三类判断。值得长期保留的是 `base32`、`base58`、整数的 36 和 62 进制、UUID 定宽短码、百分号编码和 Sqids。`base64url` 与 `base32hex` 暂作旧版补齐，PG 18 的支持期到 2030-11-14，此后可以删掉。第一张表的其余各行直接交给内核。[版本支持期](https://www.postgresql.org/support/versioning/)

## 一、哪些语义共用入口 {#q1}

共用入口的判据是输入类型相同、保证相同，只有字母表或分组不同。共用扩展的理由要弱一些：共享大数换底和字母表实现，共用一套安装和验收。

| 需求 | 输入与输出 | 调用者要的保证 | 归属 |
| --- | --- | --- | --- |
| 任意字节的文本表示 | `bytea ↔ text` | 长度和每个字节都能还原，对端按同一份标准能读 | `base.encode/decode`，`hex` 和 MIME `base64` 留给内核 |
| 整数进制 | `bigint ↔ text` | 只保数值，输出最短 | `base.int_*`，2/8/16 进制的输出内核已有 |
| 定长 UUID 短码 | `uuid ↔ text` | 定宽，文本唯一，可选按字节保序 | `base.uuid_*` |
| 可逆的数字序列短码 | `bigint[] ↔ text` | 外观不连续，旧码永远可解。不保证文本唯一 | `base.sqids_*`，Hashids 留给原扩展 |
| URL 百分号编码 | 字节或 UTF-8 文本 `↔ text` | 转义一个组件，不负责整串 URL | `percent` 格式加文本便捷函数 |
| 持久化列类型 | 类型、运算符、索引 | 存储和比较语义 | 原类型扩展或原生列 |

下表是对主稿 P0 的删减建议。

| 主稿 P0 项 | 删减理由 |
| --- | --- |
| `base36`、`base62` 的字节格式 | 没有可对照的对端。RFC 4648 没有定义这两种编码。目录里的三个 Base62 来源各有约定：Adjust 是整数类型，bkircher 把 UUID 当 128 位整数输出不补位的变宽文本，主稿新定了保留前导零字节的大数写法。Base58 有 Bitcoin Core 的公开向量，所以保留。[bkircher 的实现](https://github.com/bkircher/pg_base62/blob/19f8807844d59f44a776f43752b1c23635ccc5e2/src/lib.rs) |
| `crockford32` 的字节格式 | 主稿自创。Crockford 的规范只定义数的写法。128 位时它与 ULID 一致，所以留在 UUID 入口里。[Crockford Base32](https://www.crockford.com/base32.html) |
| `base58_flickr`、`base58_ripple` | 没有独立的用户任务。Ripple 地址总是带校验和，应随 Base58Check 一起评估。Flickr 字母表小写在前，实测按字节比较时 5 万个样本有 5627 对错序。 |
| `hex`、`base64`、`escape` | 内核在所有目标版本上都有。`escape` 是 PG 自己的 bytea 文本表示，不用于交换。 |
| `uri` 模式 | 与 2019 年的补丁同病。保留字符集取决于调用者没有告诉函数的上下文。 |

百分号编码首先是字节格式。RFC 3986 §2.1 转义的是八位组，所以 `percent` 进字节入口，文本函数是它加 UTF-8 转换的薄包装。这样 Tom Lane 所说的“假转换”只出现在需要非 UTF-8 字节的少数场景。[RFC 3986 §2.1](https://www.rfc-editor.org/rfc/rfc3986#section-2.1)

建议文本入口只支持 UTF-8 数据库，换取 `IMMUTABLE`。主稿为了支持其他编码把它标成了 `STABLE`，表达式索引和生成列因此用不了。

## 二、字节、整数与 UUID {#q2}

同一个“数值一”有三种正确写法。下表第二列是 PG 19.0 上 `pg_base58` 的实际输出。

| 输入 | 经字节入口 | 调用者想要的 | 该走的入口 |
| --- | --- | --- | --- |
| `'\x0001'::bytea` | `12`，两个字节都能还原 | 同左 | 字节 |
| `1::bigint`，先转成 8 字节 | `11111112` | `2`，只表示数值 | 整数 |
| UUID `…0001`，16 字节 | `1111111111111112`，16 位。其他 UUID 最长 22 位 | 固定 22 位 | UUID |

**入口没有办法知道调用者关心什么，只有 SQL 类型能告诉它。** `bytea` 表示长度有意义，`bigint` 表示只有数值有意义，`uuid` 表示定宽 128 位。反方向同样丢信息：`'\x0001'::bytea::bigint` 得 1，长度没了。

| 候选 API | 实测 | 结论 |
| --- | --- | --- |
| 单入口，一律先转 `bytea` | 上表后两行得到的都不是调用者想要的。 | 否 |
| 同名按类型重载，`base.encode` 分别接受 `bytea`、`bigint`、`uuid` | `base.encode('1','base62')` 报 `42725`。解码侧创建第二个 `decode(text, text)` 报 `42723`，仍然需要三个名字。 | 否 |
| 三组名字，类型写在名字里 | 没有歧义，编解码对称。 | 采用 |

内核的 base32hex 线程在解码侧得出了同样的结论。主稿的三组划分是对的，我只建议把 `encode_int` 与 `uuid_encode` 统一成类型在前。

整数入口另有两点建议。基数改用数字参数，因为主稿的 `encode_int(32,'base32')` 得 `10`，而 `encode(…,'base32')` 是 RFC 4648 的 `A–Z2–7`，同一个名字在两个入口指两套字母表。负数写前置负号，这与内核的 `to_hex(-1) = 'ffffffff'` 不同，文档要写明。

### UUID 排序依赖什么 {#uuid-order}

排序承诺要同时满足三个条件：定宽，字母表按字节值严格升序，比较按字节进行。第三条指 `COLLATE "C"`、PG 17 起的 `pg_c_utf8`、PG 18 起的 `pg_unicode_fast`，或默认排序规则是其中之一的数据库。

实测 PG 19.0，5 万个 UUIDv7 样本，每 16 个共用一个毫秒。下表统计按 `uuid` 排序后短码不递增的相邻对。`base32hex` 来自内核，其余格式用临时 PL/pgSQL 函数生成。

| 格式 | `C`、`pg_c_utf8`、`pg_unicode_fast` | `en_US.utf8`（libc） | en-US ICU | 捷克语 ICU | 丹麦语 ICU | 匈牙利语 ICU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 标准 UUID 文本 | 0 | 0 | 0 | 0 | 253 | 0 |
| `base32hex` | 0 | 0 | 0 | 36 | 1 | 1 |
| `crockford32` | 0 | 0 | 0 | 39 | 52 | 21 |
| `base36` | 0 | 0 | 0 | 49 | 79 | 139 |
| `base62` | 0 | 3870 | 3870 | 3975 | 3907 | 3999 |
| `base58`（Bitcoin 表） | 0 | 4439 | 4439 | 4530 | 4482 | 4547 |
| `base58_flickr` | 5627 | 4456 | 4456 | 4556 | 4492 | 4578 |
| `base64url` | 7309 | 13164 | 14167 | 14420 | 14214 | 14228 |

- 大小写混排的 `base62` 和 `base58` 在最常见的 `en_US.utf8` 默认库里就错序，因为自然语言规则把 `a` 排在 `B` 前面。
- 单一大小写的格式也不安全。捷克语把 `CH` 当作排在 `H` 之后的一个字母，丹麦语把 `aa` 排到 `z` 之后。标准十六进制 UUID 文本在丹麦语规则下同样错序。
- Tom Lane 在 2026-03-25 的构建农场失败里发现了同一个 `cs_CZ` 现象，一度提出是否回退 `base32hex`。结局是测试加上 `COLLATE "C"`，手册改成“按字节比较保序”。[e752a2ccc98](https://github.com/postgres/postgres/commit/e752a2ccc98)

我的建议有三条。

- 排序由 `uuid` 列承担，短码只在出入口转换。
- 不得不存文本时，把列声明为 `text COLLATE "C"`。
- `uuid_encode` 不设默认格式。主稿的默认值 `base62` 恰好是在默认库里最容易错序的一种。

复现 `base32hex` 一行的查询如下，三列依次得 0、0、36。

```sql
WITH s AS (
  SELECT (lpad(to_hex(1700000000000 + i / 16), 12, '0') || '7' || substr(md5(i::text), 1, 3)
          || '8' || substr(md5(i::text), 4, 15))::uuid AS u
  FROM generate_series(0, 49999) AS g(i)
), p AS (
  SELECT rtrim(encode(u::bytea, 'base32hex'), '=') AS code,
         lag(rtrim(encode(u::bytea, 'base32hex'), '=')) OVER (ORDER BY u) AS prev
  FROM s
)
SELECT count(*) FILTER (WHERE prev >= code COLLATE "C")        AS c,
       count(*) FILTER (WHERE prev >= code COLLATE "en_US")    AS en_us,
       count(*) FILTER (WHERE prev >= code COLLATE "cs-x-icu") AS czech
FROM p;
```

Crockford 的 26 位定宽写法有现成的对端。ULID 规范的最大值是 `7ZZZZZZZZZZZZZZZZZZZZZZZZZ`。TypeID 的后缀是同一写法的小写形式，并要求拒绝首位大于 `7` 的输入。[ULID 规范](https://github.com/ulid/spec) · [TypeID 规范](https://github.com/jetify-com/typeid/tree/main/spec)

## 三、宽容读取、严格验证、规范产出 {#q3}

| 角色 | 适合谁 | 依据 |
| --- | --- | --- |
| 规范产出 | 所有编码调用。一个值只有一种文本。补齐格式的输出与 PG 19 逐字节相同，未限定调用落到内核或将来改用内核时文本都不变。 | 实测未限定的 `encode` 解析到 `pg_catalog`。 |
| 宽容读取 | 导入他人产生的数据的人。对端的规范写法本来就不一致。 | Python 的 `urlsafe_b64encode(b'f')` 输出 `Zg==`，PG 19 和 Node 输出 `Zg`。TOTP 的密钥 URI 约定省略 Base32 填充。[Key URI 格式](https://github.com/google/google-authenticator/wiki/Key-Uri-Format) |
| 严格验证 | 把编码文本本身当作身份的人，例如给文本列写 `CHECK` 或唯一约束的人，以及校验 JWT 片段的人。 | 被忽略的字符、大小写和非零尾位都能用来绕过字符串相等比较。[RFC 4648 §12](https://www.rfc-editor.org/rfc/rfc4648#section-12) |

### 两种设计结果不同的输入 {#q3-diff}

| 输入与格式 | 主稿 | 本稿 | 判据 |
| --- | --- | --- | --- |
| `YQ==Yg`，`base64url`，普通解码 | `\x6162`，PG 19.0 实测如此 | 报错 | 四种实现给出四种结果：PG 得 `ab`，Node 得 `a`，Python 对补齐后的 `YQ==Yg==` 得 `a\x06\x20`，Go 报错。内核线程认定是 bug。 |
| `+/8`，`base64url`，普通解码 | `\xfbff`，PG 19.0 实测如此 | 报错 | RFC 4648 §3.3 要求拒绝字母表外的字符。Go 报错，Python 和 Node 接受。 |
| `2`，`base32hex`，普通解码 | 空字节串，PG 19.0 实测如此 | 报错 | 输入的 5 位被丢弃且不报错。Python 的 `b32hexdecode` 报错。内核评审中作者答复是有意为之。 |
| `Zg==`，`base64url`，严格解码 | 接受 | 报错，规范文本是 `Zg` | RFC 7515 §2 要求省略全部 `=`。Go 的 `RawURLEncoding` 报错。PG 19 的编码器输出 `Zg`。 |

第三行是真正的分歧。内核认为可以接受，我认为解码不应在不报错的情况下丢弃输入。[RFC 4648 §3](https://www.rfc-editor.org/rfc/rfc4648#section-3) · [RFC 7515 §2](https://www.rfc-editor.org/rfc/rfc7515#section-2)

两稿一致的部分同样有实测支持。

| 输入 | 一致的处理 | 实测 |
| --- | --- | --- |
| 非零尾位 `Zh==` | 普通解码接受，严格解码拒绝。 | PG 18.7、PG 19.0、Python、Node 和 Go 的默认模式都得到 `\x66`，只有 Go 的 `Strict()` 拒绝。RFC 4648 §3.5 把是否拒绝留给解码器。 |
| `a+b%2Bc` | 分 `component` 和 `form` 两种模式。`+` 是模式问题，与宽严无关。 | Python 的 `unquote` 与 `unquote_plus`、Go 的 `PathUnescape` 与 `QueryUnescape`、JS 的 `decodeURIComponent` 与 `URLSearchParams` 都分别得到 `a+b+c` 和 `a b+c`。 |
| `%FF` 解成文本 | 报错。 | 旧 `url_decode('%FF')` 返回一个字节为 `\xff` 的 `text`，在 UTF-8 库里是非法文本。`url_decode('a%00b')` 截断成 `a`。这类行为不值得兼容。 |

### 三条设计建议 {#q3-advice}

1. 宽容范围由扩展列出，不随内核走。只容忍不丢信息的写法差异：ASCII 空白、填充的有无、单一大小写字母表的大小写、非零尾位。其余一律报错，包括别的字母表的字符、填充后的数据和凑不成字节的尾组。
2. 与内核的一致性只承诺两件事：编码输出逐字节相同；规范文本和上述宽容项解出相同字节。
3. 严格的定义只有一条，`encode(decode(s)) = s`。主稿的严格模式对 `base64url` 和 `base32` 同时接受有填充和无填充两种写法，仍然是两个文本对一个值。往返恒等不需要逐格式的规则表，也能直接写成性质测试。

严格校验建议同时提供布尔谓词。SQL 里一行报错会中止整条语句，`CHECK` 约束和脏数据排查都需要不抛错的形式。

往返恒等的定义也说明首版为什么不碰 `base64`。内核的 `base64` 是 RFC 2045 的 MIME 格式，实测 58 字节的输入在第 77 个字符处有换行。RFC 4648 §3.1 要求编码器不加换行，JSON 接口用的是这种单行格式。两者是同一字母表下的两种格式，规范文本不同，所以单行格式需要另起名字。

## 四、Hashids 与 Sqids 的已发链接 {#q4}

### 读旧 Hashids 链接需要什么 {#q4-hashids}

需要盐、字母表，以及发码时是否设置了最短长度。下面是 `pg_hashids` 1.3 在 PG 19.0 上的实测。

```sql
SELECT old.id_encode(1001, 's3cret', 12);                  -- jPkN2dBPQgDx
SELECT old.id_decode('jPkN2dBPQgDx', 's3cret', 12);        -- {1001}
SELECT old.id_decode('jPkN2dBPQgDx', 's3cret');            -- {68246}，漏了最短长度
SELECT old.id_decode('jPkN2dBPQgDx', 'wrong');             -- {20151217359288100}，盐不对
SELECT old.id_decode('dBP', 's3cret', 12);                 -- {1001}，另一个文本解出同一编号
SELECT old.hash_decode(old.id_encode(3000000000), '', 0);  -- -1294967296，int4 回绕
SELECT old.id_decode('');                                  -- {0}
```

- 参数不对时它不报错，返回一个看上去正常的错误编号。扩展调用的是不做校验的 `hashids_decode`，库里另有 `hashids_decode_safe`。[pg_hashids.c](https://github.com/iCyberon/pg_hashids/blob/cd0e1b31d52b394a0df64079406a14a4f7387cd6/pg_hashids.c)
- 可靠的读法是解码后按原配置重新编码，再与输入比较。实测这能同时挡住错盐和非规范短码。
- 算法版本也是参数。上游仓库只有 `v1.1`、`v1.2`、`v1.2.1` 三个标签，“1.3”是 control 文件的 `default_version`，引用时应按提交 `cd0e1b31` 固定。

### Sqids 的长期承诺 {#q4-sqids}

解码 Sqids 只需要字母表。规范的 `decode()` 不读最短长度和屏蔽词表，也不检查输入是否规范，被屏蔽的旧码因此仍然可解。[规范说明](https://github.com/sqids/sqids-spec/blob/49b8ad8ea0725ee79c374ceb098cf100b52b0ec5/README.md)

长期承诺落在编码一侧。同一组数字的输出取决于字母表、最短长度和词表。FAQ 说明默认词表更新后重新编码可能得到不同的 ID，并建议显式传入词表以保持稳定。[Sqids FAQ](https://sqids.org/faq#future-blocklist)

- 我同意主稿冻结默认词表的做法。一个 `IMMUTABLE` 函数如果随扩展升级改变输出，表达式索引和生成列会与新值不一致。
- 建议 `sqids_decode` 只接受字母表。主稿和官方移植都让它接收最短长度和词表，调用者容易误以为这些参数参与了校验。

### 三条迁移路径 {#q4-paths}

| 做法 | 适用情形 | 需要永久保存的东西 |
| --- | --- | --- |
| 保留旧读路径，继续装 `pg_hashids` | 默认选择。新链接改发 Sqids，用路由前缀或长度区分两种码。 | 原扩展，加上盐、字母表和最短长度 |
| 把旧码物化成表 | 旧编号可以从自己的表里枚举 | 一张带唯一索引的映射表 |
| 全量换码 | 所有存放链接的地方都在自己手里 | 新旧对照，直到旧链接失效 |

第二条是我推荐的显式改写。它把对算法的依赖换成对数据的依赖，之后可以卸载原扩展。

```sql
CREATE TABLE legacy_link AS
SELECT id, public.id_encode(id, 's3cret', 12) AS code FROM item;
CREATE UNIQUE INDEX ON legacy_link (code COLLATE "C");
```

### 兼容收益 {#q4-benefit}

在 pg_base 里重新实现 Hashids 不给用户任何新能力。`pg_hashids` 1.3 在 PG 15–19 都有包，实测能装在 19.0 上，Supabase 也把它列为受支持的扩展。[Supabase 文档](https://supabase.com/docs/guides/database/extensions/pg_hashids)

风险却是具体的：任何一位的偏差都会让旧链接悄悄指向另一个对象。同名接管 20 个签名还要逐项裁决是否保留 int4 回绕、负数按无符号处理、空串解为 `{0}`。

收益要等原扩展不再可用时才出现，所以我把它放在“后续”。那时应原样带入 MIT 许可的 `hashids.c`，不要重写。

### 与授权、保密的边界 {#q4-boundary}

- 短码是可逆的显示格式。默认配置下任何人都能解码和枚举，实测 1000、1001、1002 依次是 `gN3`、`jNl`、`kNE`。Sqids 官方说明它不适合敏感数据和用户编号。[pg_sqids 说明](https://github.com/sqids/sqids-postgresql/blob/709167f4c3c97f7af096a94c854e8e5071ddeaf5/README.md)
- 盐和自定义字母表不是密钥。Sqids 因此删掉了盐。2023 年的一篇分析用不到 100 组选定的编号和短码恢复了 Hashids 的盐。[Sqids FAQ](https://sqids.org/faq#salt) · [对 Hashids 的实际攻击](https://www.sjoerdlangkemper.nl/2023/11/25/hashids-expose-salt-value/)
- 解出的编号是不可信输入。访问控制在解码之后，由行级安全或应用判断。需要不可猜测时用随机值，例如 `gen_random_uuid()`。需要保密时用加密。

### 旧调用的改写 {#rewrite}

| 旧调用 | 改写 | 行为差异 |
| --- | --- | --- |
| `base58_encode(b)`、`base58_decode(s)` | `base.encode(b,'base58')`、`base.decode(s,'base58')` | 有效输入相同。旧函数实测标为 `VOLATILE`、并行不安全。 |
| `bigbase62_encode(n)` | `base.int_encode(n, 62)` | 旧函数对 −1 返回 NULL，对 −62 返回 `0`。 |
| `n::base36::text`、`s::base36::int` | `base.int_encode(n, 36)`、`base.int_decode(s, 36)` | 无。类型列本身仍需原扩展。 |
| `url_encode(s)` | `base.percent_encode(s)` | UTF-8 库下相同。旧函数实测把 `猫 /+~` 写成 `%E7%8C%AB%20%2F%2B~`。 |
| `url_decode(s)` | `base.percent_decode(s)` | 旧函数拒绝裸 `+`，新函数当作字面量。`%uXXXX` 不再接受。`%FF`、`%00` 改为报错。 |
| `uri_encode`、`uri_decode` | 无对应，继续用原扩展 | — |
| `id_encode`、`id_decode` | 继续用 `pg_hashids`，或物化映射表 | — |
| `sqids_encode(1, 2, 3)`（pg_sqids） | `base.sqids_encode(ARRAY[1,2,3])` | 配置改为命名参数。 |

类型列不在改写范围内。实测 `base36` 1.1.1 带 2 个类型、8 个转换、12 个运算符和 4 个算子类，`base62` 0.0.1 带 3 个类型、12 个转换、18 个运算符和 6 个算子类。它们按数值比较，`'z'::base36 < '10'::base36` 为真，同样的文本比较为假。

## 对主稿的逐项意见 {#draft}

| 主稿条目 | 意见 | 依据 |
| --- | --- | --- |
| P0 的十三种字节格式 | 减到五种 | [问题一](#q1) |
| “普通解码对齐 PG 19.0 的接受范围” | 改为扩展自己列出宽容项 | BUG #19702 待审，5f57f58179b 已回补 |
| `decode_strict` 的逐格式规则 | 改为往返恒等，并提供布尔谓词 | [问题三](#q3-advice) |
| `encode_int(n,'base32')` | 基数改用数字参数 | 与字节入口的 `base32` 同名异义 |
| `uuid_encode` 默认 `base62` | 不设默认 | `en_US.utf8` 下 5 万个样本有 3870 对错序 |
| UUID 的 `hex`、`base36`、`base64url`、Flickr、Ripple 格式 | 删去 | `hex` 是 `replace(u::text,'-','')`。`base64url` 走字节入口。其余没有对端。 |
| 三种 URL 模式和四个旧名 | 保留 `component` 和 `form`，去掉 `uri` 和旧名 | 2020 年内核评审意见，[改写表](#rewrite) |
| Hashids 的 20 个签名 | 首版不做 | [问题四](#q4-benefit) |
| `sqids_decode` 的 `min_length`、`blocklist` 参数 | 删去 | 规范的解码不读这两项 |
| `base.formats()` | 首版可以不要 | 五种格式用一张文档表就能说清 |

另有两处事实需要核对。

- pgext 目录把 `pg_base58` 的 DEB 和 RPM 标为 PG 15–18。Pigsty trixie 源里实际有 `postgresql-19-pg-base58` 0.0.1-6PGSTY，我装在了 19.0 上。兼容页引用的 bookworm 包也存在。目录的这一行需要更新。
- 兼容页把 `pg_hashids` 1.3 的包内库记为 1.2.1，这是对的。需要补充的是上游没有 `v1.3` 标签，引用时只能按提交固定。

## 待验证的假设 {#open}

| 假设 | 最小试验 |
| --- | --- |
| 补齐格式的编码输出可以与 PG 19 逐字节相同 | 在 PG 19 上对固定种子的随机 `bytea` 比较 `base.encode` 与 `pg_catalog.encode`，长度覆盖 0 到 200 字节。 |
| 扩展自列的宽容项不会挡住真实数据 | 收集三份真实样本：JWT 片段、TOTP 密钥、对端导出的 Base64URL。统计普通解码的拒绝率，应为 0。 |
| 文本入口只支持 UTF-8 库不会挡住真实用户 | 盘点 Pigsty 用户库的 `server_encoding` 分布。 |
| 物化映射表能覆盖 Hashids 用户 | 找两个在用 `pg_hashids` 的库，确认旧码都是可枚举的单值或固定结构的多值。 |
| 首版范围覆盖了真实需求 | 按旧包统计 Pigsty 仓库下载量，并盘点用户库里调用的是函数还是类型列。 |
| BUG #19702 的修复按线程所说落地 | 修复提交后，在最新的 19.x 上重跑[问题三](#q3-diff)的前两行输入。 |

## 第二轮：改名与扩大范围 {#r2}

**第二轮 · 2026-12-01 · Claude（Fable 5.2）。** 回应 Ron 的两点意见：`pg_base` 这个名字不好，范围应当按全家桶铺开再砍。本节是待砍的全量目录，不是承诺。它修正了首轮的三处结论，列在[本节末尾](#r2-cut)。

本轮新增的核实如下。Python 3.14.8、Go 1.27.4、Node 26.13.0 的接口在本机查看并运行。Elixir、Guava、Apache Commons Codec、Rust 的 `data-encoding` 与 `base64`、multibase、ClickHouse、Trino、DuckDB、Snowflake、MySQL 读的是官方文档。ULID、TypeID、KSUID、XID 读了规范。内核现状在 PG 18.7 上实测。其余标识格式的细节没有逐项核对，票面一律是“待证”。

### 我对放宽范围的看法 {#r2-view}

我同意先铺开。首轮的最小集是按“首版”给的，不该当成总目录的边界。

要提醒的是成本结构。全家桶的成本不在格式数量。位分组和大数换底各写一个引擎，多一种格式只是多一张字母表和一组向量。贵的是下面四类。

| 贵在哪 | 例子 | 处理 |
| --- | --- | --- |
| 有状态，或依赖时钟和随机源 | Snowflake、ULID 的单调生成、NanoID | 从本扩展拆出去 |
| 要进存储 | `base36`、`ulid`、`uri` 列类型 | 留给原扩展 |
| 要追旧行为 | Hashids 的 20 个签名、`url_decode` 的非法文本 | 只保算法和数据，不保签名 |
| 没有外部对端 | 自创的字节约定 | 先找到对端再做 |

所以我建议按性质砍，不按冷热砍。

### 名字 {#r2-name}

**建议改叫 `pg_codec`，schema 用 `codec`。**

| 候选 | 字母数 | 贴合度 | 冲突检查 | 顾虑 |
| --- | ---: | --- | --- | --- |
| `codec` | 5 | 编码加解码，范围放广后仍然成立。Apache Commons Codec 用同一个词装下了 binary 和 net 两族。 | 没有同名扩展，不是 PG 关键字。名字里带 codec 的只有 `pgcodec7` 和 `pgx_basex_codec`，分别是 2 个和 0 个 star。 | 压缩算法也叫 codec，与 pg_zlib 相邻。Python 的 `codecs` 指字符集。 |
| `base` | 4 | Elixir 标准库叫 `Base`，Guava 叫 `BaseEncoding`。只适合“进制”这个窄范围。 | 没有同名扩展。 | 装不下 URL、短码和字符集。作为 schema 名太泛。 |
| `radix` | 5 | 进制与字母表。 | 没有。 | 比 `base` 更窄。 |
| `encode` | 6 | 直白。 | 没有同名扩展，但与内核函数同名。 | `encode.encode()`、`encode.decode()` 读起来别扭。 |
| `enc` | 3 | 最短。 | 没有。 | 通常被读成 encryption。目录里的 `encsearch` 和 `column_encrypt` 都是加密扩展。 |
| `encoding` | 8 | — | 是 PG 的非保留关键字。 | 超出长度偏好。在 PG 里专指字符集。 |
| `basex` | 5 | 取自 base-x 库。 | `pgx_basex_codec` 已经用了。 | 与 XML 数据库 BaseX 同名。 |
| `armor` | 5 | 二进制转文本的旧称。 | `pgcrypto` 已有 `armor()` 和 `dearmor()`。 | 专指 PGP。 |
| `endec`、`coder` | 5 | 同义词。 | 没有。 | 不如 `codec` 通用。 |

- 冲突检查的范围是 pgext 目录 2818 行的扩展名、包名和 schema，PGXN 的扩展与发行包接口，GitHub 仓库名搜索，以及内核的 `kwlist.h`。
- 与 pg_zlib 的分界可以用一句话写进文档：pg_zlib 改变长度，pg_codec 只换表示。
- 如果标识生成拆成独立扩展，`pg_uid` 和 `idgen` 在目录里都没有被占用。

### 他山之石 {#r2-lessons}

| 借鉴点 | 出处 | 落到 SQL |
| --- | --- | --- |
| 格式是字母表加修饰项 | Guava 的 `base64Url().omitPadding().withSeparator("\n", 76)`。Go 的 `NewEncoding(alphabet).WithPadding(…)`。Rust `data-encoding` 的 `Specification` 有 `symbols`、`padding`、`wrap`、`ignore`、`translate`、`check_trailing_bits`、`bit_order` 七个字段。Snowflake 的 `BASE64_ENCODE(input, max_line_length, alphabet)`。 | 格式名加命名参数 `pad`、`wrap`、`upper`、`sep`、`alphabet`。单行 Base64 就是 `wrap => 0`。 |
| 宽严是显式选项 | Go 的 `.Strict()`。JS 新标准的 `lastChunkHandling` 取 `loose` 或 `strict`。Rust `base64` 的填充模式分 `Indifferent`、`RequireCanonical`、`RequireNone`。Python 的 `validate`、`casefold`、`map01`。 | `strict => true`，宽容项成文列出。 |
| 一个解码有三种调用形态 | Elixir 的 `decode64`、`decode64!`、`valid64?`。ClickHouse 的 `tryBase58Decode`。Snowflake 的 `TRY_BASE64_DECODE_BINARY`。Guava 的 `canDecode`。内核的 `pg_input_is_valid`。 | `decode` 报错，`try_decode` 返回 NULL，`is_valid` 返回布尔值。 |
| 数据库引擎多是一种格式一个函数名 | ClickHouse 的 `base58Encode`，Trino 的 `to_base64url`，DuckDB 的 `to_base64`。 | 我仍建议沿用内核的 `encode(data, format)`。格式多、形态有三种时，逐格式命名会让函数表膨胀。 |
| 字节序和符号是参数 | Python 的 `int.to_bytes(length, byteorder, signed=…)` 和 `UUID.bytes_le`。Go 的 `binary.BigEndian`、`Uvarint`。Trino 的 `to_big_endian_64`、`to_ieee754_64`。MySQL 的 `UUID_TO_BIN(u, swap_flag)`。 | 整数与字节互转带 `endian`、`signed`、`width`。UUID 与字节互转带 `layout`。 |
| 文本解码有错误策略 | Python 的 `errors` 取 `strict`、`replace`、`ignore`、`backslashreplace`。JS 的 `TextDecoder` 有 `fatal`。Trino 的 `from_utf8(binary, replace)`。 | `text_decode(bytes, charset, on_error => …)`。 |
| URL 编码按用途分，并配查询串的构造与解析 | Python 的 `quote(safe=…)`、`quote_plus`、`urlencode`、`parse_qsl`。Go 的 `PathEscape`、`QueryEscape`。ClickHouse 的 `encodeURLComponent`、`encodeURLFormComponent`。 | `component` 和 `form` 两种模式加 `safe` 参数，另配 `query_encode` 和 `query_decode`。 |
| 全家桶有先例，边界也有先例 | Apache Commons Codec 分 `binary`、`net`、`language`、`digest` 四个包。ClickHouse 内置 Base32/58/64、Bech32、Sqids、Punycode、IDNA、quoted-printable、HTML 和 XML 转义。 | 我们收 binary 和 net 两族，再加标识和文本。语音编码归内核的 `fuzzystrmatch`，摘要归 pg_hash。 |

JS 新标准值得单独说。Node 26 实测 `Uint8Array.fromBase64` 的默认宽容模式接受缺填充和非零尾位，忽略空白，拒绝填充后的数据、别的字母表的字符和残缺尾组。这与首轮列出的宽容项逐条相同。[MDN](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Uint8Array/fromBase64)

来源：[Guava](https://guava.dev/releases/snapshot-jre/api/docs/com/google/common/io/BaseEncoding.html) · [data-encoding](https://docs.rs/data-encoding/latest/data_encoding/struct.Specification.html) · [Rust base64](https://docs.rs/base64/latest/base64/engine/enum.DecodePaddingMode.html) · [Elixir Base](https://elixir.hexdocs.pm/Base.html) · [Commons Codec](https://commons.apache.org/proper/commons-codec/apidocs/index.html) · [multibase](https://github.com/multiformats/multibase/blob/master/multibase.csv) · [ClickHouse 编码函数](https://clickhouse.com/docs/sql-reference/functions/encoding-functions) · [ClickHouse 字符串函数](https://clickhouse.com/docs/sql-reference/functions/string-functions) · [Trino 二进制函数](https://trino.io/docs/current/functions/binary.html) · [Trino 字符串函数](https://trino.io/docs/current/functions/string.html) · [DuckDB](https://duckdb.org/docs/2.0/sql/functions/text.html) · [Snowflake](https://docs.snowflake.com/en/sql-reference/functions/base64_encode) · [MySQL](https://dev.mysql.com/doc/refman/8.4/en/miscellaneous-functions.html)

### 统一骨架 {#r2-api}

下面的 SQL 只示意入口形态。

```sql
-- 字节与文本：格式名加修饰项，三种调用形态
SELECT codec.encode(data, 'base64', wrap => 0);                  -- 单行 Base64
SELECT codec.encode(data, 'hex', upper => true, sep => ':');      -- DE:AD:BE:EF
SELECT codec.encode(data, 'base58', alphabet => 'flickr');        -- 预置字母表或自定义串
SELECT codec.decode(s, 'base64url', strict => true);              -- 只收规范文本
SELECT codec.try_decode(s, 'base32');                             -- 非法输入得 NULL
SELECT codec.is_valid(s, 'base64url', strict => true);            -- 给 CHECK 约束用

-- 整数与字节
SELECT codec.int_encode(n, 36, min_length => 8);                  -- 定宽补零
SELECT codec.int_from_bytes(b, endian => 'little', signed => false);

-- UUID 与 128 位标识
SELECT codec.uuid_encode(id, 'crockford32');                      -- ULID 文本
SELECT codec.uuid_from_bytes(b, layout => 'guid');                -- SQL Server 的混合字节序

-- URL
SELECT codec.url_encode(s, 'form');
SELECT * FROM codec.query_decode('a=1&b=x+y');                    -- (key, value, ord)

-- 文本
SELECT codec.text_decode(b, 'UTF8', on_error => 'replace');       -- 脏字节换成 U+FFFD
```

- 两个引擎加预置表。位分组引擎覆盖基数 2、4、8、16、32、64，大数引擎覆盖 36、58、62 和任意字母表。Base45 和 Base85 族是定长分块，单独实现。
- 与内核同名的格式，省略修饰项时输出与内核逐字节相同。
- 规范文本按“格式加修饰项”定义，严格仍然是往返恒等。
- 所有入口都是纯函数。
- 函数名用 `url_encode` 还是 `percent_encode`，留给统稿。同一个名字在各家含义不同：ClickHouse 的 `url_encode` 是表单规则，空格写成 `+`；旧扩展 `url_encode` 是组件规则，空格写成 `%20`。[ClickHouse URL 函数](https://clickhouse.com/docs/sql-reference/functions/url-functions)

### 全量目录 {#r2-catalog}

票面有五种。“首批”进第一个版本。“二批”有规范和向量，成本低，排在首批之后。“待证”要先拿到需求或对端。“另立”值得做，但不该放进这个扩展。“不做”交给内核或原扩展。

#### A. 字节转文本，位分组 {#r2-a}

| 能力 | 参照 | 可吸收 | 票 |
| --- | --- | --- | --- |
| `hex` 及其修饰：大写、分隔符、每 n 字节分组 | Python 的 `bytes.hex(sep, n)` | — | 首批 |
| `base64`、`base64url` 及其修饰：填充有无、换行宽度 | RFC 4648、RFC 2045，Guava，Snowflake | `wbase64`、`b64enc` | 首批 |
| `base32`、`base32hex` 及其修饰：小写、无填充 | RFC 4648。multibase 的 `base32` 就是小写无填充。 | `launchql-base32`、`pgpm-base32` | 首批 |
| z-base-32、Geohash 字母表、Bech32 字符集 | multibase 的 `base32z` | — | 二批，靠自定义字母表覆盖 |
| 自定义 2ᵏ 字母表 | Go 的 `NewEncoding`，`data-encoding` | `pgcodec7` | 二批 |
| 带偏移和 ASCII 列的十六进制转储 | Go 的 `hex.Dump` | — | 二批 |
| `base2`、`base8` 的字节写法 | multibase | — | 待证 |

#### B. 字节转文本，大数与分块 {#r2-b}

| 能力 | 参照 | 可吸收 | 票 |
| --- | --- | --- | --- |
| `base58`：预置 Bitcoin 字母表，Flickr 和 Ripple 走字母表参数 | Bitcoin Core 向量 | `pg_base58` | 首批 |
| Base58Check、Bech32、Bech32m | BIP 173、BIP 350。ClickHouse 的 `bech32Encode(hrp, data, …)`。 | `pg_bech32`、`pg_bitcoin_address` | 二批 |
| `base36`、`base62` 的字节写法 | multibase 有 `base36`，状态是 draft。Base62 没有标准。 | `pgx_basex_codec` | 二批，文档写明沿用保留前导零的约定 |
| `base45` | RFC 9285 | — | 二批 |
| Base85 族：Ascii85、Z85、Git 用的 b85 | Python 的 `a85encode(adobe=…, wrapcol=…)`、`b85encode`、`z85encode` | — | 二批 |
| multibase 自描述前缀 | multibase 注册表 | — | 待证 |
| basE91、proquint、BIP-39 助记词、表情符号编码 | 各自项目 | `emoji` | 待证 |
| uuencode、xxencode、yEnc、BinHex | — | — | 不做 |

#### C. 整数 {#r2-c}

| 能力 | 参照 | 可吸收 | 票 |
| --- | --- | --- | --- |
| 基数 2–36 与 62，`min_length` 补零，自定义字母表 | Trino 的 `to_base` 和 `from_base`，DuckDB 的 `to_base(number, radix, min_length)` | `base36`、`base62` 的函数面，`formatbase` | 首批 |
| 超出 `bigint` 的整数走 `numeric` | — | — | 二批 |
| 整数与字节互转：任意宽度、大小端、有无符号 | Python 的 `int.to_bytes`，Trino 的 `to_big_endian_64` | `postgres_web3` 的转换部分 | 二批 |
| Base58 整数，Crockford 整数加校验符 | Crockford 规范 | `crockford` 的写法 | 二批 |
| 双射进制，即表格列名 `A…Z, AA…` | — | — | 二批 |
| varint、zigzag、IEEE 754 的字节表示 | Go 的 `encoding/binary`，Trino 的 `to_ieee754_64` | `varint` | 待证 |
| 罗马数字 | 内核的 `to_char(…,'RN')`。PG 18 起 `to_number` 也支持。 | — | 不做，交给内核 |
| 各语言的数词 | — | `numeral`、`ksj` | 不做，交给原扩展 |

#### D. UUID 与 128 位标识的文本形态 {#r2-d}

| 能力 | 参照 | 可吸收 | 票 |
| --- | --- | --- | --- |
| 定宽短码：`base32hex`、`crockford32`、`base58`、`base62` | 内核 19 的 `base32hex`，ULID 规范 | `pg_base62` | 首批 |
| 定宽短码：`base64url`、`base36`、UUID-NCName | [draft-taylor-uuid-ncname](https://datatracker.ietf.org/doc/draft-taylor-uuid-ncname/) | `compact_uuid`、`ruid` | 二批 |
| ULID 文本的解析、格式化与取时间戳 | ULID 规范。实测内核的 `uuid_extract_timestamp` 对没有版本位的 ULID 布局返回 NULL。 | `pgx_ulid`、`pg_ulid` 的函数面 | 二批 |
| TypeID 的解析、格式化与校验 | TypeID 规范与向量 | `typeid` 的函数面 | 二批 |
| 字节布局：RFC 顺序、GUID 混合字节序、MySQL 的时间位交换 | Python 的 `UUID.bytes_le`，MySQL 的 `UUID_TO_BIN(u, swap_flag)` | `uuid_bytea` | 二批 |
| UUIDv7 的时间边界值，用于按时间范围扫描主键 | — | `pg_uuidv7`、`uuidv7-sql` 的转换函数 | 二批 |
| KSUID、XID、ObjectId、TSID、Snowflake 编号的解析与取时间戳 | KSUID 是 20 字节、27 位 Base62。XID 是 12 字节、20 位无填充的 base32hex。 | `pg_idkit` 的解析部分 | 待证 |
| 带密钥的可逆伪装，例如把 UUIDv7 显示成 v4 的外观 | — | `uuid47`，749 个 star | 待证，靠近加密的边界 |
| 大括号、无连字符等输入写法 | 实测内核的 `uuid` 输入已经接受 | — | 不做 |

#### E. 数字序列短码 {#r2-e}

| 能力 | 参照 | 可吸收 | 票 |
| --- | --- | --- | --- |
| Sqids | 官方规范与向量。ClickHouse 内置 `sqidEncode`。 | `pg_sqids` | 首批 |
| Hashids：原样带入 `hashids.c`，两个新名函数，默认做回编校验 | `pg_hashids` 1.3 | `pg_hashids` | 二批 |
| 整数的可逆置换 | PG wiki 的 [pseudo_encrypt](https://wiki.postgresql.org/wiki/Pseudo_encrypt) | — | 待证 |

#### F. URL、邮件与网页文本 {#r2-f}

| 能力 | 参照 | 可吸收 | 票 |
| --- | --- | --- | --- |
| 百分号编码的 `component` 和 `form` 模式 | RFC 3986、WHATWG | `url_encode` | 首批 |
| `safe` 参数与路径段模式 | Python 的 `quote(safe=…)`，Go 的 `PathEscape` | — | 二批 |
| 查询串的构造与解析 | Python 的 `urlencode`、`parse_qsl` | `url` 的查询串部分 | 二批 |
| `data:` URI 的解析与构造 | RFC 2397 | — | 二批 |
| HTML 实体的转义与还原 | Python 的 `html.escape`、`html.unescape`，ClickHouse 的 `decodeHTMLComponent` | — | 二批 |
| quoted-printable、RFC 2047 编码字 | ClickHouse 的 `encodeQuotedPrintable`，Apache 的 `QuotedPrintableCodec`、`BCodec`、`QCodec` | — | 二批 |
| Punycode | RFC 3492，ClickHouse 的 `punycodeEncode` | `pg_punycode` | 二批 |
| IDNA 域名映射 | UTS #46，ClickHouse 的 `idnaEncode` | `pg_idna` | 待证，需要 Unicode 数据表 |
| PEM 封装与 DER 字节互转 | RFC 7468，Go 的 `encoding/pem` | — | 待证 |
| JWT 分段解码，不验签 | RFC 7515 | `pgjwt` 的 base64url 辅助函数 | 待证，函数名必须写明未验签 |
| 整串 URL 的拆分、规范化、相对解析 | — | `uri`（已打包，323 个 star）、`pg_url` | 不做，交给原扩展 |
| slug、去音调、转写 | — | `pg_slugify`、`unidecode` | 不做，是有损变换 |

#### G. 文本字符集 {#r2-g}

| 能力 | 参照 | 可吸收 | 票 |
| --- | --- | --- | --- |
| UTF-8 的校验、清洗和带错误策略的解码 | Python 的 `errors`，Trino 的 `from_utf8(binary, replace)`，ClickHouse 的 `isValidUTF8`。实测内核的 `convert_from` 遇到 `\xff` 只会报错。 | `pg_fallback_utf8_to_euc_jp` 的思路 | 二批 |
| UTF-16、UTF-32 与 BOM | JS 的 `TextDecoder('utf-16le')`。实测内核不认 `UTF16LE` 这个编码名。 | — | 二批 |
| 字符集探测 | — | — | 待证 |
| 新增服务器端转换 | — | 本仓库的 `gb18030_2022` | 不做，那是 `CREATE CONVERSION` 的职责 |

#### H. 校验码 {#r2-h}

| 能力 | 参照 | 可吸收 | 票 |
| --- | --- | --- | --- |
| Luhn、Verhoeff、Damm、ISO 7064 的生成与校验 | Trino 的 `luhn_check` | `pg_luhn`、`verhoeff`、`damm`、`check_digits` | 待证，也可以归 pg_hash |

#### I. 标识生成 {#r2-i}

| 能力 | 可吸收 | 票 |
| --- | --- | --- |
| ULID、NanoID、KSUID、CUID2、XID、TSID、Snowflake、TypeID、随机令牌、顺序 UUID | `pgx_ulid`（502 个 star）、`pg_uuidv7`（428）、`pg_idkit`（424）、`sequential_uuids`（311）、`snowflake`、`pg_nanoid`、`idgenkit` | 另立 |
| 命名空间 UUID，即 v3 和 v5 | `uuid-ossp` | 另立。它是纯函数，也可以归 pg_hash。 |

这一族在目录里的需求最强，值得做。我建议另立扩展，理由有三条。

- 生成函数是 `VOLATILE` 的，依赖时钟和随机源。本扩展的其余入口都是纯函数。
- 验收标准不同。生成要证明唯一性、单调性和熵，编解码要证明往返恒等。
- Snowflake 需要节点号配置和序列状态，这与“无需预加载、无状态”的共同约定冲突。

pg_codec 负责这些标识生成之后的事：解析、格式化、取时间戳。

#### J. 结构化数据的二进制序列化 {#r2-j}

pg_json 已在 2026-12-01 撤销，原先打算放在那里的格式互转现在没有归属，所以列在这里。[共同设计约定](/zh/spec/extension-design/#scope)

| 能力 | 参照 | 可吸收 | 票 |
| --- | --- | --- | --- |
| CBOR、MessagePack 与 `jsonb` 互转 | RFC 8949，MessagePack 规范 | `cbor`、`pg_msgpack` | 待证。两者自描述、有规范，但都有 JSON 表示不了的类型，映射规则要先定。 |
| BSON、Protobuf、Avro、Thrift | — | `pgbson`、`pg_protobuf`、`pgproto`、`pg_thrift` | 不做。BSON 有已打包的类型扩展，其余需要外部 schema。 |

#### K. 留在别处 {#r2-k}

| 能力 | 归属 |
| --- | --- |
| 压缩 | pg_zlib |
| 哈希与 CRC | pg_hash |
| 语音编码 | 内核的 `fuzzystrmatch` |
| 列类型 | 原类型扩展 |
| 加密、签名、JWT 验签 | `pgcrypto`、`pgjwt` |
| 二维码与条码、Geohash、折线编码、空间填充曲线 | `pgqr`、PostGIS、`pg_polyline` |

### 怎么砍 {#r2-cut}

每一行过四个是非题。

1. 有外部参照和公开向量吗？没有就进“待证”。
2. 是纯函数吗？不是就“另立”。
3. 变换可逆吗？有损的不做。
4. 内核长期没有吗？内核有的只在需要修饰项时包一层。

按我的票，首批 8 行，二批 25 行，待证 13 行。首批就是首轮的最小集加上修饰项。

**对首轮的三处修正。**

- `hex` 和 `base64` 进本扩展。首轮说交给内核。有了大写、分隔符、单行和严格校验这些修饰项，包一层才有价值。省略修饰项时输出仍与内核逐字节相同。
- 单行 Base64 不必另起格式名，用 `wrap => 0`。
- Flickr、Ripple 等字母表不再逐个裁决，统一走字母表参数。Base36 和 Base62 的字节写法进二批，条件是文档写明约定的来源。

首轮的其余结论不变：入口按输入类型分组，宽容项由扩展列出，严格等于往返恒等，不保留旧签名，不做列类型，Hashids 原样带入而不重写。

**需要 Ron 定的四件事。**

| 待定 | 我的建议 |
| --- | --- |
| 名字 | `pg_codec`，schema 用 `codec` |
| 标识生成是否另立扩展 | 另立。pg_codec 只收解析和格式化。 |
| G 族和 H 族要不要 | G 族进二批，它解决导入脏数据的常见问题。H 族先放着。 |
| 二批的顺序 | 先做 D 族和 F 族，再做 B 族，最后是 C 族的字节互转。 |

## 第三轮：范围与名字的决定 {#r3}

**第三轮 · 2026-12-01 · Claude（Fable 5.2）。** Ron 定了两件事，并要我把名字再辨析一遍。

### Ron 的决定 {#r3-decisions}

- 标识生成不在这个扩展里做。[I 族](#r2-i)整族排除。
- 扩展关心的是各种常用和冷门的编码解码。

排除的是生成。[D 族](#r2-d)里 ULID、TypeID 等文本的解析、格式化和取时间戳都是编解码，仍在目录里。

### `codec` 这个名字的辨析 {#r3-name}

**结论：合适，确认用 `pg_codec`，schema 用 `codec`。**

| 检查项 | 事实 | 判断 |
| --- | --- | --- |
| 字面 | codec 是 coder 和 decoder 的合成词，中文就是“编解码”。 | 与 Ron 的定位逐字对应。 |
| 行业用法 | Dart 标准库对 `Codec` 的定义是“编码数据，并在支持时解码”，实现有 `Base64Codec`、`JsonCodec`、`Encoding`。Python 的 `codecs` 实测含 `base64`、`hex`、`quopri`、`uu`、`rot13`。Apache Commons Codec 收 Base64、Hex、URL、quoted-printable。 | 这个词在标准库里指的就是本扩展要做的事。 |
| 歧义：压缩 | Dart 的 `Codec` 实现里有 `GZipCodec`、`ZLibCodec`。Python 的 `codecs` 实测也含 `zlib`、`bz2`。 | 名字比范围宽，但可以接受。合集里已有 pg_zlib，Apache 也把 Commons Codec 和 Commons Compress 分成两个库。 |
| 歧义：驱动里的类型 codec | PostGraphile、finagle-postgres、Vert.x 都有叫 `PgCodec` 的类，指客户端对 PG 数据类型的编解码。 | 在另一层，不冲突。 |
| 歧义：字符集 | PG 里 encoding 专指字符集。 | [G 族](#r2-g)本来就在目录里，范围接得住。 |
| 歧义：音视频 | 日常说的 codec 多指有损的音视频压缩。 | 数据库语境下没有人会这样期待。 |
| 占用 | PGXN、pgext 目录（扩展名、包名、库名、schema）、GitHub、crates.io、PyPI、npm 都没有 `pg_codec` 或 `pgcodec`。内核源码树里没有同名文件，手册里没有这个术语，它也不是关键字。 | 无冲突。 |
| 人因 | 与评审流程里的 Codex 只差一个字母，将来会有 `pg_codec/review-codex.zh.md` 这样的路径。 | 口头和文件名上留意即可，不构成否决理由。 |

来源：[Dart 的 Codec](https://api.dart.dev/dart-convert/Codec-class.html) · [Python 的 codecs](https://docs.python.org/3/library/codecs.html) · [Commons Compress](https://commons.apache.org/proper/commons-compress/) · [PostGraphile 的 PgCodec](https://grafast.org/grafast/step-library/dataplan-pg/registry/codecs/)

### 名字给出的准入规则 {#r3-rule}

这个名字顺带划出了范围：**有编码和解码两个方向、且无损的变换才进。**

| 目录项 | 按规则的结果 |
| --- | --- |
| 标识生成 | 没有解码方向，排除。与 Ron 的决定一致。 |
| [H 族](#r2-h)校验码 | 只有生成和校验，没有解码。不进本扩展，归 pg_hash 或不做。 |
| slug、去音调、语音编码、哈希 | 有损或单向，不进。 |
| 带偏移的十六进制转储 | 以显示为主。只有同时提供反向解析时才进。 |
| `is_valid`、`try_decode` | 是解码的辅助形态，随各格式提供。 |

目录的票数相应变为首批 8 行、二批 25 行、待证 12 行。

### 还没做的事 {#r3-todo}

名字只是定了，仓库里还没有改。目录 `content/spec/pg_base/`、站内链接、共同设计约定的表格，以及主稿里的 `pg_base` 和 `base.` 都是旧名。

我建议等 Codex 的独立稿落地后，在统稿时一并改。它的稿件路径约定在 `content/spec/pg_base/` 下，共同设计约定等共享文件也正被其他会话修改，现在改名容易撞车。

Ron 已确认：统稿时再改。统稿的代理需要一并处理下面几处。

- 把 `content/spec/pg_base/` 改为 `content/spec/pg_codec/`，并在新页面的 `aliases` 里保留旧地址。
- 更新[共同设计约定](/zh/spec/extension-design/#installation)的扩展表、规格首页的栏目表和 `hugo.yaml` 的菜单项。
- 把主稿和兼容页里的 `pg_base`、`base.` 和 `schema = 'base'` 换成新名。
- 把 `prompts/spec-research/pg_base.md` 里的路径约定同步过去。
