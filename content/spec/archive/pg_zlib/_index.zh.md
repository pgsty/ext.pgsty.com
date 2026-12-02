---
title: "pg_compression 早期设计稿"
linkTitle: "pg_compression"
weight: 40
icon: "fa-solid fa-file-zipper"
description: "保留 pg_compression 初步调研时的功能范围、备选接口和取舍依据。当前安装名与接口以共同设计约定为准。"
no_list: true
draft: true
spec_status: archived
aliases:
  - /spec/pg_zlib/
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_compression 工程规格](/zh/spec/pg_compression/)。

## 范围与取舍 {#scope}

@Ron 于 2026-11-30 起草了扩展合集和同一项目的压缩专稿《compress：PostgreSQL 统一压缩扩展 PRD》。本文采用合集的扩展名 `pg_zlib`、固定 schema `zlib` 和 PostgreSQL 15–19 目标窗口。两稿都把 zstd 作为 SQL 默认值，调用方与外部系统约定了 gzip 时应显式指定。本文的优先级、平台和数字都是设计或验收目标。

| 决策 | 合集基线与本稿取舍 | 专稿提供的另一方案 |
| --- | --- | --- |
| 安装 | `CREATE EXTENSION pg_zlib`，`schema = 'zlib'`，`relocatable = false`。现有扩展可在别的 schema 并存 | 扩展名 `compress`、可重定位，目标从 PG 14 起 |
| SQL | 方法、级别、字典各占一个有类型的参数。旧函数留在同一 schema，保留调用顺序和已有参数名 | 方法规格串如 `zstd:level=19,long`，配套命令行风格短名、帧信息接口，部分旧名需改写 |
| 字典和格式 | P0 使用外部字典，P1 训练字典并增加 Brotli、Snappy，P2 研究 pglz | 专稿把 zstd 字典和 pglz 放到后续版本，因体积和运行时依赖排除了 Brotli、Snappy |
| 空输入和原长 | 只从完整空流解出零字节。原长查询按整个输入的帧头元数据定义 | 专稿允许把零字节压缩输入解为空串，也考虑过用 gzip 尾部和 xz 索引估算原长 |
| 后端 | 采用专稿的两道资源上限、分块中断、显式链接系统库和可选静态构建 | 专稿的 1.0、1.1、1.2 是研究里程碑，未给出发布日期 |

- **P0** 交付七种方法、下列规范 SQL、gzip／bzip／zstd 的旧接口。建议同包交付 flate 的两个旧名，以带字典的线格式差分为准入条件。固定 schema 内无需另装兼容扩展。
- **P1** 增加 Brotli、Snappy framed 和 zstd 字典训练聚合。至此共九种通用压缩格式。
- **P2** 评估带四字节原长前缀的 pglz 私有格式、有序分块压缩聚合和只读 ZIP／tar 条目集合函数。pglz 另计。聚合即使接收多行，最终返回的单个 `bytea` 仍受 PostgreSQL 长度限制。

