---
title: "pg_zlib 定位意见（Claude）"
linkTitle: "定位意见 · Claude"
weight: 30
icon: "fa-solid fa-scale-balanced"
description: "独立评审意见，草稿，与主稿并存。首轮主张 pg_zlib 只负责在 SQL 中读写与外部约定了格式的压缩字节，首版收到 gzip、zlib、zstd 三种格式。第二轮是范围放宽后的全量方案，第三轮按构建条件再砍一次。收敛后的接口见接口设计页。"
draft: true
spec_status: archived
aliases:
  - /spec/pg_zlib/review-claude/
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_compression 工程规格](/zh/spec/pg_compression/)。

## 首轮定位意见 · 2026-12-01 · Claude {#round-1}

署名 Claude（Anthropic）。检索与试验日期均为 2026-12-01。

资料范围：本仓库的[主稿](/zh/spec/archive/pg_zlib/)、[旧接口与迁移](/zh/spec/archive/pg_zlib/compatibility/)、[构建与资源预算](/zh/spec/archive/pg_zlib/engineering/)和[共同设计约定](/zh/spec/extension-design/)；gzip、bzip、zstd、flate、pg_z 上游标签的安装 SQL 与 C 源码；PostgreSQL 的 git 仓库（`master` 为 `cb94cb4`，版本号 20devel；`REL_19_0` 标签打于 2026-11-16）；CommitFest PG20-3、PG20-4、PG20-Drafts 三期列表和 pgsql-hackers 存档。旧扩展的行为据源码判读，并用等价的 zlib、zstd 调用在本机复现，没有在库内安装旧扩展实测。

### 定位 {#position}

pg_zlib 让手里已经有压缩字节、或必须交出压缩字节的应用与数据工程师，在 SQL 里按对端约定的格式（首版 gzip、zlib、zstd）解开或压出单个值，省掉把数据搬出数据库的往返，并保证一次调用的输出、内存和耗时都有上限。它不负责让表变小。

题目里的两支团队需要的是两样东西。

| 团队 | 实际需要 | 由谁满足 |
| --- | --- | --- |
| 把压缩过的 HTTP 包体写入 PostgreSQL | 原样保存收到的字节和 `Content-Encoding`。在库内按该格式解开，校验、抽字段、回填。出站时按协商好的格式压出。坏数据或恶意数据不能拖垮后端 | pg_zlib。已压缩的列另设 `STORAGE EXTERNAL`，省掉 TOAST 的无效再压缩 |
| 想让一张历史表少占磁盘 | 整张表变小，并且仍能按列查询、建索引、加约束 | 存储层：TOAST 设置、列存或表访问方法、文件系统压缩、导出为压缩文件。逐值压缩函数给不了 |

