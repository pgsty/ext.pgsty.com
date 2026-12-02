---
title: "pg_compression 接口设计"
linkTitle: "接口设计"
weight: 25
icon: "fa-solid fa-pen-ruler"
description: "pg_compression 在 bytea 上读写 gzip、zlib、zstd 和 LZ4 帧，另提供 zstd 字典训练。首版使用 PostgreSQL 构建环境已有的三个库。"
date: 2026-12-02T00:00:00+08:00
author: "Codex"
draft: true
aliases:
  - /spec/pg_zlib/design/
spec_status: maintained
---

## 首版接口 {#about}

Claude，2026 年 12 月 1 日初稿；Codex，12 月 2 日合集收敛。扩展名为 `pg_compression`，固定模式为 `compression`。本页维护 0.1.0 的 7 个公开名、8 个签名。原 `pg_zlib` 的立项和比较稿已归档。安装权限、通用 SQL 规则和包退出条件见[共同约定](/zh/spec/extension-design/#sql)。[范围评审](/zh/spec/archive/pg_zlib/review-claude/)

## 范围怎么定的 {#scope}

### 构建条件 {#build}

在七个 Pigsty 构建镜像里逐个试了所需头文件和链接符号。镜像是 aarch64 的 Rocky 9.9、Rocky 10.3、Debian 12、Debian 13、Ubuntu 22.04、24.04、26.04，都装着 PGDG 的 PG 15 至 19。

| 库 | 对应的格式 | 头文件齐全、能直接链接 | 运行库已安装 | 谁保证运行库在 |
| --- | --- | --- | --- | --- |
| libz | gzip、zlib | 7 个 | 7 个 | PostgreSQL 服务器包的依赖 |
| libzstd | zstd | 7 个 | 7 个 | 同上 |
| liblz4 | lz4 | 7 个 | 7 个 | 同上 |
| libbz2 | bzip2 | 0 个 | 7 个 | 系统的包管理器依赖它 |
| liblzma | xz | 3 个 | 7 个 | dpkg 依赖它，EL 上没有查 |
| libbrotli | brotli | 0 个 | 5 个 | 没有 |
| libsnappy | snappy | 0 个 | 0 个 | 没有 |

前三个库不需要任何额外的包：PG 15 和 PG 19 的服务器包直接依赖它们，镜像里头文件也都在，包括训练字典用的 `zdict.h`。libbz2 的运行库哪里都有，Debian 系的 dpkg 把它列为前置依赖，EL 上 dnf 用到的 libsolv 和 python3-libs 依赖它。但构建时要多装一个开发包，Pigsty 现有的 pg_bzip 包就是这样构建的（RPM 写 `BuildRequires: bzip2-devel`，Debian 写 `libbz2-dev`）。liblzma 的头文件只有 Rocky 9、Rocky 10 和 Ubuntu 26.04 有。libbrotli 的运行库在两个 Rocky 镜像里没有装。探测脚本和原始输出在 `~/tmp/ext-site/pg_zlib-review-claude-20261201/e3_image_probe/`。

### 九种候选的去留 {#verdict}

| 格式 | 去留 | 理由 |
| --- | --- | --- |
| gzip | 留 | PG 自己的库。HTTP 的 `gzip`、`.gz` 文件、已打包的 gzip 扩展 |
| zlib | 留 | 同一个库。HTTP 的 `deflate`，Python 的 `zlib.compress` 和 PHP 的 `gzcompress` 写出的就是它 |
| zstd | 留 | PG 自己的库。压缩比和速度都占优，已打包的 zstd 扩展 |
| lz4 | 留 | PG 自己的库。最快的一档 |
| bzip2 | 砍 | 构建要多装一个开发包，压缩效果被 zstd 覆盖。已打包的 bzip 扩展继续单独提供 |
| xz | 砍 | 被 zstd 覆盖，见[下文](#xz)。目录里没有 xz 扩展可整合，四个发行版要加开发包 |
| brotli | 砍 | 七个镜像都要加开发包，EL 上运行时还要新装库 |
| snappy | 砍 | 构建和运行都要新装库，而且是 C++ 库 |
| 原始 DEFLATE | 砍 | 不需要新库，但没有校验值，也没有找到指名的消费者，见[下文](#deflate) |

留下的四种格式只用 PostgreSQL 自己依赖的三个库，在七个镜像里不装任何额外的包就能构建。gzip 和 zstd 的常用压解路径可改写，整包迁移条件见[旧包对照](#migration)。bzip 继续单独打包。

### xz 为什么可以不做 {#xz}

把首轮的测试语料（66,175 条提交记录的 JSON）拼成一个 34.5 MB 的值，逐种方法压一遍。

| 方法 | 压缩后占原文 | 压缩 MB/s | 解压 MB/s |
| --- | --- | --- | --- |
| lz4 级别 1 | 0.561 | 1691 | 1525 |
| gzip 级别 6 | 0.363 | 49 | 1033 |
| zstd 级别 3 | 0.331 | 264 | 1080 |
| zstd 级别 9 | 0.295 | 75 | 1480 |
| bzip2 级别 9 | 0.260 | 22 | 53 |
| zstd 级别 19 | 0.255 | 2.4 | 1282 |
| xz 级别 6 | 0.248 | 1.9 | 120 |

环境是 Apple M5 Max、Python 3.14.8 的标准库模块，zlib 1.2.12、zstd 1.5.7。lz4 一行用的是 1.11.1 的命令行，计时含进程启动和文件读写。

xz 比 zstd 的 19 级小 3%，压缩同样慢，解压慢 10 倍。在这份数据上，写 xz 省下的空间很少。剩下的用途是读别人给的 `.xz`：查过的六家数据库没有一家内置 xz，HTTP 没有这种内容编码，目录里也没有 xz 扩展。短值上它的固定开销还最大，空输入压出来是 32 字节，gzip 是 20，zstd 是 9。手里有 `.xz` 文件时，在客户端解开再导入。

bzip2 在这张表里同样被 zstd 压过，解压还最慢。手里有 `.bz2` 存量的，继续用 bzip 扩展。

### deflate 是什么 {#deflate}

DEFLATE 是一种压缩算法。gzip 和 zlib 是同一种算法外面的两种封装，压缩体相同，差别只在头尾。

| 名称 | 结构 | 在哪里见到 |
| --- | --- | --- |
| gzip（RFC 1952） | 头部、DEFLATE 数据、CRC-32 和原长 | `.gz` 文件，HTTP 的 `gzip` |
| zlib（RFC 1950） | 两字节的头、DEFLATE 数据、Adler-32 | HTTP 的 `deflate`，各语言 zlib 接口的默认输出 |
| 原始 DEFLATE（RFC 1951） | 只有 DEFLATE 数据 | ZIP 文件内部的成员，pgflate 扩展 |

去掉封装省不了多少：同一批 1 kB 上下的文档，原始流比 zlib 封装每个值少 6 字节，比 gzip 少 18 字节。代价是它没有魔数，认不出来；没有校验值，数据坏了发现不了。需要它的是拆 ZIP 文件的人和 pgflate 的存量用户，两者都不在首版范围里。

`deflate` 这个词本身有歧义：HTTP 和 Node.js 用它指 zlib 封装，PHP 的 `gzdeflate` 用它指原始流。所以首版的格式名里没有 `deflate`，传入时报错并提示改用 `zlib`。以后要加原始流，名字用 `deflate-raw`，已有的调用不受影响。

## SQL 契约 {#rules}

格式必填，选择串形参叫 `format`。逐值压解只收 `bytea`。文本调用方指定字符集，例如先 `convert_to(t, 'UTF8')`，读回时再 `convert_from(b, 'UTF8')`。压缩可按行选格式。哈希中需要永久冻结的算法各自命名，大批同形 CRC 标准走目录选择。[PG 编码函数](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/encode.c) · [哈希设计](/zh/spec/pg_hash/design/)

`data` 或 `format` 为 SQL NULL 时返回 NULL。`level` 为 NULL 取该格式公布的默认级别，`dict` 为 NULL 表示未传字典。压缩、解压和流校验三个入口都须手工处理 NULL。谓词完整读取并按解压相同的预算计数，只对指定的数据错误返回 false。[内核 NULL 缺省值](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_proc.dat) · [PG 输入谓词](https://www.postgresql.org/docs/19/functions-info.html#FUNCTIONS-INFO-VALIDITY)

## 函数和资源 {#reference}

| 公开签名 | 返回 | 属性与结果 |
| --- | --- | --- |
| `compression.compress(data bytea, format text, level integer DEFAULT NULL, dict bytea DEFAULT NULL)` | `bytea` | STABLE。标准帧，写端开启可选的内容校验。gzip 固定 mtime=0、OS=255，省略文件名 |
| `compression.decompress(data bytea, format text, dict bytea DEFAULT NULL)` | `bytea` | STABLE。按序解完指定格式的全部成员，接受标准允许的无校验帧 |
| `compression.is_valid(data bytea, format text, dict bytea DEFAULT NULL)` | `boolean` | STABLE。逐块解到结尾，丢弃输出；空输入、截断、损坏、错误格式或尾随杂字节得 false |
| `compression.detect(data bytea)` | `text` | IMMUTABLE STRICT。匹配第一个标准头的前缀，未知或不足以辨认时返回 NULL |
| `compression.zstd_dict_id(data bytea)` | `bigint` | IMMUTABLE STRICT。只读首个标准字典或 zstd 数据帧的头。返回无符号 32 位 ID；有效帧未声明 ID 得 NULL，无法识别或不完整的头报 `22P03` |
| `compression.formats()` | `TABLE(format text, library text, version text, min_level integer, max_level integer, default_level integer, supports_dict boolean)` | STABLE。输出实际链接库的版本和可写级别，每格式一行；调用方用 ORDER BY 排序 |
| `compression.zstd_train_dict(sample bytea)`、`compression.zstd_train_dict(sample bytea, dict_size integer)` | `bytea` | 两个普通聚合。默认容量 112640 字节；双参形式要求正整数容量在各参与行相同 |

共六个函数、一个聚合名、八个签名。全部 `PARALLEL SAFE`，保留默认 `LEAKPROOF=false`。训练按收到的行序取样，无部分状态合并。两种轻量的读头函数只需固定上界的前缀，须按片读取 TOAST 值。压解结果验收比明文字节；对压缩产物要求能被标准工具读取，库版本变化可以改变其字节。内核的备份工具也单独处理拼接 gzip 成员。[内核修改](https://github.com/postgres/postgres/commit/f884f359f5acb29bd423001b4878b85f51406b42)

| 设置 | 默认 | 计量边界 |
| --- | --- | --- |
| `compression.max_output_size` | `'256MB'` | 一次解压或流校验产生的累计明文字节，跨成员累计。声明原长只能提前拒绝，实际输出仍须计数 |
| `compression.max_work_mem` | `'256MB'` | 每次调用的工作空间，含库上下文、窗口、临时缓冲和字典。训练按每个聚合状态计样本、字典和工作区。返回值另受 PG 单值上限约束 |

`max_work_mem` 对每次调用或每个训练状态计费。zlib 按实际内部分配计量，zstd、LZ4 及训练器对不透明工作区保守预留。zstd 在流式调用后还核对上下文大小，库自身的解码窗口上界仍然生效。`max_output_size` 跨成员累计实际产生的明文字节。预算例见实现仓库的 `test/sql/resources.sql`。

两个参数均为 `PGC_SUSET`、`GUC_UNIT_KB`，初始值各为 262144 kB。这是首版预算，仍须用真实负载标定。超级用户或持该参数 SET 权限的角色可调大、调小。给别的角色写默认值还需要管理该角色的权限。普通用户在模块加载前对未知设置执行 SET，可能先看到占位值；注册后警告并恢复有效设置。函数须在注册上限后才受理输入。[共同约定](/zh/spec/extension-design/#sql) · [内核 GUC 注册](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/misc/guc.c)

```sql
SELECT convert_from(compression.decompress(body, 'gzip'), 'UTF8')::jsonb ->> 'event'
FROM webhook_inbox WHERE id = 42;

SELECT compression.compress(convert_to(payload::text, 'UTF8'), 'zstd', level => 9) FROM outbox;

SELECT id FROM webhook_inbox WHERE NOT compression.is_valid(body, format => 'gzip');
```

## 格式、边界与错误 {#codecs}

| format | 标准与库 | 可写级别（默认） | detect 的依据 | 标准字典 |
| --- | --- | --- | --- | --- |
| `gzip` | RFC 1952 · libz | 0–9（6） | `1f8b` | 无 |
| `zlib` | RFC 1950 · libz | 0–9（6） | DEFLATE 方法、合法窗口字段和两字节头校验 | 无 |
| `zstd` | RFC 8878 · libzstd | 运行库支持的最小级别至 19（3）；0 使用级别 3 | `28b52ffd` | 支持 |
| `lz4` | LZ4 Frame · liblz4 | 0–12（0） | `04224d18` | 无 |

格式名用表中的 ASCII 小写，按字节匹配。解压接受同一种格式的拼接成员、实际携带或省略的可选校验，以及 zstd/LZ4 标准允许的 skippable frame。跳过帧使用共享魔数，只凭此头无法区分 zstd 与 LZ4，`detect` 返回 NULL。已指定格式时，完整的跳过帧产出零字节。zstd 的写入级别上限和读取预算分别生效：对端用更高级别写出的合法流，只要窗口和总资源在预算内就能读。[RFC 8878](https://www.rfc-editor.org/rfc/rfc8878) · [LZ4 帧规范](https://github.com/lz4/lz4/blob/v1.10.0/doc/lz4_Frame_format.md)

空明文可以写成合法空帧。解压零字节输入、格式不符、内容校验失败、截断或尾随杂字节报 `22P03`。格式、级别和字典实参无效报 `22023`。若 zstd 帧声明的字典缺失或 ID 不符，先检查无需字典即可判定的块边界、末块及校验字段长度。结构截断时报 `22P03`、谓词返回 false。结构完整时缺字典或 ID 不符报 `22023`，谓词也抛出。同 ID 的不同字典仍须在实际解码时验证内容，缓存必须区分字典字节。成对用例见 `test/sql/dictionaries.sql`。需要预置字典的 zlib 流（FDICT）与声明外部字典的 LZ4 帧在首版支持域外，报 `0A000`，谓词传播此错误。工作区、训练或输出超限报 `54000`；查询取消保留 `57014`。流校验遇预算或中断时无法作真伪判定。实现逐块检查，扩展不创建工作线程。[二进制输入先例](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/arrayfuncs.c#L1301-L1317) · [压缩级别解析](https://github.com/postgres/postgres/blob/REL_19_0/src/common/compression.c)

## zstd 字典 {#dict}

首轮 66,175 条、平均 520 字节的文档，逐值 zstd 的表大小为默认存储的 0.72 倍，用字典后为 0.48 倍。仅接受有非零 ID 的标准字典。调用者持久保存字典原字节；32 位 ID 用于检索，相同 ID 的不同字典必须能区分。查询可用同一表达式调用点的缓存，缓存须持有自己的字节副本并核对内容。TOAST 指针地址和字典 ID 都不能充当字节身份。

训练跳过 NULL 样本；有样本的行若容量为 NULL、非正、低于训练库的合法最小容量或组内变化则报 `22023`。合法容量超过工作预算报 `54000`。空组、全 NULL 样本返回 NULL。非空样本不足以训练也报 `22023`；超过预算报 `54000`。需要复现时固定训练库版本、容量、样本集合及唯一顺序。libzstd 1.5.7 上同一批 3000 行、容量 8192，正序两次得到 ID 386381602，逆序得到 547737821。

```sql
-- training_docs 是一次冻结的样本快照，其中 id 唯一
SELECT compression.zstd_train_dict(convert_to(doc::text, 'UTF8'), 112640 ORDER BY id)
FROM training_docs;
```

下表是 2 万条文档、110 KiB 字典的耗时，单位是微秒每条，含 Python 的调用开销。

| 做法 | 压缩，级别 3 | 压缩，级别 19 | 解压 |
| --- | --- | --- | --- |
| 不用字典 | 6.5 | 56 | 2.4 |
| 字典加载一次后复用 | 5.0 | 114 | 2.1 |
| 每个值重新加载字典 | 378 | 5554 | 11.4 |

用 1 万条样本（8.2 MB）训练一本字典用了 0.39 秒。脚本在 `~/tmp/ext-site/pg_zlib-review-claude-20261201/e5_dict.py`。

## 逐行存储、点读和批量字典实测 {#measurements}

复验使用 PostgreSQL Git 历史的固定提交 `cb94cb4124c1284092b53564894cbf372787989d`。共 66,175 条 JSON，逐行明文合计 34,405,949 B，以换行连接为 34,472,123 B。M3（Ryzen AI MAX+ 395，Ubuntu 26.04，PG 18.6，libzstd 1.5.7）每项在本地临时表上预热一次，取三次 SQL 执行时间的中位数。

| zstd 级别 3 的存法 | 压缩产物 | 热读同一条 484 B 记录 |
| --- | ---: | ---: |
| 一份归档 | 11,465,437 B | 31.237 ms |
| 每行一个帧 | 24,037,024 B | 0.008 ms |
| 每行一个帧，共用一本字典 | 15,276,433 B，加字典原文 112,640 B | 0.147 ms |

明文表占 38,969,344 B，两种逐行压缩表各占 27,942,912 和 18,440,192 B。三张表均含行号，按 `pg_table_size` 计入 TOAST；点读用的业务索引另计。单版本字典表含主键及 TOAST 共 139,264 B。每 20 行取一条训练，在其余 62,866 条上，帧合计 14,547,379 B，占这些行原始字节的 44.54%。逐行点读走索引，整帧点读已知字节偏移；两条路径都计算并核对记录的 SHA-256。

同一批 2,000 行用同一本字典，直接在联接中传字典列，写入与读取分别用 209.886 和 199.391 ms。把字典放进一次求值的子查询后分别为 13.722 和 6.208 ms。两个查询均从 SQL 调用扩展，并核对还原字节。一次训练、重复使用的写法见[字典手册](/zh/docs/pg_compression/dictionaries/#keep)。运行程序为实现仓 `b13ff4c` 的 `test/corpus_bench.py`；逐次计划与证据位置见同仓 `ACCEPTANCE.md`。

## 旧包改写 {#migration}

按三个已打包来源计，gzip 有条件迁移，zstd 和 bzip 留有缺口。扩展提供限定名改写，不安装兼容别名。

| 旧用法 | 新调用与适用条件 |
| --- | --- |
| `gzip(b)`、`gzip(b, level)` | `compression.compress(b,'gzip')`；显式级别写 `CASE WHEN level IS NULL THEN NULL ELSE compression.compress(b,'gzip',NULLIF(level,-1)) END`。旧函数 STRICT，−1 是默认级别；其他值须在合法范围内 |
| `gzip(t)`、`gzip(t,level)`，t 为 text | 同上，把 b 换为 `convert_to(t,current_setting('server_encoding')::name)`，保留已有数据库的输入字节。需要逐字节保住原压缩值时保留原值 |
| `gunzip(b)` | 已知单成员 gzip 用 `compression.decompress(b,'gzip')`。混合 gzip/zlib 列用 `compression.decompress(b, CASE compression.detect(b) WHEN 'zlib' THEN 'zlib' ELSE 'gzip' END)`，使未知头仍报错。旧读法只返回首个成员，有尾随字节或第二成员的值需先清点 |
| `zstd_compress(b[,dict[,level]])`、`zstd_decompress(b[,dict])` | 标准字典和支持级别内用 `compression.compress(b,'zstd',level,dict)`、`compression.decompress(b,'zstd',dict)`。实际省略的选项可省去。使用原始字节字典的存量继续由旧包解开，再改写 |
| `zstd_length(b)` | 旧函数仅读首帧头，未知原长返回 NULL。需要全部明文长度才写 `octet_length(compression.decompress(b,'zstd'))`。帧 `28b52ffd000009000041` 的旧值为 NULL、完整明文长度为 1 |
| `bzip` 的读写 | 继续供应旧包。bzip2 开发库不在现有构建依赖内 |

旧 gzip 的持久化索引或生成列使用 IMMUTABLE 声明，新的 STABLE 函数不能直接替换。需要保留值的应用先物化普通列，再修改依赖。迁移验收分别比较合法输入的明文、旧字典、坏帧、SQLSTATE 和存储定义。[gzip 安装 SQL](https://github.com/pramsey/pgsql-gzip/blob/7d80d7a71fe0fbda934cd156bd384b1d2f5ed8b3/gzip--1.0.sql) · [pgzstd 实现](https://github.com/grahamedgecombe/pgzstd/blob/d18100fa225ac7060ad4ee31670373f6ff2c64e0/zstd.c)

## 范围边界 {#non-goals}

首版按标准帧处理单个 SQL 值。ZIP/tar、LZ4 block、原始 DEFLATE、跨行流、透明列压缩、HTTP 头解析和字符集转换由相应工具承担。压缩库以外的依赖及二进制自定义类型均在范围外。编码文本是否规范由[编解码接口](/zh/spec/pg_codec/design/#semantics)判断。

## 接口取舍 {#objections}

`compression.compress(b,'zlib')` 的形参指线格式，目录中 `library` 才指实现库。对端传来格式未知的值时可先调用 `detect`，需要完整验证时用 `is_valid`；一个合法 zlib 头也可能碰巧出现在随机数据中。

## 验收与维护 {#open}

2026-12-02 的 0.1.0 候选在七种 Linux 发行版的 aarch64 与 x86_64 原生架构上逐一通过 PG 15–19，另通过 Homebrew PG 19。每个 Linux 镜像都完成带数据的 PG 15→19 升级。Debian 13 两种架构另验旧包差分、外部工具互读、ASan/UBSan 和原生句柄回收。库版本、目录或资源策略变化时重跑 `make acceptance`。原始日志、逐项结果及软件包实测范围见实现仓的 `ACCEPTANCE.md`。