P0 只处理 SQL 传入的单个值。TOAST、列存或表访问方法、协议压缩、文件与网络 I/O、大对象（`lo`）和超过单个字段上限的流式传输均在范围之外。P0 也不接原始 LZ4 块、旧式 `.lzma`、LZO 或多文件归档。扩展无需预加载、后台进程、共享内存或自定义磁盘类型。[PostgreSQL 字段上限](https://www.postgresql.org/docs/15/limits.html) · [公共设计约定](/zh/spec/extension-design/)

## SQL 契约 {#sql}

```sql
zlib.compress(data bytea, method text DEFAULT 'zstd', level int DEFAULT NULL, dict bytea DEFAULT NULL) RETURNS bytea
zlib.compress(data text,  method text DEFAULT 'zstd', level int DEFAULT NULL, dict bytea DEFAULT NULL) RETURNS bytea
zlib.decompress(data bytea, method text DEFAULT NULL, dict bytea DEFAULT NULL) RETURNS bytea
zlib.decompress_text(data bytea, method text DEFAULT NULL) RETURNS text
zlib.decompress_jsonb(data bytea, method text DEFAULT NULL) RETURNS jsonb
zlib.detect(data bytea) RETURNS text
zlib.decompressed_size(data bytea, method text DEFAULT NULL) RETURNS bigint
zlib.methods() RETURNS TABLE (method text, min_level int, max_level int, default_level int, magic bool, dict bool)
```

| 参数 | 契约 |
| --- | --- |
| `data` | 输入为 SQL NULL 返回 NULL。空明文压出合法空帧（raw 为完整空流），解开得零字节。零字节的**压缩输入**没有帧，自动解压报格式错误，显式解压报截断。 |
| `method` | 接受下表的小写方法名。压缩省略或显式给 NULL 均取 `zstd`，解压给 NULL 时按格式识别。显式给出方法时只按该格式解释。 |
| `level` | NULL 取方法默认级别。超出公布范围、给无级别的方法传整数，或把级别拼进方法名，报 `22023`。 |
| `dict` | NULL 表示无预设字典。支持字典的方法接收 `bytea` 字节，给其他方法传入非 NULL 字典报 `22023`。应用随压缩数据保存字典或其可恢复的版本。 |
{.fields}

`text` 输入按数据库编码取原始字节，反斜杠不经过 `bytea` 输入语法。文本解压验证数据库编码并拒绝零字节，`SQL_ASCII` 下无法据此证明数据是 UTF-8。`decompress_jsonb` 在文本验证后走 PostgreSQL 的 `jsonb` 输入规则。两个类型化入口都没有 `dict` 参数。有字典或外部编码已知时，先调 `decompress`，再 `convert_from` 并按需转 `jsonb`。[PostgreSQL 二进制转换](https://www.postgresql.org/docs/15/functions-binarystring.html) · [JSON 输入规则](https://www.postgresql.org/docs/15/datatype-json.html)

以下 SQL 是实现后的回归样例。

```sql
SELECT zlib.decompress_jsonb(zlib.compress('{"id":42}'::text)) = '{"id":42}'::jsonb;

WITH src AS (
  SELECT convert_to('event:click', 'UTF8') AS body, convert_to('event:', 'UTF8') AS d
), packed AS (
  SELECT body, d, zlib.compress(body, method => 'deflate', level => 6, dict => d) AS b
  FROM src
)
SELECT zlib.decompress(b, method => 'deflate', dict => d) = body FROM packed;

SELECT method, default_level, magic, dict FROM zlib.methods() ORDER BY method;
```

## 格式和级别 {#formats}

| 方法 | 线格式与识别依据（十六进制为线上的字节顺序） | 级别（默认） | 可传字典 | 阶段 |
| --- | --- | --- | --- | --- |
| `gzip` | RFC 1952 成员，`1f 8b`，压缩方法为 8 | 0–9（6） | 否 | P0 |
| `zlib` | RFC 1950 包装，检查 CMF、FLG 和末尾 Adler-32 | 0–9（6） | 是 | P0 |
| `deflate` | RFC 1951 原始流，无包装头、字典 ID 或内容校验和，显式指定 | 0–9（6） | 是 | P0 |
| `bzip2` | bzip2 流，`42 5a 68` 后跟字符 `1` 至 `9` | 1–9（9） | 否 | P0 |
| `zstd` | Zstandard 帧，`28 b5 2f fd` | 库的最低负级别至 22，0 取默认（3） | 是 | P0 |
| `lz4` | LZ4 Frame，`04 22 4d 18` | 0–12（0），3 起用 HC | 否 | P0 |
| `xz` | XZ Stream，`fd 37 7a 58 5a 00` | 0–9（6） | 否 | P0 |
| `brotli` | RFC 7932 流，无可靠魔数，显式指定 | 0–11（11） | 否 | P1 |
| `snappy` | Snappy framed，`ff 06 00 00` 后接 ASCII `sNaPpY`，校验块 CRC-32C | 无 | 否 | P1 |
| `pglz` | 候选四字节原长加 pglz 数据，无魔数。需先定前缀字节序和不可压缩输入的表示 | 无 | 否 | P2 |

`methods()` 只列当前构建已实现的方法。没有级别的三个级别列均为 NULL。`magic` 表示可参与自动识别，`dict` 表示接受调用方给的字典。级别范围描述编码器能力，高级别能否运行还取决于工作内存。规范入口写标准格式，不加应用私有长度前缀。zstd、LZ4 尽可能在帧头写原长，开启内容校验。xz 选 CRC64。gzip 的 mtime 固定为 0，不写文件名和注释。旧编码器的逐字节对照另按其原有帧选项进行。[RFC 1950](https://www.rfc-editor.org/rfc/rfc1950.txt) · [RFC 1951](https://www.rfc-editor.org/rfc/rfc1951.txt) · [RFC 1952](https://www.rfc-editor.org/rfc/rfc1952.txt) · [Zstandard](https://www.rfc-editor.org/rfc/rfc8878.txt) · [LZ4 Frame](https://github.com/lz4/lz4/blob/v1.9.4/doc/lz4_Frame_format.md) · [Brotli](https://www.rfc-editor.org/rfc/rfc7932.txt) · [Snappy framing](https://github.com/google/snappy/blob/main/framing_format.txt)

## 格式检测、多帧和尾缀 {#framing}

1. **检测。** `detect` 对有特征头的格式验证足够的头部字段，返回方法名。找不到候选或输入太短时返回 NULL。它不试解 raw deflate、Brotli 或 pglz。RFC 1950 的头比较弱，必须满足 `CM=8`、`CINFO≤7`、`(CMF*256+FLG) % 31 = 0`。合法头不限于 `78 xx`。对这个候选要在限额内解到流末，核对 Adler-32 并消费全部输入，才返回 `zlib`。校验失败返回 NULL，超限或取消照常抛错。其他方法的检测结果只说明头部可识别。
2. **字典。** zlib 帧带 `FDICT` 时，头中 `DICTID` 是预设字典的 Adler-32。`detect(data)` 无法供给字典，返回 NULL。`decompress(data, NULL, dict)` 则可在同一次解码中验证字典、内容和流末。zstd 可接收训练字典或原始字典内容。帧声明字典 ID 时须核对，缺 ID 时仍由调用方配对。raw deflate 在第一块前设置预共享字典，错字典有时能解出不同明文。需要可靠辨别时随业务数据保存字典标识和原文摘要。[zlib 手册](https://zlib.net/manual.html) · [pgflate 字典向量](/zh/spec/archive/pg_zlib/compatibility/#pgflate)
3. **拼接。** gzip 多成员、zstd／LZ4 多帧、bzip2／xz 多流按输入顺序输出，每一段都须完整结束，校验格式自带的校验值。zstd 与 LZ4 共用可跳过帧的魔数范围，先核对长度再跳过，由第一个普通 zstd 或 LZ4 帧确定方法。其后出现另一种格式报错。全是可跳过帧时自动检测返回 NULL，显式指定这两种方法之一可得到零字节。xz 允许流间和流末出现四字节倍数的全零填充。P1 的 Snappy 按标准处理重复流标识及可跳过块。[XZ 文件格式](https://tukaani.org/xz/xz-file-format.txt) · [bzip2 多流](https://sourceware.org/bzip2/manual/manual.html)
4. **尾缀。** zlib、raw deflate 和 Brotli 各接收一个完整流。所有方法都须消费输入到最后一个合法字节，混合格式、截断的下一段、校验失败和非格式所允许的尾随字节均报 `XX001`。自动解压未找到候选报 `22P02`。找到候选但解码失败，报告该方法的错误。禁止失败后换算法试解或只返回前半段。
5. **原长。** `decompressed_size` 返回整个输入由容器声明的明文字节数，只读头与定位下一帧必需的块长度字段，跳过载荷。zstd／LZ4 所有数据帧均带长度时用检查溢出的加法求和。缺任一长度返回 NULL。明确声明为零才计零，可跳过帧贡献零。无法获得原长的格式返回 NULL。gzip 尾部 ISIZE 只是单成员长度模 2³²，xz 索引在尾部，两者都不作为帧头原长。此接口不验证载荷或代替解压准入检查。可从所读字段确定的结构损坏报 `XX001`，超出 `bigint` 报 `54000`。[zstd 帧大小接口](https://meta.github.io/zstd/doc/api_manual_latest.html) · [LZ4 帧头](https://github.com/lz4/lz4/blob/v1.9.4/doc/lz4_Frame_format.md)

## 资源上限与取消 {#limits}

| 设置 | 草案默认 | 约束 |
| --- | --- | --- |
| `zlib.max_output_size` | 256 MiB | 单次解压的累计明文字节数，适用于所有成员、字典路径、类型化入口和检测中的试解。硬上限取可分配的 `bytea` 载荷（`MaxAllocSize - VARHDRSZ`）。 |
| `zlib.max_memory` | 256 MiB | 单次编码或解码的工作内存，覆盖窗口、库上下文、复制的字典、临时工作区和分块缓冲。输出缓冲另计。并行时每个进程各算一份。 |
{.fields}

两项均用 `PGC_SUSET`。DBA 可以为指定角色或数据库配置额度。默认不给普通角色参数的 `SET` 权限，也没有取消上限的哨兵值。先检查声明长度和窗口，再分块处理未知长度输入。扩容、设置字典、切换成员前核算剩余额度。头部的数字只能用于提前拒绝。超过任一额度立刻报 `54000`，带方法名、输入偏移及所触及的 GUC。压缩端也须检查级别、工作内存和最终字段上限。[PostgreSQL 参数授权](https://www.postgresql.org/docs/15/sql-grant.html) · [实现与内存计量](/zh/spec/archive/pg_zlib/engineering/#memory)

压缩、解压、跳过帧、试解和终结循环均分块执行 `CHECK_FOR_INTERRUPTS()`。取消和 `statement_timeout` 保留 `57014`。解码器能辨认缺失或不匹配的字典时，报告参数错误 `22023`。只能观察到数据损坏时报告 `XX001`。类型化入口保留内核的编码、JSON 输入错误。失败时整次调用回收上下文，后端和同连接的下一次调用应能继续工作。

## 确定性、函数属性与持久化 {#volatility}

两个 `zlib.compress` 重载均定为 **`STABLE PARALLEL SAFE`**。在相同输入、参数、字典、编码库版本、构建和分块策略下，重复压缩须逐字节一致。换库后须能互相解出同一明文。zstd 1.5.7 改进了级别 3 和 4 的压缩比，默认级别也受影响。zlib-ng 的兼容模式允许输出与原 zlib 不同的 DEFLATE 字节，固定 gzip 时间戳仍然不能冻结压缩内容。[zstd 1.5.7 发布说明](https://github.com/meta/zstd/releases/tag/v1.5.7) · [zlib-ng 2.2.4 移植说明](https://github.com/zlib-ng/zlib-ng/blob/2.2.4/PORTING.md)

合集曾按纯函数统一提议 `IMMUTABLE`，专稿还以存储生成列为使用场景。PostgreSQL 会在表达式索引中保存算好的键，在写行时保存存储生成值，也可能在规划时折叠不可变函数。动态库更新后，旧键和新搜索值可能出自两个编码器，即使两者能互相解压，按等值查找也可能漏行。因此持久化压缩数据用普通 `bytea` 列，业务身份、去重和唯一性按原值定义。[PostgreSQL 函数易变性](https://www.postgresql.org/docs/15/xfunc-volatility.html) · [表达式索引](https://www.postgresql.org/docs/15/indexes-expressional.html) · [存储生成列](https://www.postgresql.org/docs/15/ddl-generated-columns.html)

| P0 入口 | 计划属性 | 判定依据 |
| --- | --- | --- |
| `compress(bytea,…)`、`compress(text,…)` 和所有旧压缩名 | `STABLE` | 选择匹配、分块和帧选项的编码器可以更新。换成静态库仍可能随扩展包升级。 |
| `decompress`、`decompress_text`、`decompress_jsonb` 及旧解压名 | `STABLE` | 固定格式、有效码流和同一字典唯一决定解出的字节。实际入口还执行当前资源限额。通用入口可自动选格式，类型化入口还要验证编码或解析 JSON。采用执行时检查，避免缓存计划沿用旧额度下预先解好的常量。 |
| `detect`、`decompressed_size`、`methods` | `STABLE` | 自动识别集合可扩充，弱 zlib 头还要受限试解。通用原长函数也允许自动选格式，能力表取决于已安装的库。一条 SQL 签名只有一个易变性标志，显式传方法也沿用该标志。 |
| `zstd_length(bytea)` | `IMMUTABLE` | 固定读首个 zstd 帧头，长度、未知值和整数范围的规则固定，不解码、不读取 GUC。要求所有构建对同一头部给出相同的值、NULL 或错误，才可这样登记。 |

上述入口以进程内调用通过并行验收后标 `PARALLEL SAFE`。规范入口的可选参数有 NULL 语义时用 `CALLED ON NULL INPUT`，数据为 NULL 则立即返回 NULL。`detect` 可标 `STRICT`。旧名按各自的默认值处理。P0 的 `STABLE` 编码入口不能直接用于表达式索引或存储生成列。[PostgreSQL 函数属性](https://www.postgresql.org/docs/15/sql-createfunction.html) · [旧索引与生成列的迁移](/zh/spec/archive/pg_zlib/compatibility/#persisted-expressions)

## 发布验收 {#acceptance}

以下各项待实现后执行，发布记录应附命令、种子、库与包版本、硬件、峰值及失败项。

| 检查 | 操作与通过条件 |
| --- | --- |
| SQL 与边界 | 用 `pg_regress` 覆盖每种方法、级别两端及越界、空值与空帧、文本反斜杠、无效编码／JSON、字典、命名参数及两种压缩重载。设置限额为 N 字节，断言 N 能返回、N+1 报 `54000`。 |
| 差分与互通 | 运行四个旧项目可取得的回归。缺套件的以安装 SQL、公开向量和独立样本补齐。三个已打包来源同库、不同 schema，以固定种子生成 10 万个 0 B–16 MiB 样本。兼容入口在相同库和帧选项下逐字节对照，双向解压还原原文。规范入口用 gzip、bzip2、zstd、lz4、xz CLI 双向交换原始字节，zlib／raw 用独立 RFC 解码器。P1 增加 brotli 和 Snappy framed。 |
| 拼接与损坏 | 两个 gzip 成员分别存 A、B，期望 AB。另测 zstd／LZ4 无长度帧、可跳过帧、合法 xz 填充、截断的第二成员、损坏校验、任意尾缀及伪 zlib 头。对字典向量分别给出正确、缺失和错误的字典。 |
| 内存与取消 | 分别降低两个 GUC，验证未知长度高放大输入、跨帧累计、超窗、过大 xz 字典、编码高级别都有界结束。测输出峰值与工作区峰值，新会话和复用会话各跑一次。用总解码量约 1 GiB 的合法长任务，在第二会话调用 `pg_cancel_backend`，并单测 `statement_timeout`，两种取消都须在 1 秒内生效。可分行或在越过单值上限前取消。 |
| 稳定性与权限 | 每个解码及元数据入口用 libFuzzer 配 ASan、UBSan 各累计至少 24 小时，无崩溃、越界或挂死。中断后用 Valgrind 或等价工具查泄漏。并行扫描与串行结果一致。普通角色安装、schema 所有权、不可重定位、GUC 拒绝提额及安装脚本审计均通过，才可标 `trusted`。 |
| 函数属性与持久化 | 对照上表核查 `pg_proc.provolatile`。编码函数的表达式索引和 `GENERATED ALWAYS AS (…) STORED` DDL 应被拒绝，固定帧头函数的索引应能建立。用两种受支持的库构建重读同批旧帧，比较明文及头部函数的值、NULL 和错误。预备解压查询在降低限额后重新执行应报 `54000`。 |
| 性能与升级 | 相同配置下与旧扩展的吞吐偏差目标为 ±5%，回退超过 5% 不通过，提速超过 5% 记录实测值。1 MiB 输入用时相对直接调用同库的开销目标 ≤10%。在计划支持的平台逐一做全新安装、备份恢复、扩展升级及 PG 15 → 19 的 `pg_upgrade`，用旧压缩列和原字典还原明文，核对 SQL 目录。 |

实现后，下列语句可检查拼接结果和尾缀策略。第二个查询应报 `XX001`。

```sql
SELECT zlib.decompress_text(zlib.compress('A'::text, 'gzip') ||
                            zlib.compress('B'::text, 'gzip')) = 'AB';
SELECT zlib.decompress(zlib.compress('A'::text, 'gzip') || decode('00', 'hex'));
```

## 待决事项 {#open-questions}

- **默认方法与资源额度。** 当前 SQL 已选 zstd 级别 3。0.x 冻结前用 HTTP 互通、短 JSON 和冷归档的耗时、压缩比、峰值内存复核这个默认值。逐库测量两项 256 MiB 的覆盖范围，记录被拒的高级别和平台。
- **flate 旧名。** 以旧版应用调用、公开字典向量和同库差分决定是否随首版默认安装。任何缺口须列明，对已存 raw 数据始终提供显式方法。[旧接口与迁移](/zh/spec/archive/pg_zlib/compatibility/)
- **后续格式与 API。** Brotli／Snappy 先证明目标发行版可分发且解码受限。pglz 先冻结字节序、长度及不可压缩值的编码。聚合须证明有界、可取消且顺序可重现。安装脚本和 1.0 后的升级保留已发布的参数与返回类型，新能力另行增加。[构建与候选 API](/zh/spec/archive/pg_zlib/engineering/#candidates)