第一类用户有公开的自述。pg_z 的作者 2026-07-17 在 pgsql-hackers 描述了同一条链路：客户端以 `Content-Encoding: gzip` 把文档发到网关，网关写进表，行级触发器解压后交给 TOAST，磁盘上的压缩留给文件系统。pgsql-gzip 的说明也写明它用于把 `bytea` 压缩后交给客户端、或解开客户端送来的压缩值，并声明它不是存储压缩。PGSTY 自己的 pgs3 按 S3 语义保存对象的 `Content-Encoding`，目录里已打包的 `http` 和 `pg_net` 能在库内收发 HTTP 包体，这些都是库内出现“带格式名的压缩字节”的来源。[pg_z 作者的邮件](https://www.postgresql.org/message-id/flat/PH0PR08MB7020F23D3096DA304388E6EA88C12%40PH0PR08MB7020.namprd08.prod.outlook.com) · [pgsql-gzip v1.1.1 说明](https://github.com/pramsey/pgsql-gzip/blob/v1.1.1/README.md) · [PGSTY 扩展目录](https://github.com/pgsty/pgext/blob/23340ed9d2f92cf046e0c2427988a0c821437983/db/universe.csv)

### 首版范围 {#scope}

#### 首版做 {#scope-now}

| 内容 | 说明 |
| --- | --- |
| gzip、zlib、zstd 各一对编解码函数 | `bytea` 进、`bytea` 出。三种格式都有指名的外部消费者，见[格式](#formats) |
| 按规范读完整个输入 | gzip 多成员与 zstd 多帧按序拼接，校验值必须通过，末段必须完整，尾随字节报错 |
| 两道上限和可取消 | 输出字节数与工作内存各一个由 DBA 设定的上限，普通角色不能提高。编解码分块执行并检查中断，不开线程 |
| 只链接 libz 与 libzstd | 两者都是内核自身的可选构建依赖。本机的 PostgreSQL 18.7 已经链接了它们，其余平台待核。成立的话，首版不新增运行时软件包 |
| 往返与模糊测试 | 与 `gzip`、`zstd` 命令行和独立实现双向交换。解码入口先过模糊测试再谈 `trusted` |

删到只剩 `gunzip` 和 `unzstd` 两个带上限的解码函数，这个扩展仍有独立价值。现有 gzip 扩展的上限任何用户都能解除，只读第一个成员，循环不可取消。pgzstd 读不了不带原长的流式帧，并按帧头声明的长度一次分配。证据见[后端边界](#limits)。编码函数是第二层：按对端要求的格式写出响应或出站消息。

#### 后续，满足条件再做 {#scope-later}

| 能力 | 进入条件 |
| --- | --- |
| Brotli 解码（HTTP 的 `br`） | 目标发行版都有可分发的 libbrotlidec，解码能设上限。并且有用户无法用 `Accept-Encoding` 把 `br` 协商掉，例如存量的抓取数据 |
| 原始 DEFLATE（RFC 1951） | 有指名的消费者（ZIP 成员、pgflate 的存量数据），并接受这种格式没有校验值 |
| zstd、zlib 的预设字典（只使用，不训练） | 对端协议规定了字典，或有 pgzstd 用户的字典数据样本可做差分。字典由调用方按值传入，扩展不保存 |
| bzip2、xz、LZ4 frame | 决定冻结对应旧包时，或出现指名的外部生产者。先做解码 |
| 必填格式名的通用入口 `decompress(data, format)` | 抽样的真实调用里，格式名多数来自列值而不是字面量 |
| 解成 `text`、`jsonb` 的类型化入口 | 有人要在解码结果上建表达式索引或存储生成列。`convert_from` 是 `STABLE`，组合写法做不到 |
| `detect(data)` | 有来源未标注格式的存量数据要清洗。只认强魔数格式，只返回猜测，不接进解码路径 |

#### 明确不做 {#scope-never}

| 能力 | 交给谁 | 依据 |
| --- | --- | --- |
| 提高表压缩率 | 内核 TOAST、列存或表访问方法（目录里已打包的有 citus_columnar、timescaledb、pg_mooncake）、文件系统压缩 | [实测](#owners)。内核的 zstd TOAST 与列级字典正在评审 |
| 跨行流式导出 | 客户端与内核工具：`COPY … TO STDOUT` 接管道、`COPY … TO PROGRAM`、`pg_dump -Z`、pg_parquet | 聚合成单个 `bytea` 受 1 GB 字段上限约束，状态全在后端内存里 |
| ZIP、tar 等多文件归档 | 客户端。库内只读 ZIP 已有 `bytea_unzip` | 归档是目录结构加压缩，路径、条目数和逐项上限是另一套问题 |
| 字典训练、透明压缩的列类型 | 内核补丁 #7471 的后半部分，PG 18 上已有 `pg_ztype` | 字典的保存、换代和删除时机是存储层问题。评审邮件自述，2025 年的字典方案就卡在“何时可以安全删除字典”上 |
| pglz 私有格式、原始 LZ4 block、MySQL `COMPRESS()` 拆封 | 不做 | 没有标准线格式，或是别家的私有封装。MySQL 的值可写成 `zlib.unzlib(substr(b, 5))` |
| WAL、备份、连接协议压缩 | 内核 | 见[内核分工](#kernel) |
| 逐字节相同的压缩输出 | 不承诺。需要字节身份的保存原字节，或对明文取摘要 | 见[三种承诺](#promises) |
| 旧扩展的同名兼容层 | 旧扩展继续可装，可在别的 schema 并存 | 迁移是一条 SQL 改写，见[迁移示例](#rewrite) |
| 内嵌静态压缩库（`VENDOR=1`） | 发行版的系统库 | 安全更新随发行版走。两个必需的库内核已经在用 |

### 五类任务的归属 {#owners}

| 任务 | 最合适的负责方 | 理由 |
| --- | --- | --- |
| 交换压缩字节 | pg_zlib | 格式是与对端的契约，数据已在库内，操作是集合式的。内核没有这类 SQL 函数，也没有检索到相关提案 |
| 归档单个大值 | 内核 TOAST。PG 15–19 上可借用 pg_zlib 的同一组函数过渡 | 超过约 2 kB 的值本来就会被透明压缩，仍可查询。SQL 级 zstd 能多省一些，代价是列变成不可查询的 `bytea`。不为这个用途增加参数或类型 |
| 提高表压缩率 | 存储层 | 见下表 |
| 跨行流式导出 | 客户端 | 流的长度没有上限，单值函数表达不了 |
| 多文件归档 | 客户端或专门的扩展 | 同上，另有目录结构 |

值得在数据库里完成的任务，是解开已经在库里的压缩包体再查询或回填：数据不用出库，一条 `UPDATE … SET doc = …` 或一个触发器就能完成。移到存储层更合理的任务是历史表压缩。下面的试验把同一批数据按不同层次压缩。

数据是 PostgreSQL `master`（`cb94cb4`）去掉合并提交后的 66,175 条提交记录，每条转成一个含 sha、author、date、subject、body 的 JSON 文档。文档均值 520 字节，中位数 348 字节，98.5% 短于 2000 字节，原文合计 34.4 MB。环境为 PostgreSQL 18.7（Homebrew，8 kB 页）、zlib 1.2.12、zstd 1.5.7、Apple M5 Max、macOS 27.2.1。表大小取 `pg_table_size`，MB 按 10⁶ 字节计。

| 做法 | 字节数 | 相对默认表 | 列还能查询吗 |
| --- | --- | --- | --- |
| `text` 列，默认设置（pglz） | 37.5 MB | 1.00 | 能 |
| `jsonb` 列，默认设置 | 37.1 MB | 0.99 | 能 |
| `text` 列，`COMPRESSION lz4`，`toast_tuple_target = 128` | 37.4 MB | 1.00 | 能 |
| 逐值 gzip 级别 6，存入 `bytea` | 27.1 MB | 0.72 | 不能 |
| 逐值 zstd 级别 3 | 27.1 MB | 0.72 | 不能 |
| 逐值 zstd 级别 19 | 26.5 MB | 0.71 | 不能 |
| 逐值 zstd 级别 3，另加 110 KiB 的训练字典 | 18.1 MB | 0.48 | 不能 |
| 每 8 KiB 原文一块，zstd 级别 3 | 15.8 MB | 0.42 | 取决于存储引擎 |
| 每 128 KiB 原文一块，zstd 级别 3 | 12.8 MB | 0.34 | 取决于存储引擎 |
| `pg_dump -Fc -Z zstd:3` 导出该表 | 11.8 MB | 0.31 | 离线文件 |
| `pg_dump -Fc -Z zstd:19` 导出该表 | 9.1 MB | 0.24 | 离线文件 |

两行分块的数字只计压缩后的载荷，不含页和元组开销，用来估计页级、文件系统或列存块压缩的量级。生成脚本未入库，按仓库约定留在 `~/tmp/ext-site/pg_zlib-review-claude-20261201/`。

- 默认表里只有 790 行（1.2%）被压缩。TOAST 只在整行超过约 2 kB 时触发，降低 `toast_tuple_target` 不改变触发条件。PG 19 把默认方法换成 lz4，受益的也只是超过 2 kB 的那一小部分行，同一批数据指定 lz4 后被压缩的是 1,020 行。[TOAST 文档](https://www.postgresql.org/docs/19/storage-toast.html)
- 逐值压缩省 28%，换来的是一列无法查询、无法建索引的 `bytea`。压缩级别从 3 提到 19 只多省一个百分点，短值里没有多少可利用的重复。
- 加字典能省 52%。这是内核补丁 #7471 后半部分在做的事，而且对查询透明。评审邮件报告，平均 2.6 kB 的 JSONB 文档 20 万条，`zstd_dict` 占 56 MB，zstd 占 109 MB，pglz 占 145 MB。
- 块级压缩省 58% 到 76%，这只有存储引擎、文件系统或导出工具做得到。

这还是对逐值压缩最有利的表形，整行只有一个文本文档列。订单、流水这类历史表由许多窄的标量列组成，逐值函数无处下手。这一条是推断，没有实测。

### 按互操作对象看格式 {#formats}

| 格式 | 谁在产出或消费 | 归类 |
| --- | --- | --- |
| gzip（RFC 1952） | HTTP 的 `gzip`。`gzip` 命令行、日志和对象存储里的 `.gz`。现有 gzip 扩展的用户（上游 v1.1.1 的标签打于 2026-07-09） | 首版 |
| zlib（RFC 1950） | HTTP 的 `deflate`。各语言标准库的默认产出，例如 Python 的 `zlib.compress()` 写出 `78 9c` 开头的流。旧 `gunzip` 用 `inflateInit2(15+32)`，gzip 与 zlib 两种都收，存量列里可能已有这种数据 | 首版 |
| zstd（RFC 8878） | HTTP 的 `zstd`。`zstd` 命令行。pgzstd 的存量数据 | 首版 |
| Brotli（RFC 7932） | HTTP 的 `br` | 后续，排在最前 |
| 原始 DEFLATE（RFC 1951） | ZIP 成员。pgflate 和 pg_z 的 `deflate`。没有魔数，没有校验值 | 后续 |
| bzip2 | pg_bzip 的说明里，来源是经 pgsql-http 或文件拿到的 `.bz2` | 后续 |
| LZ4 frame | `lz4` 命令行，内核自己的备份文件。IANA 的 HTTP 内容编码登记里没有它。应用里常见的是 LZ4 block 加私有长度前缀，那不是可交换的格式 | 后续，等指名的消费者 |
| xz、Snappy、pglz | 没有找到把它们当作列值来交换的消费者 | 暂不做 |

IANA 登记的 HTTP 内容编码里，除去已过时的 `compress` 和几种专用编码，通用压缩有 `gzip`、`deflate`、`br`、`zstd`，以及带共享字典的 `dcb`、`dcz`。首版的三种格式覆盖前四个里的三个，剩下的是 Brotli。[IANA 内容编码登记](https://www.iana.org/assignments/http-parameters/http-parameters.xhtml#content-coding) · [pg_bzip v1.0.0 说明](https://github.com/steve-chavez/pg_bzip/blob/v1.0.0/README.md)

`deflate` 一词不能单独用作格式名。RFC 9110 和 WHATWG Compression 标准都把 `deflate` 定义为带 zlib 封装的流，原始流另叫 `deflate-raw`。pgflate、pg_z 和主稿的 `'deflate'` 指的却是原始流。RFC 9110 还注明有些实现发送 `deflate` 时不带 zlib 封装。HTTP 团队若把头部的值直接传给一个通用入口，`deflate` 会被解释成错误的那一种。[RFC 9110 第 8.4.1.2 节](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.4.1.2) · [WHATWG Compression](https://compression.spec.whatwg.org/) · [pg_z 1.2.1 用法](https://github.com/bmironov/pg_z/blob/1.2.1/USAGE.md)

#### 收到一段不带格式名的外部字节 {#unnamed-bytes}

- **自动识别。** gzip 和 zstd 有魔数，zlib 只有两字节的弱校验，原始 DEFLATE 和 Brotli 没有任何标识。自动路径等于让数据自己挑解码器：约定为 gzip 的列可以被喂进一段 785 字节、展开后 1 GiB 的 bzip2。支持的格式越多，这个面越大。以后每加一种格式，同一段旧字节的结果就可能从报错变成成功。
- **显式方法。** 调用方声明契约，字节不符就报错，错误里写明期望的格式。
- **失败语义。** 只报错。不原样返回输入，不换一种算法再试，不返回前半段。

我的裁决是解码函数不做自动识别。不带格式名的字节是数据治理的缺口，应当先把格式名补上，通常它就在 `Content-Encoding`、文件扩展名或写入方的代码里。

#### 三种承诺 {#promises}

| 承诺 | 是否给出 | 依据 |
| --- | --- | --- |
| 解开旧数据 | 给，长期有效 | 任何合规生产者写出的流，包括旧扩展和旧版本的库，在以后的版本里都解出同一段明文。格式由 RFC 冻结 |
| 与命令行往返 | 给，写进验收 | 输出是标准帧，不加私有前缀。zstd 的窗口不超过 8 MiB，符合 RFC 9659 的接收方也能读 |
| 压出完全相同的字节 | 不给 | 见下 |

同一段 48 字节的明文，在同一台机器上用四种方式压成 gzip，DEFLATE 部分完全相同，头部却各不相同：zlib 1.2.12 写 `1f8b0800000000000013`，Python 的 `gzip` 模块写 `1f8b08000000000002ff`，`gzip -n` 写 `1f8b0800000000000003`，从管道读入的 `gzip` 还会写入时间戳。第十个字节是产出方的操作系统代码。zstd 1.5.7 改了块边界的选择，发布说明称各级别对较大输入的压缩比都有变化，输出字节随之不同。pg_z 的文档说明它的 `deflate` 和 `deflate_ng` 对同一输入给出不同的字节。签名、ETag、去重这类依赖字节身份的用途，应当保存原字节或对明文取摘要。[zstd 1.5.7 发布说明](https://github.com/meta/zstd/releases/tag/v1.5.7)

### 接口：两种可行方案 {#api}

方案 A 是主稿的通用入口，方法有默认值，解压可以自动识别，另有 `text` 重载和类型化入口。

```sql
-- 读入外部 gzip：没有写格式，靠识别
SELECT zlib.decompress_jsonb(body) FROM webhook_inbox WHERE id = 42;

-- 按约定写出：省略方法时得到 zstd
SELECT zlib.compress(payload::text) FROM outbox;
SELECT zlib.compress(payload::text, 'gzip', 6) FROM outbox;
```

方案 B 按格式命名，没有默认方法，没有自动识别，只收 `bytea`。函数名仅为示意。

```sql
-- 读入外部 gzip：格式写在函数名里，字符集写在 convert_from 里
SELECT convert_from(zlib.gunzip(body), 'UTF8')::jsonb ->> 'event'
FROM webhook_inbox WHERE id = 42;

-- 一列里混着几种 Content-Encoding：由应用列出自己接受的编码
SELECT CASE content_encoding
         WHEN 'gzip'     THEN zlib.gunzip(body)
         WHEN 'zstd'     THEN zlib.unzstd(body)
         WHEN 'deflate'  THEN zlib.unzlib(body)   -- RFC 9110：zlib 封装
         WHEN 'identity' THEN body
       END AS plain
FROM http_exchange;

-- 按约定写出：对端要 zstd，级别是本端的成本选择
SELECT zlib.zstd(convert_to(payload::text, 'UTF8'), level => 9) FROM outbox;
```

| 表达项 | 是否必须显式 | 默认值替谁做决定 |
| --- | --- | --- |
| 格式 | 必须，写进函数名 | 替读这些字节的对端。调用方无权替对端选格式，所以不设默认 |
| 级别 | 可省略，取库的默认值（gzip 6、zstd 3） | 替调用方自己。级别只影响本端的 CPU 与体积，任何合规解码器都能读 |
| 字典 | 必须，两端对称。首版不做 | 没有合理的默认值。原始 DEFLATE 用错字典可以不报错地解出另一段明文，本机复现为 `hello hello…` 变成 `horld horld…` |
| 文本编码 | 必须，由 `convert_to`、`convert_from` 写明字符集 | `gzip(text)` 让数据库编码替对端决定线上的字符集。在非 UTF-8 或 `SQL_ASCII` 的库里，交出去的不是对端以为的字节 |
| JSON | 必须，`::jsonb` | 解析失败是内容问题，应当与压缩层的错误分开报告 |

我倾向方案 B。格式是契约，不是可调参数，放进函数名后，每个函数只带对它有意义的参数，签名错误在解析期暴露。以后增加格式只是增加函数，已有调用的行为不变。DBA 可以按函数回收 `EXECUTE`。`gzip`、`gunzip`、`zstd`、`unzstd` 与命令行和 pg_z 同名，gzip 扩展的现有调用加上 schema 就能用。

最强的反对理由有三条。第一，HTTP 团队恰好是格式名存在另一列的场景，写 `CASE` 不如 `decompress(body, content_encoding)` 一行顺手，内核的 `encode(data, 'base64')` 和 `convert_from(bytes, 'UTF8')` 也是“通用函数加必填格式名”的写法。第二，格式多了以后函数成对增长。第三，组合写法冗长，而且 `convert_from` 是 `STABLE`，解码后的文本进不了表达式索引和存储生成列。

对第一条的回应是，HTTP 头部的语义不属于压缩扩展。`deflate` 的歧义、`x-gzip` 别名、`identity`、逗号分隔的多重编码，都需要应用表态，通用入口要么吞下这些 HTTP 知识，要么仍然要用户写 `CASE`。

什么证据会让我改判：

- 抽样 pgsql-gzip、pgzstd 的公开用法和 Pigsty 用户库里的 SQL，如果格式名来自列值或参数的调用占多数，就加必填格式名的 `decompress(data, format)`。这是纯增量，不推翻方案 B。
- 有用户要在解码后的文本或 JSON 上建表达式索引、存储生成列，就加类型化入口。PG 18、19 和当前 `master` 的虚拟生成列都不能引用用户定义函数，这条路暂时走不通。[生成列](https://www.postgresql.org/docs/19/ddl-generated-columns.html)
- 如果必须支持的格式超过五种，通用入口应当成为主入口。

方案 B 与“必填格式名的通用入口”可以互相追加。收不回来的是默认方法、自动识别和 `text` 重载这三样，首版都不应该做。

#### 迁移是一条 SQL 改写 {#rewrite}

| 旧调用 | 改写 |
| --- | --- |
| `gzip(doc)`，`doc` 为 `text` | `zlib.gzip(convert_to(doc, 'UTF8'))` |
| `gunzip(b)`，列里只有 gzip | `zlib.gunzip(b)` |
| `gunzip(b)`，列里混有 zlib 流 | `CASE WHEN substr(b, 1, 2) = '\x1f8b' THEN zlib.gunzip(b) ELSE zlib.unzlib(b) END` |
| `zstd_compress(b, NULL, 9)`、`zstd_decompress(b)` | `zlib.zstd(b, level => 9)`、`zlib.unzstd(b)` |
| 带字典的 `zstd_*`、`bzip2`、`bzcat`、pgflate 的 `deflate`、`inflate` | 继续使用原扩展，等对应能力进入范围 |

有一处结果会变。旧 `gunzip` 遇到多成员的 gzip 只返回第一个成员，新函数返回全部。存量列里有没有这种数据，要在迁移前抽查，细节归兼容页。

### 后端边界 {#limits}

| 检验 | 核实到的事实 | 由此得出的前提 |
| --- | --- | --- |
| 超大声明长度 | 一段 13 字节的 zstd 帧头可以声明 1,073,741,819 字节的原长。pgzstd v1.1.2 对它执行 `palloc(out_len + VARHDRSZ)`，请求量正好等于 `MaxAllocSize`，能通过检查。同一个函数遇到不带原长的帧直接报错，而 `zstd` 从管道读入时写出的就是这种帧 | 声明长度只用来提前拒绝。缓冲随实际产出增长。不带原长的帧必须能解 |
| 放大倍数 | 1 GiB 零字节压缩后：gzip -9 为 1,043,656 字节，zstd -3 为 33,679 字节，bzip2 -9 为 785 字节，xz -6 为 156,316 字节，lz4 为 4,214,543 字节 | 输出上限是硬前提。每多一种格式，就要多核一遍它的最坏情形 |
| 拼接帧 | RFC 1952 规定 gzip 文件是一串成员，`gzip -dc` 对两个成员输出 `AB`。pgsql-gzip v1.1.1 的循环在第一个 `Z_STREAM_END` 返回，只得到 `A`，同样的 zlib 调用在本机留下 21 字节未消费。pg_bzip 的循环也是这样。内核自己到 2026-10 才修好 astreamer 对拼接 gzip 成员的处理，以及三种格式的截断检测 | 所有成员按序输出，累计计入上限。末段必须完整。尾随字节报错 |
| 查询取消 | gzip、bzip、zstd、flate 四个上游的源码里没有一处 `CHECK_FOR_INTERRUPTS` | 用流式接口分块调用，每块之间检查中断。单块的耗时和内存要有界 |
| 窗口与内存 | 256 MiB 的输入，zstd -19 的帧窗口是 8 MiB，`--ultra -22` 是 128 MiB，`--long=31` 是 256 MiB。`zstd` 命令行默认拒绝最后一种。RFC 9659 要求 HTTP 的 zstd 编码方不产生超过 8 MB 的窗口 | 解码设窗口上限，默认对齐 8 MiB。编码级别到 19 为止，不提供 `--ultra`、`--long` 和多线程 |
| 系统压缩库更新 | 见[三种承诺](#promises)。发行版会替换库的实现，补丁版本也会改变输出 | 编码函数是 `STABLE`，不进索引和生成列。验收比较“解回原文”和命令行往返，不比较金标字节 |

来源：[pgzstd v1.1.2 解压](https://github.com/grahamedgecombe/pgzstd/blob/v1.1.2/zstd.c#L101-L112) · [pgsql-gzip v1.1.1 解压循环](https://github.com/pramsey/pgsql-gzip/blob/v1.1.1/pg_gzip.c#L196-L223) · [pg_bzip v1.0.0 解压循环](https://github.com/steve-chavez/pg_bzip/blob/v1.0.0/src/pg_bzip.c#L143-L161) · [RFC 1952](https://www.rfc-editor.org/rfc/rfc1952.html) · [RFC 9659](https://www.rfc-editor.org/rfc/rfc9659.html) · [内核修复拼接 gzip 成员](https://github.com/postgres/postgres/commit/f884f359f5acb29bd423001b4878b85f51406b42) · [内核修复截断检测](https://github.com/postgres/postgres/commit/e41b01f4359d3256943c00c834a3d9abef6c0129)

它能在 PostgreSQL 后端里运行，前提是这七条都成立：

1. 输出有硬上限，由 DBA 设定，普通角色不能提高。现有 `gzip.max_size` 是 `PGC_USERSET`，设成 -1 就没有上限。
2. 工作内存有上限，包括解码窗口。
3. 可取消，取消和超时在分块之间生效。
4. 不开线程。
5. 报错路径不泄漏库内存，分配挂在调用的内存上下文上。pgzstd 用进程级的全局上下文，pgflate 在重置失败时直接 `FATAL`。
6. 解码入口经过模糊测试。输入默认不可信。
7. 不做文件和网络 I/O。

下列需求如果必须满足，我建议缩小范围，而不是把它们加进来。

| 必须满足的需求 | 建议 |
| --- | --- |
| 压缩字节跨版本、跨平台稳定，用于签名、去重或索引 | 需要内嵌并冻结编码器。缩成只解码加原样保存，或只冻结一种编码器 |
| 单值超过 1 GB，或跨行成流 | 不做，交给客户端 |
| 必须 `trusted`，而解码的模糊测试不达标 | 首版不标 `trusted`，或只开放通过测试的解码器 |
| PG 15–19 的所有发行版提供同一组七种方法 | 缩到内核自身已链接的库 |
| zstd `--ultra`、`--long`、xz 极限档、多线程 | 与内存上限和取消相冲突，不做 |
| 必须自动识别 | 只限强魔数的格式，并接受结果随支持的格式集合变化 |

### 内核分工与上游进展 {#kernel}

各层在已发布版本里的状况如下。pg_zlib 的目标窗口是 PG 15–19。

| 层 | PG 15 | 之后的变化 |
| --- | --- | --- |
| TOAST（单个列值，透明） | 默认 pglz，可选 lz4（PG 14 加入）。整行超过约 2 kB 才触发 | PG 19 在编译了 lz4 时把默认值改为 lz4（`34dfca293`） |
| WAL 全页镜像 | `wal_compression` 可选 pglz、lz4、zstd | PG 19 的 `on` 改为选可用方法里最好的（`5838806ce`） |
| 基础备份 | `pg_basebackup --compress` 可选 gzip、lz4、zstd，可在服务端或客户端压缩 | 无 |
| 逻辑备份 | `pg_dump --compress` 只有 gzip 的 0–9 级 | PG 16 增加 lz4 和 zstd（zstd 的提交是 `84adc8e20`） |
| WAL 接收 | `pg_receivewal` 可选 gzip、lz4 | 无 |
| COPY | 没有压缩选项，可用 `PROGRAM` 接外部压缩器 | 无 |
| 连接协议 | 没有。`sslcompression` 自 PG 14 起不再生效 | 无 |
| SQL 函数 | 没有通用压缩函数。`pg_column_compression()` 只报告某个值的 TOAST 方法 | 无 |

来源：[PG 19 发布说明](https://www.postgresql.org/docs/19/release-19.html) · [pg_dump](https://www.postgresql.org/docs/19/app-pgdump.html) · [pg_basebackup](https://www.postgresql.org/docs/19/app-pgbasebackup.html) · [COPY](https://www.postgresql.org/docs/19/sql-copy.html) · [默认 TOAST 压缩改为 lz4 的提交](https://github.com/postgres/postgres/commit/34dfca293432e206b8f80431f81535aff69782ca)

开发分支和评审中的工作如下。官方 Roadmap 页说明项目没有正式的功能清单，下一个大版本 PG 20 计划在 2027 年 9 月发布。[Roadmap](https://www.postgresql.org/developer/roadmap/)

| 状态 | 项目 | 改变哪一层 |
| --- | --- | --- |
| 已合入 `master` | TOAST 值 ID 扩为 8 字节并重构外部指针（`a625fc570c2`、`6e58d6356fc`、`74f7f684d6e`、`e27f3b2cad7`，2026-09）。`master` 的 `toast_compression.h` 仍只有 pglz 和 lz4 | TOAST 指针格式，是 zstd TOAST 的前置工作 |
| 已合入 `master` 并回移到 19 | astreamer 处理拼接的 gzip 成员（`f884f359f5a`），备份与转储的截断检测（`e41b01f4359`、`e01fc6315f1`） | 客户端工具 |
| 待审补丁 | [#7471](https://commitfest.postgresql.org/patch/7471/) ZSTD TOAST 与可扩展的压缩方法编码。v22，目标版本 20，在 PG20-4 里是 Needs review。0001–0003 是编码扩展和无字典的 zstd，0004–0005 是列级字典和随 ANALYZE 重训 | TOAST |
| 待审补丁 | [#7361](https://commitfest.postgresql.org/patch/7361/) 和 [#7232](https://commitfest.postgresql.org/patch/7232/)，两份协议压缩 | 连接协议 |
| 待审补丁 | [#4681](https://commitfest.postgresql.org/patch/4681/) COPY 格式可扩展，2023-12 起评审至今 | COPY |
| 待审补丁 | [#5621](https://commitfest.postgresql.org/patch/5621/) 压缩大的 WAL 记录。[#7267](https://commitfest.postgresql.org/patch/7267/) Direct TOAST v2 | WAL、TOAST |
| 邮件讨论 | 通用的 Datum 编码与压缩上下文（`pg_encoding_type`、`pg_encoding_context`），2026-10-18 的 v1 补丁，三期列表里没有对应条目 | 列级编码的系统目录 |
| 没有找到 | 把 gzip、zstd 这类通用压缩做成核心 SQL 函数的提案 | 无 |

来源：[#7471 的讨论串](https://www.postgresql.org/message-id/flat/CAFAfj_FnPL6%3DAv8bDeiuyjM7FEyHiM2cQuwLAGYx%2B%2BiMZ5%3DhHg%40mail.gmail.com) · [Datum 编码提案](https://www.postgresql.org/message-id/CAMT0RQQtJprWKdK4L_wsD%2B%2BaQaQ972kRdGfGA%2Bsu3JfFdYuEmA%40mail.gmail.com)

检索范围：CommitFest 的搜索页需要登录，改为读取三期的完整列表，再按标题筛出含 compress、zstd、lz4、toast、gzip、pglz、deflate、brotli、dictionary、COPY format、columnar、virtual generated 的条目。邮件存档用站内搜索查了 pgsql-hackers，检索词是 `gzip gunzip function bytea`（0 条）、`compression functions bytea SQL level`（10 条）、`zstd SQL function compress bytea`（5 条）、`pg_compress function proposal`（1 条，是 2015 年的 custom compression methods）和 `brotli`（9 条）。命中的讨论都在 TOAST、WAL、页压缩和 pglz 性能上，另有 pg_z 作者介绍自己扩展的一个讨论串，共两封邮件，没有人回复。结果里出现了 2015 年的帖子，说明时间过滤没有生效，检索覆盖的是整个存档。

据此对三类能力的判断：

- **长期保留。** 标准格式的 SQL 级编解码。内核没有这一层，评审队列和邮件里也没有把它收进核心的动向。
- **暂作旧版补齐。** 用 SQL 级 zstd 归档单个大值。PG 15–19 的 TOAST 没有 zstd，#7471 的前三个补丁若在 PG 20 合入，这个用途就应当回到 `ALTER TABLE … SET COMPRESSION`。文档应把它标为过渡用法，接口不为它增加任何东西。
- **直接交给内核。** 表压缩率、列级字典、pglz、WAL、备份和协议压缩。上游正在做的每一项都落在存储或传输层。

### 与主稿的异同 {#differences}

认同主稿的部分：两道由 DBA 掌握的上限，分块处理并检查中断，解码读完整个输入并按规范处理拼接，规范入口只写标准帧、不加私有前缀，编码函数定为 `STABLE`，不需要预加载和后台进程。

| 事项 | 主稿 | 本意见 | 可裁决的证据或最小试验 |
| --- | --- | --- | --- |
| 定位 | 交换包体、导出大字段、归档冷数据 | 只做交换。归档大值是 PG 15–19 的过渡用法 | 用一张真实的历史表重做[归属](#owners)里的试验 |
| 首版格式 | 七种 | gzip、zlib、zstd | 在用户库和公开 issue 里统计 bzip2、xz、LZ4 frame 列数据的实际数量 |
| 入口 | 通用入口，默认 zstd，可自动识别 | 按格式命名，无默认，无自动识别 | 抽样真实调用，统计格式名来自字面量还是列值 |
| 文本与 JSON | `text` 重载，`decompress_text`、`decompress_jsonb` | 组合 `convert_to`、`convert_from` 和 `::jsonb` | 是否有人需要在解码文本上建索引或生成列 |
| 旧名 | 同 schema 保留 gzip、bzip、zstd、flate 的旧签名 | 不保留，迁移是 SQL 改写 | 旧签名的调用量，以及旧扩展能否继续跟随新的大版本打包 |
| 字典 | P0 使用外部字典，P1 训练 | 后续，只使用不训练 | 找到一个由协议规定字典的对端，或一份 pgzstd 的存量字典数据 |
| 解码的易变性 | 全部 `STABLE`，因为要执行运行期限额 | 解码 `IMMUTABLE`，编码 `STABLE` | 用两套库（zlib 与 zlib-ng，zstd 1.4 与 1.5.7）对同一批合法和损坏的输入做差分解码。出现“两边都成功但结果不同”就维持 `STABLE` |
| 静态构建 | 保留 `VENDOR=1` 备选 | 不做 | 逐平台执行 `pg_config --configure` 并查看 `postgres` 的动态依赖，确认 libz、libzstd 都在 |
| `deflate` 的含义 | 指原始流 | 不单独使用这个词 | 无需试验，见 RFC 9110 与 WHATWG 的定义 |
| 名称 | 扩展 `pg_zlib`，schema `zlib` | 待决 | `zlib` 同时指扩展、C 库和 RFC 1950 格式，按格式命名时会出现 `zlib.zlib()`。首个对外包之前决定是否换名 |

解码定为 `IMMUTABLE` 的理由是，合法的流在固定格式下只对应一段明文，上限只会让调用报错，不会改变成功时的结果。内核里受栈深度或内存约束而报错的函数同样保持 `IMMUTABLE`。这样可以在 `sha256(zlib.gunzip(body))` 上建索引，按明文去重。这是设计建议，上表的差分试验可以否决它。

### 事实、建议与假设 {#epistemics}

已核实的事实，都附了一手来源或本机试验：

- 上游四个扩展的安装 SQL、线格式、循环结构和 GUC 定义。
- [归属](#owners)一节的表大小，[三种承诺](#promises)一节的 gzip 头部，[后端边界](#limits)一节的放大倍数、帧头声明长度和窗口大小。
- PG 15–19 各层的压缩方式、`master` 上的提交、CommitFest 条目的状态与邮件日期。
- RFC 9110、RFC 9659、RFC 1952、WHATWG Compression 和 IANA 登记表里的定义。

设计建议：

- 定位只做交换。首版三种格式。按格式命名，不设默认方法，不做自动识别，不提供 `text` 重载。
- 解码 `IMMUTABLE`。zstd 编码级别到 19 为止，解码窗口默认 8 MiB。
- 不保留旧名，不内嵌静态库。RFC 1950 那对函数的名字和扩展名待决。

待验证的假设：

- PGDG 和 Pigsty 在各平台为 PG 15–19 构建的包都链接了 libzstd。本机的 Homebrew 构建已确认，其余平台没有查。
- 真实用户手里的格式以 gzip 为主，zstd 次之，其余很少。
- 宽的标量历史表上，逐值压缩比试验里的单文档列更无能为力。
- HTTP 团队能通过内容协商避开 `br`。
- 存量 gzip 列里的多成员和尾随字节很少，迁移时的结果差异影响面小。
- 不同版本的压缩库对同一段合法输入解出相同的字节。
- pg_z 的许可在 GitHub 上显示为未识别，本稿没有评估它能否作为替代方案或上游。

## 第二轮 · 范围放宽之后 · 2026-12-01 · Claude {#round-2}

@Ron 读过首轮意见后定了方向：pg_zlib 按全家桶来做，同类扩展能整合的尽量整合，先写大方案再往下砍。下面先记录相对首轮改了什么、没改什么，再附[大方案](#r2-about)的全文。大方案在[第三轮](#round-3)又砍了一次，收敛后的接口见[接口设计](/zh/spec/pg_compression/design/)页。首轮的正文保持原样。

### 改判的事项 {#round-2-revised}

| 事项 | 首轮 | 现在 | 改判的依据 |
| --- | --- | --- | --- |
| 首版格式 | gzip、zlib、zstd | 加上 deflate-raw、lz4、bzip2、xz、brotli，共八种 | 方向已定为整合同类扩展。七个发行版镜像里前五个运行库都已安装，见大方案的[格式清单](#r2-codecs) |
| 入口 | 按格式命名，不设通用入口 | 必填格式名的通用入口为主，gzip 和 zstd 另有短名 | 首轮写过，格式超过五种时通用入口应当成为主入口。这个条件已经触发 |
| 字典 | 后续，只使用 | zstd 按值使用进首版，训练聚合放后续 | 整合 pgzstd 需要它。它也是唯一能帮到短值的函数级手段 |
| 跨行的流 | 整个交给客户端 | 导入方向的集合返回函数放后续，导出仍以客户端为主 | 压缩对象已经在库里、明文又超过 1 GB 时，库内没有别的办法 |
| 多文件归档 | 不做 | 只读 ZIP 放后续，其余不做 | 成员就是 deflate-raw，不需要新的压缩库。需求证据只有 bytea_unzip 一个项目 |
| `detect(data)` | 后续 | 首版，仍不接进解码路径 | 八种格式下，清洗未标注的存量数据更常见 |
| 调用级上限、`try_decompress`、格式白名单 | 没有提 | 首版 | 取自 Node.js、PHP、Databricks 和 libarchive 的做法，见大方案的[限额与安全变体](#r2-safety) |

### 没有改的判断 {#round-2-kept}

- pg_zlib 不负责让表变小。压缩列类型、TOAST 方法和字典登记表仍然不做。
- 不设默认方法，解压不自动识别，不提供隐式转码的 `text` 重载。
- 旧名不留在规范 schema 里，迁移给改写表。
- 不承诺压缩输出逐字节相同。不做多线程和超大窗口。
- 首轮[后端边界](#limits)里的七条前提。范围越宽，这七条越要先做完。

### 首轮假设的更新 {#round-2-assumptions}

- “PGDG 和 Pigsty 的包都链接了 libzstd”已经核实一部分。Rocky 9.9、Rocky 10.3、Debian 12、Debian 13、Ubuntu 22.04、24.04、26.04 七个 aarch64 构建镜像里，PG 15 和 PG 19 的构建参数都带 `--with-lz4`、`--with-zstd`，`postgres` 直接依赖 libz、libzstd、liblz4。x86_64 没有查。
- “不同版本的压缩库对同一段合法输入解出相同的字节”有了具体的试验对象。EL10 的 zlib 是 zlib-ng 2.2.3，其余镜像是 zlib 1.2.11 到 1.3.1，zstd 从 1.4.8 到 1.5.7。试验没有做，留给下一轮。

### 大方案 {#r2-about}

@Ron 读过[首轮定位意见](#round-1)后定了方向：pg_zlib 按全家桶来做，同类扩展能整合的尽量整合。先参考其他语言和系统的做法写一份大方案，再从大方案往下砍。这一节是那份大方案的全文，它把想得到的能力都摆出来，每项写明我的取舍建议，最后在[建议的砍法](#r2-cut)里汇成三档。

[主稿](/zh/spec/archive/pg_zlib/)、[兼容页](/zh/spec/archive/pg_zlib/compatibility/)和[工程页](/zh/spec/archive/pg_zlib/engineering/)保持原样。主稿已经写清楚的设计，这一轮只引用。函数名和签名都是示意。

#### 我对放宽范围的看法 {#r2-stance}

首轮我主张首版只做 gzip、zlib、zstd。方向放宽后，我赞成放宽格式和功能面，理由有三条。

- **成本主要在框架。** 输出与内存上限、分块取消、出错时释放库句柄、错误码、模糊测试，是每种格式都要过的固定成本。框架做完，多接一种格式主要是接线和测试。
- **运行库已经在机器上。** 当日在七个发行版的构建镜像里核实，PostgreSQL 15 至 19 都链接了 libz、libzstd 和 liblz4，libbz2 与 liblzma 也都已安装。见[格式清单](#r2-codecs)。
- **首轮写下的改判条件已经触发。** 首轮写过，必须支持的格式超过五种时，通用入口应当成为主入口。[入口形态](#r2-entry)照此修改。

不随范围放宽而改变的有三件事。

- **逐值函数解决不了表压缩率。** 首轮用 66,175 条短文档实测，逐值压缩省 28%，块级压缩省 58% 到 76%。唯一能帮上短值的函数级手段是字典，省 52%。所以[字典](#r2-dict)进了方案，[存储侧](#r2-storage)仍然不做。
- **后端前提。** 输出有硬上限、内存有上限、可取消、不开线程、出错不泄漏、解码过模糊测试、不做文件和网络 I/O。每加一种格式，就多一份永久的解码承诺和一轮最坏情形核算。
- **三样收不回来的默认行为。** 默认压缩方法、解压时自动识别格式、按数据库编码隐式转换的 `text` 重载。放宽范围不需要它们，这一轮仍然建议不做。

### 别处怎么做 {#r2-prior-art}

下面各条取自检索当日的官方文档，版本写在项目名后面。

#### 各语言的标准库与常用库 {#r2-prior-art-libs}

| 项目 | 形态 | 与本方案有关的做法 |
| --- | --- | --- |
| Python 3.15 的 `zlib`、`gzip`、`compression.zstd` | 每种格式一个模块，动词都是 `compress`、`decompress` | `zlib` 用一个整数 `wbits` 同时表示窗口和封装：15 是 zlib，-15 是原始流，31 是 gzip，47 是在 zlib 与 gzip 之间自动识别。`gzip.compress` 从 3.14 起默认 `mtime=0`，3.13 起头部的 OS 字节固定为 255。3.14 新增的 zstd 模块带 `train_dict` 和 `get_frame_info`，级别范围用 `bounds()` 查询，`decompress` 会解完拼接的多个帧 |
| Go 1.27 的 `compress/*` | 每种格式一个包 | 有 bzip2、flate、gzip、lzw、zlib 五个包，bzip2 只能解码，没有 zstd。gzip 读取默认按多成员处理 |
| Node.js 26 的 `zlib` | 一个模块，每种格式一组函数 | 模块叫 zlib，里面有 gzip、deflate、deflateRaw、Brotli 和仍标为实验性的 zstd。`deflate` 指带 zlib 封装的流。调用可带 `maxOutputLength`。`unzip` 在 gzip 与 zlib 之间自动识别。v26.5.0 才加入 `rejectGarbageAfterEnd`，默认关闭 |
| .NET 11 的 `System.IO.Compression` | 每种格式一个流类 | `GZipStream`、`DeflateStream`、`ZLibStream`、`BrotliStream`、`ZstandardStream` 并列，级别用 `CompressionLevel` 枚举。zstd 带独立的 `ZstandardDictionary` 类。归档由 `ZipArchive` 另行处理 |
| Apache Commons Compress | 工厂按格式名创建流 | 压缩器与归档器是两套接口。自动识别认不出 LZMA 和 Brotli。拼接流默认只读第一段，要显式开启。1.14 起可以给解码设内存上限。LZ4 和 Snappy 各分 block 与 framed 两种 |
| Rust 的 flate2 1.1.11、async-compression 0.4.54 | 每种格式一组类型 | `GzDecoder` 只读第一个成员，文档为此加了警告。`MultiGzDecoder` 读完所有成员，遇到尾随的非 gzip 数据报错。flate2 有四种后端。async-compression 的 `Level::Precise` 超出上限时会被截到最大值，不报错 |
| PHP 的 zlib 函数 | 每种封装一对函数 | `gzcompress` 写 zlib 格式，`gzdeflate` 写原始 DEFLATE，`gzencode` 写 gzip。解码函数都带 `max_length`。`zlib_decode` 在三种封装之间自动识别 |
| Apache Arrow 26 的 `Codec` | 通用类，格式名作参数 | 格式名有 `gzip`、`bz2`、`brotli`、`lz4`、`lz4_raw`、`zstd`、`snappy`。可以查询某种格式是否可用、是否支持级别，以及级别的最小、最大和默认值。`detect` 只看文件扩展名 |
| libarchive | 过滤器与归档格式分开 | bzip2、gzip、lz4、xz、zstd 等十二种解压过滤器逐个开启，开启的才参与自动识别 |
| Parquet 格式规范 | 每种编码一个枚举值 | `LZ4` 因为带着 Hadoop 遗留的、没有成文的封装而被弃用，改用 `LZ4_RAW`。GZIP 一项写明读方应当支持多成员，写方默认不要产生 |

来源：[Python zlib](https://docs.python.org/3/library/zlib.html) · [Python gzip](https://docs.python.org/3/library/gzip.html) · [Python compression.zstd](https://docs.python.org/3/library/compression.zstd.html) · [Go compress](https://pkg.go.dev/compress) · [Go gzip](https://pkg.go.dev/compress/gzip) · [Node.js zlib](https://nodejs.org/api/zlib.html) · [.NET System.IO.Compression](https://learn.microsoft.com/en-us/dotnet/api/system.io.compression?view=net-11.0) · [Commons Compress](https://commons.apache.org/proper/commons-compress/examples.html) · [flate2](https://docs.rs/flate2/latest/flate2/) · [async-compression Level](https://docs.rs/async-compression/latest/async_compression/enum.Level.html) · [PHP zlib](https://www.php.net/manual/en/ref.zlib.php) · [Arrow Codec](https://arrow.apache.org/docs/python/generated/pyarrow.Codec.html) · [libarchive 过滤器](https://man.freebsd.org/cgi/man.cgi?query=archive_read_filter&sektion=3) · [Parquet 压缩](https://parquet.apache.org/docs/file-format/data-pages/compression/)

#### 各家数据库的 SQL 接口 {#r2-prior-art-sql}

| 系统 | 接口 | 要点 |
| --- | --- | --- |
| MySQL 8.4 | `COMPRESS(s)`、`UNCOMPRESS(s)`、`UNCOMPRESSED_LENGTH(s)` | 在 zlib 流前加 4 字节小端原长，空串原样保存。参数不是压缩值时 `UNCOMPRESS` 返回 NULL |
| SQL Server 2016 及以后 | `COMPRESS(expr)`、`DECOMPRESS(expr)` | 只有 gzip。文档写明压缩后的数据不能建索引，存储压缩另见行压缩与页压缩 |
| Oracle Database 23 的 `UTL_COMPRESS` | `LZ_COMPRESS(src, quality)`、`LZ_UNCOMPRESS(src)`，另有分段接口 | 级别 1 到 9，默认 6。输出与 `gzip -n` 兼容。分段接口最多同时开 5 个句柄，出现异常时要手动关闭，否则句柄泄漏 |
| Snowflake | `COMPRESS(input, method)`、`DECOMPRESS_BINARY(input, method)`、`DECOMPRESS_STRING` | 方法必填，有 SNAPPY、ZLIB、ZSTD、BZ2。级别写在方法名里，如 `zlib(1)`。未知方法使查询失败。解成二进制和解成字符串是两个函数 |
| CockroachDB（`master` 的函数清单） | `compress(data, codec)`、`decompress(data, codec)` | 格式名必填，有 gzip、lz4、snappy、zstd |
| Databricks Runtime 15.2 及以后 | `zstd_compress(value[, level[, streaming_mode]])`、`zstd_decompress`、`try_zstd_decompress` | 级别 1 到 22，默认 3。`try_` 版本遇到无效输入返回 NULL |
| DuckDB 2.0 | `read_csv` 的 `compression` 选项 | 压缩是读文件路径上的选项，默认按扩展名识别 gzip 与 zstd |
| SQLite 的 zipfile 扩展 | 表值函数 `zipfile(x)`，聚合 `zipfile(name, data)` | 表值函数从路径或 blob 读出每个成员，聚合把多行拼成一个归档。不支持 zip64 和加密，只支持 deflate |
| sqlite-zstd | `zstd_compress`、`zstd_decompress`、聚合 `zstd_train_dict` | 训练出的字典存进一张表，用影子表加视图做透明的行压缩。`compact` 模式去掉魔数和校验，标准工具读不了 |
| MariaDB | 列属性 `COMPRESSED[=zlib]` | 默认超过 100 字节才压。压缩列不能建索引 |

来源：[MySQL](https://dev.mysql.com/doc/refman/8.4/en/encryption-functions.html#function_compress) · [SQL Server](https://learn.microsoft.com/en-us/sql/t-sql/functions/compress-transact-sql?view=sql-server-ver17) · [Oracle UTL_COMPRESS](https://docs.oracle.com/en/database/oracle/oracle-database/23/arpls/UTL_COMPRESS.html) · [Snowflake COMPRESS](https://docs.snowflake.com/en/sql-reference/functions/compress) · [Snowflake DECOMPRESS_BINARY](https://docs.snowflake.com/en/sql-reference/functions/decompress_binary) · [CockroachDB 函数清单](https://github.com/cockroachdb/cockroach/blob/master/docs/generated/sql/functions.md) · [Databricks zstd_compress](https://docs.databricks.com/aws/en/sql/language-manual/functions/zstd_compress) · [Databricks try_zstd_decompress](https://docs.databricks.com/aws/en/sql/language-manual/functions/try_zstd_decompress) · [DuckDB CSV](https://duckdb.org/docs/2.0/data/csv/overview.html) · [SQLite zipfile](https://sqlite.org/zipfile.html) · [sqlite-zstd](https://github.com/phiresky/sqlite-zstd) · [MariaDB 列压缩](https://mariadb.com/kb/en/storage-engine-independent-column-compression/)

前六家提供压缩标量函数。其中用通用入口的两家都要求格式名必填，其余四家每个函数只对应一种格式。六家都没有默认方法，也都不在解压时识别格式。

#### PostgreSQL 生态 {#r2-prior-art-pg}

PGSTY 扩展目录（提交 `23340ed9`）里与压缩字节有关的项目如下。它们各自由哪个模块接续，见[旧扩展的接续](#r2-legacy)。

- 已打包：gzip、bzip、zstd，各只做一种格式。
- 未打包的编解码函数：flate、pgbrotli、pgcompress、zlib、gunzip、pgzstd_rs，以及地图瓦片扩展 postile 里附带的 gzip 与 Brotli 函数。其中 pgcompress 给 `text`、`json`、`jsonb` 都做了重载。
- 归档：bytea_unzip 链接 libzip，能列出 `bytea` 里 ZIP 的成员并按名取出。compress 把文本压成 Base64 编码的 ZIP。
- 存储类型：ztype（pg_ztype 0.9，要求 PG 18）提供 `ztext`、`zjsonb`、`zbytea`，字典登记在一张表里。zson 是 Postgres Pro 的字典压缩 JSONB 类型。

pg_ztype 的说明给出一组与首轮试验同向的数字：20 万条 0.6 kB 的文档，`jsonb` 加 pglz 占 146 MB，zstd 级别 6 占 109 MB，加字典后占 36 MB。[pg_ztype](https://github.com/xvaara/pg_ztype) · [zson](https://github.com/postgrespro/zson) · [bytea_unzip](https://github.com/mkgrgis/bytea_unzip) · [扩展目录](https://github.com/pgsty/pgext/blob/23340ed9d2f92cf046e0c2427988a0c821437983/db/universe.csv)

#### 带走的经验 {#r2-lessons}

1. **同一个词在不同地方指不同的封装。** `deflate` 在 HTTP 和 Node.js 里带 zlib 封装，PHP 的 `gzdeflate` 是原始流，PHP 的 `gzcompress` 写的又是 zlib 格式。格式名要对齐 RFC，`deflate` 不单独使用。
2. **私有封装会变成别人的负担。** MySQL 的 4 字节前缀、sqlite-zstd 的 `compact` 模式、Parquet 弃用的 `LZ4`，都是标准工具读不了的字节。pg_zlib 写出的每个值都应当能被该格式的命令行工具直接读。
3. **SQL 系统里格式名都是显式的。** 没有默认方法，没有解压时的自动识别。
4. **自动识别只在很小的候选集合里做。** Python、Node.js 和 PHP 只在 zlib 的两三种封装之间识别。Commons Compress 认不出 LZMA 和 Brotli。Arrow 和 DuckDB 只看扩展名。libarchive 要逐个开启过滤器。
5. **拼接成员的默认行为没有共识。** Go、Python 的 `gzip.decompress` 和 Node.js 读完所有成员，flate2 的 `GzDecoder` 和 Commons Compress 默认只读第一个。所以必须写明，并且测试。
6. **输出上限普遍是调用参数。** Node.js、PHP、Python 和 Arrow 都让调用方给出上限或预期长度。
7. **级别要么给枚举，要么能查范围。** 各算法的数值含义不同。悄悄截断会让调用方以为用了自己指定的级别。
8. **可复现的头部要主动设计。** Python 用了两个版本才把 gzip 头部固定下来。Oracle 的文档直接写明输出等价于 `gzip -n`。
9. **字典是有生命周期的对象。** pg_ztype 的字典槽位从不复用，登记表拒绝更新和删除。zson 建议保留所有旧字典。难处在保存、换代和删除，训练和使用都只是一次库调用。
10. **归档容器与压缩流分两层。** Commons Compress、.NET、libarchive 和 SQLite 都把 ZIP 这类容器放在另一套接口里。
11. **会话级句柄会泄漏。** Oracle 的分段接口要求调用方在异常路径上自己关闭句柄。SQL 里更稳妥的形态是聚合和集合返回函数，它们的状态随查询结束。
12. **存储压缩是表定义的属性。** MariaDB 用列属性，SQL Server 的文档把想省空间的读者引到行压缩和页压缩，pg_ztype 用列类型。

### 全景 {#r2-map}

| 模块 | 回答的问题 | 建议 |
| --- | --- | --- |
| [一、编解码框架](#r2-core) | 怎样让任何一种格式在后端里有界运行 | 首版 |
| [二、格式清单](#r2-codecs) | 支持哪些线格式 | 首版八种，snappy 放后续 |
| [三、入口形态](#r2-entry) | SQL 怎么写 | 首版 |
| [四、探测与体检](#r2-inspect) | 手里这段字节是什么 | 首版三个函数，后续一个 |
| [五、限额与安全变体](#r2-safety) | 脏数据和恶意数据怎么处理 | 首版 |
| [六、文本入口](#r2-text) | 解出来直接当文本用 | 后续 |
| [七、字典](#r2-dict) | 短值怎么压 | 首版只使用，训练放后续，登记表不做 |
| [八、跨行与超大值](#r2-stream) | 一个值装不下的数据 | 后续 |
| [九、归档容器](#r2-archive) | ZIP 与 tar | 只读 ZIP 放后续，其余不做 |
| [十、HTTP 内容编码](#r2-http) | 头部的值怎样对应到格式 | 后续 |
| [十一、存储侧](#r2-storage) | 让表变小 | 不做 |
| [十二、旧扩展的接续](#r2-legacy) | 目录里的同类项目怎么办 | 首版给改写表 |
| [十三、实现路线](#r2-impl) | 用什么语言写，链接什么库 | 首版用 C 和发行版的共享库 |

### 各模块 {#r2-modules}

#### 一、编解码框架 {#r2-core}

所有格式接在同一套内部接口后面：初始化、喂入一块、收尾、中止。框架负责的事情主稿已经定了大半，见主稿的[资源上限与取消](/zh/spec/archive/pg_zlib/#limits)和工程页的[工作内存与错误清理](/zh/spec/archive/pg_zlib/engineering/#memory)。

- 输入分块喂给库，块与块之间检查中断。输出缓冲按实际产出增长，帧头声明的长度只用来提前拒绝。
- 两道由 DBA 设定的上限：`zlib.max_output_size` 管累计明文，`zlib.max_memory` 管窗口和库上下文。普通角色不能提高。
- 库句柄登记到内存上下文的重置回调上，报错和取消时随上下文释放。不开线程，不做文件和网络 I/O。
- 解码读完整个输入。拼接的成员按序输出，校验值必须通过，尾随字节报错。

这一轮新增三条建议，放在[限额与安全变体](#r2-safety)里：调用级的 `max_size`、DBA 可配的格式白名单、不报错的 `try_decompress`。

另有两条实现上的建议。`detect` 和 `info` 只取值开头的若干字节，对存成 `EXTERNAL` 的列不必把整个值读出来。函数登记较高的 `COST`，让规划器先算便宜的过滤条件。

#### 二、格式清单 {#r2-codecs}

先看运行库。当日在本机的七个 Pigsty 构建镜像（都是 aarch64）里查了已安装的压缩库和 PGDG 的 PostgreSQL。

| 库 | Rocky 9.9 | Rocky 10.3 | Debian 12 | Debian 13 | Ubuntu 22.04 | Ubuntu 24.04 | Ubuntu 26.04 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| zlib | 1.2.11 | zlib-ng 2.2.3 的兼容层 | 1.2.13 | 1.3.1 | 1.2.11 | 1.3 | 1.3.1 |
| libzstd | 1.5.5 | 1.5.5 | 1.5.4 | 1.5.7 | 1.4.8 | 1.5.5 | 1.5.7 |
| liblz4 | 1.9.3 | 1.9.4 | 1.9.4 | 1.10.0 | 1.9.3 | 1.9.4 | 1.10.0 |
| libbz2 | 1.0.8 | 1.0.8 | 1.0.8 | 1.0.8 | 1.0.8 | 1.0.8 | 1.0.8 |
| liblzma | 5.2.5 | 5.6.2 | 5.4.1 | 5.8.1 | 5.2.5 | 5.4.5 | 5.8.3 |
| libbrotli | 未预装，BaseOS 有 1.0.9 | 未预装，BaseOS 有 1.1.0 | 1.0.9 | 1.1.0 | 1.0.9 | 1.1.0 | 1.2.0 |
| libsnappy | 未预装，BaseOS 有 1.1.8 | 未预装，BaseOS 有 1.1.10 | 未预装 | 未预装 | 未预装 | 未预装 | 未预装 |

七个镜像里，PG 15 和 PG 19 的 `pg_config --configure` 都带 `--with-lz4` 和 `--with-zstd`，`postgres` 的动态段直接依赖 libz、libzstd 和 liblz4。PG 16 至 18 用 `ldd` 看到的是同样三个库。Debian 与 Ubuntu 镜像里没有包索引，libsnappy 在这五个发行版仓库里的版本没有查。探测脚本和原始输出在 `~/tmp/ext-site/pg_zlib-review-claude-20261201/e3_image_probe/`。

由此得到三点。

- 前五个库在七个镜像里都已安装，对应七种格式。构建镜像不等于最小化安装，运行时依赖仍要在包里声明。
- EL10 的 zlib 实际是 zlib-ng。同一段明文在 EL10 上压出的 gzip 字节会与其他发行版不同，不承诺压缩输出逐字节相同的理由又多一条。解码结果是否一致要做差分测试。
- libzstd 最低是 Ubuntu 22.04 的 1.4.8，只能使用这个版本已经稳定的 API。

再看别处内置了哪些格式。数据取自[别处怎么做](#r2-prior-art)里的六家 SQL 引擎，以及 Python、Go、Node.js、.NET、PHP 五种语言的标准库。

| 格式 | 内置它的 SQL 引擎 | 内置它的标准库 |
| --- | --- | --- |
| gzip | SQL Server、Oracle、CockroachDB | 五种都有 |
| zlib | MySQL、Snowflake | 五种都有 |
| 原始 DEFLATE | 无 | Python、Go、Node.js、PHP |
| zstd | Snowflake、CockroachDB、Databricks | Python 3.14、Node.js（实验性）、.NET 11 |
| bzip2 | Snowflake | Python，Go 只能解码 |
| lz4 | CockroachDB | 无 |
| snappy | Snowflake、CockroachDB | 无 |
| brotli | 无 | Node.js、.NET |
| xz | 无 | Python |

gzip、zlib、zstd 两边都常见。xz 和 brotli 没有一家 SQL 引擎内置，snappy 反而有两家。下表的取舍把运行库是否现成放在这张表前面，所以 xz 进了首版而 snappy 没有。这个次序可以争论，见[留给下一轮的问题](#r2-questions)。[Python bz2](https://docs.python.org/3/library/bz2.html) · [Python lzma](https://docs.python.org/3/library/lzma.html)

| 格式名 | 线格式 | 库 | 指名的生产者或消费者 | 建议 |
| --- | --- | --- | --- | --- |
| `gzip` | RFC 1952 | libz | HTTP 的 `gzip`，`.gz` 文件，gzip 扩展的存量 | 首版 |
| `zlib` | RFC 1950 | libz | HTTP 的 `deflate`，各语言 zlib 模块的默认输出 | 首版 |
| `deflate-raw` | RFC 1951 | libz | ZIP 的成员，pgflate 的存量 | 首版 |
| `zstd` | RFC 8878 | libzstd | HTTP 的 `zstd`，`.zst` 文件，pgzstd 的存量 | 首版 |
| `lz4` | LZ4 Frame | liblz4 | `lz4` 命令行，内核备份工具写出的 `.lz4` | 首版 |
| `bzip2` | bzip2 流 | libbz2 | `.bz2` 文件，pg_bzip 的存量 | 首版 |
| `xz` | `.xz` 流 | liblzma | `.xz` 文件 | 首版 |
| `brotli` | RFC 7932 | libbrotli | HTTP 的 `br`，pgbrotli、pgcompress、postile | 首版。EL 上多一个来自 BaseOS 的包依赖 |
| `snappy` | Snappy framed 或原始块 | libsnappy，C++ | Snowflake 和 CockroachDB 都列了 snappy，文档没有写是哪种封装 | 后续。七个镜像都要新装一个 C++ 库，还要先查清对端用的封装 |
| LZ4 block、`.lzma`、LZW、LZO、pglz | 各异 | 各异 | 没有帧头，或者没有找到把它们当作列值来交换的消费者 | 不做 |

首版这条线的含义是：发行版自带的命令行工具写得出的单流文件，加上 IANA 登记的四种通用 HTTP 内容编码，装上 pg_zlib 就都能读写。

格式名取小写，对齐 RFC 和 WHATWG 的叫法。原始流叫 `deflate-raw`。单独的 `deflate` 报错，并在提示里列出 `zlib` 和 `deflate-raw`。不设 `gz`、`bz2`、`br` 这类别名，HTTP 头部的写法由 [HTTP 内容编码](#r2-http)一节的函数处理。

#### 三、入口形态 {#r2-entry}

三种可行的写法。

```sql
-- 甲：只有通用入口，格式名必填。Snowflake 和 CockroachDB 是这样做的
SELECT zlib.decompress(body, 'gzip') FROM inbox;
SELECT zlib.compress(doc, 'zstd', level => 9) FROM outbox;

-- 乙：只有按格式命名的函数。Node.js 和 Databricks 是这样做的
SELECT zlib.gunzip(body) FROM inbox;
SELECT zlib.zstd(doc, level => 9) FROM outbox;

-- 丙：通用入口覆盖全部格式，最常用的两种另有短名
SELECT zlib.decompress(body, codec) FROM inbox;    -- 格式名来自列
SELECT zlib.gunzip(body) FROM inbox;                -- 与命令行同名
```

我建议丙。格式到了八种，按格式命名要十六个以上的函数，格式名存在列里时还得写很长的 `CASE`。通用入口是完整的那一层，短名只是 gzip 和 zstd 的简写，行为与通用入口相同。

```sql
zlib.compress(data bytea, codec text, level int DEFAULT NULL, dict bytea DEFAULT NULL) RETURNS bytea
zlib.decompress(data bytea, codec text, dict bytea DEFAULT NULL, max_size bigint DEFAULT NULL) RETURNS bytea

zlib.gzip(data bytea, level int DEFAULT NULL) RETURNS bytea
zlib.gunzip(data bytea, max_size bigint DEFAULT NULL) RETURNS bytea
zlib.zstd(data bytea, level int DEFAULT NULL, dict bytea DEFAULT NULL) RETURNS bytea
zlib.unzstd(data bytea, dict bytea DEFAULT NULL, max_size bigint DEFAULT NULL) RETURNS bytea
```

| 参数 | 建议 | 理由 |
| --- | --- | --- |
| 格式 | 必填。传 NULL 报错，不返回 NULL | 格式是与对端的约定。六家数据库都没有默认值 |
| 级别 | 各格式自己的整数，NULL 取库的默认值。越界报错，不截断 | 级别只影响本端的 CPU 和体积。范围由 `zlib.codecs()` 给出 |
| 字典 | 通用入口带这个参数，首版只有 zstd 接受 | 见[字典](#r2-dict) |
| 输出上限 | 解码可带 `max_size`，只能比 DBA 的上限更小 | 见[限额与安全变体](#r2-safety) |
| 其余专属选项 | 首版不提供。将来某种格式需要时，给它单独的函数 | 窗口、校验类型、gzip 头部字段在 SQL 里很少用到 |

入口上明确不做的有：默认方法，`decompress` 内部的自动识别，隐式转码的 `text` 重载，Snowflake 那种把级别写进方法名的规格串，以及 `jsonb` 选项包。主稿与这一轮的入口差别只剩前三样，以及这里多出的 `max_size`。

gzip 的头部由扩展自己写：`mtime` 为 0，OS 字节为 255，不带文件名。这样同一台机器上头部固定，不随 zlib 的构建而变。压缩体仍然随库的实现变化。

#### 四、探测与体检 {#r2-inspect}

```sql
zlib.codecs() RETURNS TABLE (codec text, library text, version text, min_level int, max_level int,
                             default_level int, detectable bool, dict bool, enabled bool)
zlib.detect(data bytea, candidates text[] DEFAULT NULL) RETURNS text
zlib.info(data bytea, codec text) RETURNS record    -- content_size、window_size、dict_id、checksum
zlib.verify(data bytea, codec text) RETURNS bigint  -- 完整解码，不保留输出，返回明文字节数
```

| 函数 | 用途 | 先例 | 建议 |
| --- | --- | --- | --- |
| `codecs()` | 列出格式、实际加载的库版本、级别范围 | Arrow 的可用性与级别查询，Python 的 `ZLIB_RUNTIME_VERSION` | 首版。主稿的 `methods()` 加上库版本 |
| `detect()` | 按魔数猜格式，认不出返回 NULL。可以给候选列表 | libarchive 逐个开启过滤器 | 首版。只认有强魔数的格式 |
| `info()` | 只读头部，报告声明的原长、窗口、字典 ID | Python 的 `get_frame_info`，pgzstd 的 `zstd_length` | 首版 |
| `verify()` | 检查一个值能否完整解开，内存只占窗口 | `gzip -t`、`zstd -t` | 后续 |

自动识别仍然不进 `decompress`，需要的人写成 `zlib.decompress(body, zlib.detect(body))`。识别这一步写在 SQL 里，评审的人看得见。给 `detect` 传候选列表，可以避免以后新增格式时旧 SQL 的结果跟着变。

#### 五、限额与安全变体 {#r2-safety}

```sql
-- DBA 设定天花板，调用方只能往下收
ALTER DATABASE app SET zlib.max_output_size = '64MB';
SELECT zlib.gunzip(body, max_size => 1048576) FROM webhook_inbox;

-- 清洗脏数据：坏值返回 NULL
SELECT id FROM webhook_inbox
WHERE body IS NOT NULL AND zlib.try_decompress(body, 'gzip') IS NULL;

-- DBA 关掉本库用不到的格式
ALTER DATABASE app SET zlib.enabled_codecs = 'gzip, zlib, zstd, brotli';
```

| 能力 | 理由 | 先例 | 建议 |
| --- | --- | --- | --- |
| 调用级 `max_size` | 应用知道这一列的值应该多大。全库一个上限要照顾最大的合法值，对小值的列太松 | Node.js 的 `maxOutputLength`，PHP 的 `max_length` | 首版 |
| `try_decompress(data, codec)` | 在 PL/pgSQL 里用 `EXCEPTION` 逐行兜错，每行开一个子事务 | Databricks 的 `try_zstd_decompress` | 首版。只吞数据损坏，超限、取消和参数错误照常报错 |
| `zlib.enabled_codecs` | 格式越多，可被喂入的解码器越多。DBA 可以只开业务约定的格式，尚未通过模糊测试的格式默认不开 | libarchive 的逐项开启 | 首版候选 |

MySQL 的 `UNCOMPRESS` 对任何无法解开的输入都返回 NULL，调用方分不清空值和坏值。所以报错是默认行为，返回 NULL 是另一个名字明确的函数。

#### 六、文本入口 {#r2-text}

```sql
zlib.decompress_text(data bytea, codec text, encoding name DEFAULT 'UTF8') RETURNS text

CREATE INDEX ON webhook_inbox (((zlib.decompress_text(body, 'gzip')::jsonb) ->> 'event_id'));
```

它比组合写法多出的只有一样：`convert_from` 是 `STABLE`，组合写法进不了表达式索引，这个函数可以登记为 `IMMUTABLE`。字符集是显式参数，默认 UTF-8，不取数据库编码。Snowflake 也把解成字符串单列为一个函数。

建议放后续，进入条件是有用户要在解码后的文本上建索引。压缩方向的 `text` 重载和 `decompress_jsonb` 不做，后者就是一次 `::jsonb`。

#### 七、字典 {#r2-dict}

```sql
-- 首版：字典按值传入，扩展不保存
SELECT zlib.zstd(doc, level => 3, dict => (SELECT data FROM app_dict WHERE id = 7)) FROM docs;
SELECT zlib.unzstd(blob, dict => (SELECT data FROM app_dict WHERE id = 7)) FROM packed;
SELECT zlib.zstd_dict_id(data) FROM app_dict;       -- 与 info() 报告的 dict_id 对照

-- 后续：训练聚合，名字沿用工程页
SELECT zlib.zstd_train_dict(doc, 112640) FROM docs TABLESAMPLE BERNOULLI (5);
```

| 能力 | 成本与风险 | 建议 |
| --- | --- | --- |
| zstd 按值使用字典 | 同一条查询里要缓存已加载的字典，否则每行重新加载。pgzstd 的签名本来就带字典，整合它需要这一项 | 首版 |
| `zstd_dict_id`，`info()` 报告帧里的字典 ID | 只读头部 | 首版 |
| 训练聚合 | 样本要先攒在聚合状态里，受 `zlib.max_memory` 约束。pg_ztype 把样本限制在 2 万条以内 | 后续 |
| zlib 与 `deflate-raw` 的预设字典 | 原始流没有校验值，用错字典可以不报错地解出另一段明文，首轮已复现 | 后续。等 pgflate 的存量数据或指名的协议 |
| 字典登记表、按帧里的 ID 自动查找、压缩列类型 | 难在换代和删除。pg_ztype 写明逻辑复制的订阅端必须先有字典 | 不做。PG 18 以上用 pg_ztype，长期看内核补丁 #7471 |

字典是这份方案里唯一能帮到短值的手段。首轮试验里逐值 zstd 把表压到 0.72，加字典后到 0.48。代价不变：列成了不可查询的 `bytea`。文档应当把它写成 PG 15 至 17 上的过渡用法。

#### 八、跨行与超大值 {#r2-stream}

```sql
-- 导入：库里的一个压缩对象，明文可以超过 1 GB，每次只产出一行
INSERT INTO events
SELECT line::jsonb
FROM zlib.decompress_lines((SELECT body FROM objects WHERE key = 'events.ndjson.gz'), 'gzip') AS line;

-- 明文按块取出，交给大对象或分块表
SELECT n, chunk
FROM zlib.decompress_chunks((SELECT body FROM objects WHERE key = 'dump.xz'), 'xz') WITH ORDINALITY AS t(chunk, n);

-- 导出：把一批行压成一个对象，聚合状态里只有压缩后的字节
SELECT zlib.compress_agg(convert_to(row_to_json(t)::text || E'\n', 'UTF8'), 'zstd' ORDER BY id) FROM t;
```

| 能力 | 理由 | 建议 |
| --- | --- | --- |
| `decompress_lines`、`decompress_chunks` | 单值解压的结果不能超过 1 GB。集合返回函数逐段产出，内存只占窗口和一段缓冲。普通角色用不了 `COPY … FROM PROGRAM` | 后续，排在最前 |
| `compress_agg` | 输出仍受 1 GB 约束，但明文可以更大。配合 pgs3 把查询结果写成一个对象 | 后续。工程页已列为候选 |
| 会话级句柄的分段接口 | 句柄跨语句存活，异常路径上会泄漏 | 不做 |

首轮我把跨行导出整个划给了客户端。范围放宽后，导入方向值得做：压缩对象已经在库里，明文又大于 1 GB 时，库内没有别的办法。导出方向的聚合只在结果要留在库里时有意义，例如交给 pgs3。要送到库外的，`COPY … TO STDOUT` 接管道仍然更合适。

#### 九、归档容器 {#r2-archive}

```sql
SELECT name, size FROM zlib.zip_list(archive);
SELECT zlib.zip_get(archive, 'xl/sharedStrings.xml', max_size => 16777216);
SELECT zlib.zip_agg(name, data ORDER BY name) FROM files;
```

| 能力 | 成本与风险 | 建议 |
| --- | --- | --- |
| 只读 ZIP：列目录、按名取成员 | 成员用的就是 `deflate-raw`，不需要新的压缩库。要自己解析中央目录，或者链接 libzip（EL 的 AppStream 里有，镜像未预装）。条目数、单项大小和累计展开量都要设上限，要拒绝加密和分卷 | 后续。进入条件是找到具体用户 |
| 写出 ZIP 的聚合 | SQLite 有这个聚合。归档整个攒在聚合状态里 | 不做，交给客户端 |
| tar 和其他归档格式 | 常见的 `.tar.gz` 得先整个解开，其余格式需要另外的库 | 不做 |

办公文档、GTFS 数据包这类文件本身是 ZIP，上传进库后想取其中一个成员，是这块能力的来由。目录里的 bytea_unzip 做的就是这件事，它是我找到的唯一需求证据。

#### 十、HTTP 内容编码 {#r2-http}

```sql
SELECT zlib.http_decode(body, content_encoding) FROM http_exchange;
```

`Content-Encoding` 的值不是格式名。`deflate` 指 zlib 封装，RFC 9110 又注明有的实现发的是原始流。还有 `x-gzip` 别名、`identity`，以及 `gzip, br` 这样要逆序逐层解开的多重编码。这些知识要么写进一个函数，要么由每个应用各写一遍 `CASE`。

建议放后续。它只是通用入口上的一层映射，没有新的资源风险。待议的是归属：它也可以放进 pgs3 或 `http` 扩展。出站方向按 `Accept-Encoding` 选编码的 `http_encode` 不做，选哪种编码是服务端的策略。

#### 十一、存储侧 {#r2-storage}

| 能力 | 交给谁 |
| --- | --- |
| 透明压缩的列类型 | PG 18 以上用 pg_ztype |
| TOAST 压缩方法 | 内核。zstd 和可扩展的方法编码在补丁 #7471 里评审，扩展今天没有接入点 |
| 列存与压缩的表访问方法 | citus_columnar、timescaledb、pg_mooncake 等 |
| 压缩率评估函数 | 写成文档里的一条 SQL |

评估一列换成某种格式能省多少，用已有函数加抽样就能写出来，不需要专门的函数。

```sql
SELECT c.codec,
       round(sum(octet_length(zlib.compress(convert_to(doc::text, 'UTF8'), c.codec)))::numeric
             / sum(octet_length(doc::text)), 3) AS ratio
FROM docs TABLESAMPLE SYSTEM (1), (VALUES ('gzip'), ('zstd'), ('xz')) AS c(codec)
GROUP BY c.codec;
```

#### 十二、旧扩展的接续 {#r2-legacy}

| 项目 | 目录状态 | 它提供的能力 | 在本方案里的去处 |
| --- | --- | --- | --- |
| gzip | 已打包 | `gzip`、`gunzip`，含 `text` 重载 | 首版。`gzip(text)` 改写为显式转码 |
| bzip | 已打包 | `bzip2`、`bzcat` | 首版，走通用入口 |
| zstd | 已打包 | 编解码、外部字典、`zstd_length` | 首版。`zstd_length` 由 `info()` 接续 |
| flate | 未打包 | 原始 DEFLATE、预设字典 | 格式在首版，预设字典在后续 |
| pgbrotli、pgcompress、postile | 未打包 | Brotli，另有 gzip 与 DEFLATE | 首版 |
| zlib、gunzip、pgzstd_rs | 未打包 | 单一格式 | 首版 |
| bytea_unzip | 未打包 | 从 `bytea` 读 ZIP | 后续的只读 ZIP |
| compress | 未打包，GPL-3.0 | 文本压成 Base64 的 ZIP | 不接 |
| ztype、zson | 未打包 | 带字典的压缩列类型 | 不接，属于存储侧 |

旧名怎么处理有三种做法。

| 做法 | 说明 | 建议 |
| --- | --- | --- |
| 旧签名留在 `zlib` schema 里 | 主稿的做法。旧调用加上 schema 就能用，代价是 `text` 重载和几套参数顺序永久留在规范入口旁边 | 不建议 |
| 另出一个纯 SQL 的兼容包 | 一组包装函数装在用户选定的 schema 里，迁移完可以删。没有 C 代码 | 后续，看迁移量 |
| 只给改写表 | 每个旧调用对应一条新写法，见首轮意见的[迁移示例](#rewrite) | 首版 |

三个已打包的旧扩展何时冻结，等首版发布后按它们的替代覆盖率决定。

#### 十三、实现路线 {#r2-impl}

| 路线 | 各平台行为 | 安全更新 | 内存与取消 |
| --- | --- | --- | --- |
| C 加发行版的共享库，主稿的方案 | 随发行版而变。上表里 zlib 有四个版本外加 zlib-ng，zstd 从 1.4.8 到 1.5.7 | 跟发行版走 | 只能用各库稳定的公开 API。句柄靠内存上下文的重置回调释放 |
| C 加内嵌的静态库，主稿的 `VENDOR=1` 备选 | 一致 | 自己跟踪漏洞并重新发包 | 可以用自定义分配器把库的内存挂到 PostgreSQL 的内存上下文 |
| Rust（pgrx）加 crate | 一致 | 同上 | 纯 Rust 的解码器不会内存越界。分配和取消仍要自己接 |

我建议首版走第一条，与[共同设计约定](/zh/spec/extension-design/#installation)一致：包小，三个库内核已经加载，安全更新不用自己追。

第三条值得认真对待。解码器面对的是不可信输入，而 PGSTY 的 pgs3 已经是 pgrx 项目。flate2 的默认后端是纯 Rust 实现，其余格式有没有成熟的纯 Rust 解码器，本轮没有查。能让我改判的证据有两种：模糊测试在胶水代码或旧版系统库里找到内存问题，或者发行版之间的库差异让同一套验收用例无法全部通过。

另一个待议的问题是各平台的格式集合是否必须相同。主稿要求相同，我同意：`codecs()` 的结果因平台而异，应用就得为每个平台写分支。所以首版的八种格式要在全部目标平台上都能构建，做不到的格式整体推后。

### 建议的砍法 {#r2-cut}

@Ron 在同系列的 pg_hash 评审里给过范围要求：做用户真用得上的，常见或轻量的都可以进，不为求全引入一堆库，不做对接小众外部系统的专用函数。这里照此问三个问题。

1. **轻量吗。** 运行库是否已经在全部目标发行版上，或者根本不需要新库。
2. **常见吗。** 主流引擎或主流语言的标准库是否内置，或者有被整合的旧扩展。
3. **守得住吗。** 能否满足[后端前提](#r2-stance)。

三条都满足的进首版。第三条满足、前两条缺一的放后续，缺的那条就是进入条件。守不住第三条的不做。

| 档 | 内容 |
| --- | --- |
| 首版 | 编解码框架和两道上限。八种格式：gzip、zlib、deflate-raw、zstd、lz4、bzip2、xz、brotli。必填格式名的 `compress`、`decompress`，gzip 与 zstd 的短名。`codecs()`、`detect()`、`info()`。调用级 `max_size`、`try_decompress`、格式白名单。zstd 按值使用字典。旧扩展的改写表 |
| 后续，括号里是进入条件 | snappy（查清对端的封装，并接受新增一个 C++ 库）。`verify()`（有人要批量体检存量数据）。`decompress_text`（有人要建索引）。字典训练聚合（首版的字典有人用）。`decompress_lines`、`decompress_chunks`、`compress_agg`（库内出现大于 1 GB 的明文）。只读 ZIP（找到具体用户）。`http_decode`（定下归属）。纯 SQL 兼容包（迁移量大） |
| 不做，括号里是交给谁 | 压缩列类型、TOAST 方法、列存（pg_ztype、内核、列存扩展）。字典登记表（同上）。写出 ZIP 和其他归档格式（客户端）。会话句柄的分段接口、文件与网络 I/O。LZ4 block、`.lzma`、LZW、LZO、pglz、私有封装。默认方法、隐式识别、隐式转码的 `text` 重载、规格串。多线程和超大窗口。逐字节相同的输出。CRC 与 Base64（pg_hash、pg_base、内核） |

按第一条从严，八种格式里先让位的是 brotli：它在 EL 上要多装一个包。按第二条从严，先让位的是 xz：没有一家 SQL 引擎内置它。

工期紧的话，首版可以再砍到框架加 gzip 与 zstd 两种格式，入口不变。之后每加一种格式都不改已有调用的行为。

### 留给下一轮的问题 {#r2-questions}

1. **首版的线划在八种格式是否合适。** bzip2 和 xz 的最坏情形最重：首轮测得 1 GiB 的零字节压成 bzip2 只有 785 字节。它们进首版的理由是运行库现成，并且 `.bz2`、`.xz` 文件常见。snappy 有两家 SQL 引擎内置，却因为要新装运行库排在后续。“轻量”排在“常见”前面，这个次序对不对。
2. **入口选丙还是甲。** gzip 和 zstd 的短名值不值得多出四个函数。
3. **`detect` 要不要进首版。** 它不进解码路径，但有了它就会有人写 `decompress(x, detect(x))`。
4. **解码函数能否登记为 `IMMUTABLE`。** 最小试验：在 Rocky 9（zlib 1.2.11）、Rocky 10（zlib-ng 2.2.3）和 Debian 13（zlib 1.3.1）三个镜像里，对同一批合法、截断、位翻转的输入解码，比较成败和输出摘要。zstd 用 Ubuntu 22.04 的 1.4.8 对 1.5.7 再做一次。
5. **`try_decompress` 吞哪些错误。** 只吞损坏，还是连超限一起吞。
6. **字典按值传入时怎样缓存。** 每行重新加载一个 110 KiB 的字典要多少时间，决定这一项能不能进首版。
7. **集合返回的解压函数怎样读输入。** 按切片读 TOAST 值，还是先把整个压缩值读进内存。
8. **只读 ZIP 自己解析还是链接 libzip。**
9. **`http_decode` 放在哪个扩展。**
10. **实现语言。** 见[实现路线](#r2-impl)。
11. **名称。** Node.js 的 `zlib` 模块说明这个名字装多种算法有先例。它会不会让用户以为只支持 zlib，值得再想一次。

### 事实、建议与假设 {#r2-epistemics}

已核实的事实：

- [别处怎么做](#r2-prior-art)里的每一条，取自 2026-12-01 读到的官方文档或仓库说明。
- [格式清单](#r2-codecs)里的库版本、`postgres` 的构建参数和动态依赖，来自七个 aarch64 构建镜像。
- 沿用首轮的试验数字和内核现状，见首轮意见的[归属](#owners)、[后端边界](#limits)和[内核分工](#kernel)。

设计建议：

- 十三个模块各自的取舍，以及[建议的砍法](#r2-cut)里的三条判据。
- 入口选丙，格式名必填，级别越界报错，gzip 头部由扩展固定。
- `max_size`、`try_decompress`、`enabled_codecs`、`verify`、`decompress_lines`、`http_decode` 是这一轮新提的接口，没有原型。

待验证的假设：

- x86_64 镜像与 aarch64 镜像的库版本和链接情况相同。
- Debian 与 Ubuntu 的仓库里有可用的 libsnappy。
- 各版本的 zlib、zlib-ng 和 zstd 对同一段输入解出相同的结果。
- 八种格式的解码都能用各库稳定的公开 API 做到分块、限窗口、可中止。主稿的工程页对其中七种列了需要探测的能力，Brotli 没有核。
- 各模块的需求判断没有使用数据支持。本轮没有查包的下载量和上游仓库的 issue。

## 第三轮 · 按构建条件裁剪 · 2026-12-01 · Claude {#round-3}

@Ron 读过大方案后给了砍的办法：看它在主要支持的系统上能否直接构建，是否依赖额外的库。他另外问了四件事：brotli 和 snappy 是不是该砍，xz 能否被 lz4 和 zstd 覆盖，deflate 是做什么的，zstd 字典是什么逻辑。四个问题的回答和证据都写进了[接口设计](/zh/spec/pg_compression/design/)页，这里只记录相对第二轮改了什么。

### 第二轮说错的一处 {#round-3-correction}

第二轮说 libbz2 和 liblzma“在七个镜像里都已安装”，由此把 bzip2 和 xz 算作不需要额外依赖。那次只查了运行库。这一轮在七个镜像里实际编译链接，libbz2 的头文件七个镜像全缺，liblzma 的头文件缺四个。头文件齐全、能直接链接的只有 PostgreSQL 自己依赖的 libz、libzstd 和 liblz4。见接口设计页的[构建条件](/zh/spec/pg_compression/design/#build)。

### 改判的事项 {#round-3-revised}

| 事项 | 第二轮 | 现在 | 依据 |
| --- | --- | --- | --- |
| 首版格式 | 八种 | gzip、zlib、zstd、lz4 四种 | brotli 和 snappy 要新装库。xz 被 zstd 的 19 级覆盖：压缩后只小 3%，解压慢 10 倍。原始 DEFLATE 没有校验值，也没有指名的消费者。bzip2 见下 |
| 入口 | 通用函数加 gzip、zstd 两对短名 | 只有通用函数 | 短名与通用函数是一件事两种说法。内核的 `encode(data, 'hex')` 是先例 |
| 坏数据 | `try_decompress` 返回 NULL | 谓词 `is_valid` | 内核解决同类问题时加的是 `pg_input_is_valid` |
| 调用级上限 `max_size`、格式白名单 | 首版 | 不做 | 资源上限照内核的做法用配置参数，DBA 可以按角色收紧 |
| `info()` | 首版 | 不做，只留 `zstd_dict_id` | 帧头里对调用方有用的只有字典 ID |
| 字典 | 首版只使用，训练放后续 | 使用、训练、取 ID 三样一起进首版 | 没有训练函数，字典就得去库外做。训练接口在 PostgreSQL 已经链接的 libzstd 里，七个镜像都有头文件 |
| 字典的实现要求 | 提了要缓存，没有数字 | 写成硬要求 | 每个值重新加载字典要 378 微秒，加载一次后复用是 5 微秒 |
| zstd 与 lz4 的帧校验 | 没有提 | 总是打开 | 四种格式写出的值都能在解压时发现损坏 |
| 逐行解压、压缩聚合、只读 ZIP、`http_decode` | 后续 | 不做，或留在待定里各等一条证据 | 没有找到指名的用户。按 @Ron 对同系列扩展的要求，不做对接外部系统的专用函数 |

### bzip2 {#round-3-bzip2}

我原先建议留下 bzip2：它的运行库到处都有，Pigsty 现有的 pg_bzip 包已经带着 `bzip2-devel` 构建，并进来就能取代已打包的 bzip 扩展。它也是唯一需要额外开发包的格式，压缩效果被 zstd 覆盖，所以我把它列为第一项待定。@Ron 当日决定砍掉。首版因此只链接 PostgreSQL 自己依赖的三个库，取代的是 gzip 和 zstd 两个已打包的扩展，bzip 扩展继续单独打包。

### 没有改的判断 {#round-3-kept}

- 格式名必填，没有默认格式，解压不猜格式，只收发 `bytea`。
- 解压读完整个输入，拼接成员全部输出，尾随字节报错。
- 解压标 `IMMUTABLE`，压缩标 `STABLE`。跨库的差分解码试验仍然没有做。
- 不建字典登记表，不做压缩列类型，不留旧函数名。

### 本轮新增的核实 {#round-3-evidence}

试验脚本和原始输出在 `~/tmp/ext-site/pg_zlib-review-claude-20261201/`。

- `e3_image_probe/build_probe.sh`：七个镜像里的头文件、链接试验和包依赖。
- `e4_codecs.py`：七种方法压同一个 34.5 MB 的值，以及短值上各种封装的固定开销。
- `e5_dict.py`：字典加载一次与每次重新加载的耗时，训练耗时。
- `e6_stubs.sql`：在 PG 18.7 上用桩函数验证调用解析、NULL 的表现，以及聚合不能声明缺省参数。
