---
title: "四个扩展的共同设计约定"
linkTitle: "共同设计约定"
description: "pg_compression、pg_codec、pg_hash 和 pg_agg 各自安装和发布。四者共用 SQL 命名、字节、错误和资源契约。旧扩展按整包验收结果退役。"
date: 2026-12-02T00:00:00+08:00
author: "Codex"
weight: 90
icon: "fa-solid fa-ruler-combined"
draft: true
spec_status: maintained
---

## 调研范围 {#scope}

Codex，2026 年 12 月 2 日收敛。起点是 @Ron 的《PGSTY 扩展合集 PRD》和压缩 PRD。固定目录快照含 2,818 个来源，母稿挑出 26 个已打包项目，其中压缩 3、编解码 5、哈希 2、聚合 11、JSON 5。本轮前四组合计 21 个。JSON 收缩后只剩 pg_json_diff 的补丁与差异这一组用途，可在原项目交付。jq 需要单独的执行引擎，完整 Schema 校验也有独立实现，五个 JSON 包继续供应。[目录快照](https://github.com/pgsty/pgext/blob/23340ed9d2f92cf046e0c2427988a0c821437983/db/universe.csv)

**首版准入。** 能用普通 SQL 类型上的函数或普通聚合表达，结果能用公开向量、标准或参考 SQL 核对，在主要发行版用 PostgreSQL 已链接的库和既有构建包即可构建。过了这些条件，再看有无具体消费者，或实现是否轻量、能复用什么。新建磁盘类型、运算符、索引、hook、后台进程、预加载和专用窗口函数均在范围外。普通聚合可用于 `OVER`。编码首版虽没有可整包退出的来源，却能服务独立的 Base32 密钥、Base58 字节、表单字段和已发短码对端，按这条准入规则保留。迁走几类用法、撤下几个包分别计数。

2026-05-09 的 Pigsty 仓库快照中，`lower_quantile` 有 4,514 次原始包事件，过滤后 3,142 次，排第 23。`pgsql-func` 是 Pigsty 的包组别名，包含该包及数十个其他包。走 PGDG 源的下载也不全在这个样本里。2026-05-20 的 511 项文档样本中，zstd、gzip 的人工页面浏览量分别为 330、322，排名 18、20。这些数据能用来寻找用户访谈对象。调整首版优先级还要有实际调用、存量数据或具名对端。原始 CSV 位于 `~/pgsty/cdnstat/analysis/` 下的 `repo-pigsty-cc-pgext-downloads/20260509-pkg-ranking-comparison.csv` 和 `pigsty-cc-ext-pageviews/20260520-ext-popularity-full.csv`。

## 安装与命名 {#installation}

| SQL 扩展名 | 固定模式 | 当前实现 | 现行工程规格 |
| --- | --- | --- | --- |
| `pg_compression` | `compression` | 0.1.0，7 名 / 8 签名，含 zstd 字典训练 | [压缩帧与字典](/zh/spec/pg_compression/design/) |
| `pg_codec` | `codec` | 0.1.0，11 名 / 11 签名 | [编码与短码](/zh/spec/pg_codec/design/) |
| `pg_hash` | `hash` | 0.1.0，25 名 / 57 签名 | [稳定哈希与兼容值](/zh/spec/pg_hash/design/) |
| `pg_agg` | `agg` | 0.6.0，60 名 / 83 签名，六环齐备 | [函数合同](/zh/spec/pg_agg/api/) · [架构与性能门槛](/zh/spec/pg_agg/architecture/) |

**2026-12-02，@Ron 的发行与命名裁决。** PGSTY 自行决定发行版中每个扩展名对应的实现。聚合恢复工作名 `pg_agg`，安装名与日常使用的 `agg` 一致。第三方同名项目与本实现各自独立，同一 PostgreSQL 安装只能提供其中一份同名 control 文件。压缩采用类别名 `pg_compression`，四种线格式中的 `zlib` 只表示一种封装。编码采用 `pg_codec`，覆盖进制、百分号与短码的可逆表示。

正式 SQL 接口采用模式限定名。字节编解码用 `codec.encode`、`codec.decode`，流和文本谓词分别用 `compression.is_valid`、`codec.is_valid`，目录用 `compression.formats()`、`hash.crc_algorithms()`。限定名已说明对象类别，调用者可以复用熟悉的动词。固定 CRC 模型继续通过 `hash.crc(data, algorithm)` 选择，PG 18 起内置的 `pg_catalog.crc32(bytea)`、`crc32c(bytea)` 仍由内核提供。给它们增设同名文本重载会让未定类型常量按不同字节计算。历史稿及横评保留原名供追溯。[已有 control 文件](https://github.com/mikeizbicki/pg_agg/blob/c64ecaee6441b73b7e2ed3bbb7c56b868a789e72/pg_agg.control) · [内核扩展目录](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_extension.h#L60-L64)

各 control 文件显式设置 `schema` 和 `relocatable = false`。示例和持久化定义使用限定名，如 `compression.compress(...)`。遇到同名业务 schema 时，安装前须核对其属主、`CREATE` 授权和对象冲突。[扩展控制文件](https://www.postgresql.org/docs/19/extend-extensions.html)

四个 control 都设置 `trusted = true`。通过安装与升级脚本审查后，具有当前数据库 `CREATE` 权限的角色即可安装。由此路径安装时，调用者拥有扩展对象，C 函数等成员默认归引导超级用户。验收覆盖全新安装、已有同名对象时的安全失败、普通调用者可用的接口，以及资源上限的修改权限。[CREATE EXTENSION](https://www.postgresql.org/docs/19/sql-createextension.html)

在 PostgreSQL 18.7 的空库中，用只有数据库 `CREATE` 权限的角色安装一个固定 schema 的 trusted 测试扩展。自动创建的 schema 归安装者，另一业务角色默认有函数的 `EXECUTE` 权限，却没有 schema 的 `USAGE` 权限。多用户部署可由 DBA 预建并持有 schema，向使用者授予 `USAGE`，将 `CREATE` 留给管理角色。验收时由独立业务角色实际调用函数。[Schema 权限](https://www.postgresql.org/docs/19/ddl-schemas.html#DDL-SCHEMAS-PRIV)

## SQL 契约 {#sql}

- **对象与名字。** PG 15–19 安装相同的成员和签名。示例、改写和持久化定义使用模式限定名。同一模式内检查重复签名、默认参数和重载歧义。跨模式允许同名，未限定调用遵循 PostgreSQL 的搜索路径和类型解析；需要内核实现时写明 `pg_catalog`。同一函数内的合法重载按 PG 规则解析，哈希的字节常量应显式写 `::bytea`。首版合并检查覆盖搜索路径排列、未知字面量、绑定参数、最短调用与命名实参。普通聚合分组时按位置调用，写成窗口时可使用已声明的形参名。[解析规则](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c#L1334-L1447) · [聚合调用语法](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/syntax.sgml#L2765-L2770)
- **分派与类型。** 数据在前，随后是逐行伴随值或密钥、必填选择项、可选修饰项。线格式用 `format`，标准算法目录用 `algorithm`。需独立冻结的算法各自命名。算法、格式、估计口径必须显式。种子与调节项可有已公布的默认值。分桶和有界维度用 `integer`，计数结果及类似 `LIMIT` 的前 N 行用 `bigint`。哈希按结果宽度返回数值或规范字节，不另设显示格式变体。[内核函数目录](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_proc.dat)
- **字节与相等。** `bytea` 是字节定义。哈希的 `text` 便捷入口按数据库编码取字节，这是 Ron 已确认的决定。跨库指纹应显式转码后传 `bytea`。文本协议按协议转码。规范编码逐字节比较，聚合按输入类型和调用的排序规则比较。每个接口声明应比对明文字节、精确位型、顺序或数值误差，并注明参照版本。[内核 md5(text)](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/cryptohashfuncs.c#L34-L49) · [字符集转换](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/mb/mbutils.c#L510-L558)
- **NULL。** 必填标量实参为 SQL NULL 时传播 NULL。只有每个显式 NULL 都应传播时才标 `STRICT`。若 `DEFAULT NULL` 表示采用格式默认值或省略字典，函数必须自行处理。聚合用不同元数表达可选项，分别规定参与的行、空组及胜出的 NULL 载荷。[内核目录中的 pg_stat_reset_shared](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_proc.dat#L6214-L6220)
- **错误与谓词。** 未知格式、错误选项及普通编码中的非法字符用 `22023`。沿用类型文本输入或内核 escape 语义的路径可报 `22P02`，字符集非法序列用 `22021`，目标编码表示不了字符时沿用 `22P05`，外部二进制坏帧用 `22P03`。服务端存储损坏仍由内核报 `XX001`。谓词仅把指定的数据错误转换成 false。参数不合法、超限 `54000`、取消 `57014` 照常报错。首版没有 `try_decode` 或 `try_decompress`。[内核编码错误](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/encode.c) · [二进制输入先例](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/arrayfuncs.c#L1301-L1317)
- **易变性与资源。** 依赖运行库版本、字符集转换目录，或必须按当前会话预算判断能否执行的标量标 `STABLE`。纯参数运算可标 `IMMUTABLE`。分别审查 worker 执行、部分状态合并、序列化及逆转移。预算单位按 `GUC_UNIT_KB`，设置值写成 `'256MB'`。按需加载的 `PGC_SUSET` 允许超级用户或持参数 SET 权限者双向调节。角色默认、每次调用和每个状态的预算分别验收。[内核 GUC 单位](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/misc/guc.c#L123-L156) · [聚合接口](https://www.postgresql.org/docs/19/xaggr.html)
- **旧值与退役。** 新入口按现行契约命名。已存哈希、短码、字典和行内类型逐项给出能重算或继续读取的路径。每个旧包分别验值、SQL 类型、NULL、错误、持久化对象和备份恢复，再作退出决定。

## 合集验证 {#contract-checks}

第 0 环时期的短名复验在 Debian 13 aarch64 与 x86_64（Apple Silicon 上模拟运行）的 PG 15.20、16.16、17.12、18.7、19.0 上从源码安装全部四个扩展。首版逐库核对压缩 8、编码 11、哈希 57、聚合 11 个公开签名，合计 87 个。每库在 326 种搜索路径下执行限定名、CRC 对照与第 0 环聚合，随后备份恢复含压缩值和持久视图的数据库，再次运行同一组断言。Homebrew PG 19.0 也通过四库回归及同库调用。联合用例在 `pg_codec/test/collection.sql`，从该仓库运行 `PGDATABASE=测试库 make collection-test`。

2026-12-02 以四仓当前实现逐一重建 Debian 13 arm64 的 PG 15.20、16.16、17.12、18.7、19.0。每版从扩展成员目录数得 103 个模式限定名称、159 个公开签名，其中聚合 53 个（压缩训练 2 个、`pg_agg` 51 个）。五个库各通过 `pg_codec/test/collection.sql` 的 326 种搜索路径。该套件抽查跨模式调用，全部接口的逐值验收见各实现仓库的 `ACCEPTANCE.md`。`compression.is_valid` 和 `codec.is_valid` 各自占一个限定名称。

M1 保留了短名复验的 `~/tmp/ext-api-Kde0eyPQ/`、聚合六环最终证据 `~/tmp/pg-agg-rings-J1SOkKKl/` 及本次五版目录和勘误复测的 `~/tmp/ext-site/myext-spec-review.sRVXAHky/`。压缩、编码、哈希三个早期账本各自引用的 `~/tmp/ext-site/pg_*-dev/` 原始目录在本次核对的 M1 上均未找到。对应测试、固定输入来源和结果摘要仍在各仓库，可从 `make acceptance` 重新取证。

以下数据记录采用长名的上一版规格，仅作历史对照。2026-12-02 在独立 PG 18.7 库安装了 159 个返回 NULL 的同签名桩：压缩 8、编码 11、哈希 57、聚合六环 83。其中首版为 87 个签名。聚合首版按原有效架构的元数和类型展开为 11 个，早期横评误计为 12；按键取前 N 行的 `max_by`、`min_by` 重载同在第 1 环。326 种搜索路径 × 3,381 种调用共 1,102,206 次解析，未出现同一写法随路径改变而成功绑定到另一对象的情况。覆盖旧稿 242 种反例、具名参数、绑定参数、带类型及未定类型的实参。另查 PG 15–19 五个发布标签的函数目录和系统函数 SQL，该版四家合计 103 个公开名均未与所查系统函数重名；PG 18.7 为实际运行版本。

PG 18.7 的按需加载 C 模块实测：有角色管理权的账号可以改目标角色的 `work_mem`，取得 `GRANT SET ON PARAMETER` 后才能为该角色设置受限上限。无参数权限的账号在加载前 SET 出现的占位值，到首次加载会告警并恢复授权默认值。另将预算从 256 MB 调低到 32 MB，重跑已准备的 64 MB 常量调用，误标 IMMUTABLE 的函数复用了旧值，STABLE 的函数重新检查并报 `54000`。PG 15 与 PG 16 起的角色管理授权条件有别，部署须按目标主版本配置。[PG 参数权限](https://www.postgresql.org/docs/19/sql-grant.html) · [内核关于准备语句与易变性的说明](https://www.postgresql.org/docs/19/xfunc-volatility.html)

## 旧扩展如何迁移 {#migration}

下表记录聚合第 0 环时的改写范围，按原目录的 21 个已打包项目计，每包只算一次。整包候选要求每类公开用法都有对应路径，条件迁移只对列出的工作负载成立。9 个粗略可迁来源中，gzip 和三个聚合包有语义条件，zstd 和 lower_quantile 各缺一类接口，pg_base58 的错误契约有差异。两个哈希包的所有旧签名都有改写，其中 hashlib 的错误码另有差异。

| 首版 | 整包改写候选 | 有条件迁移，保留包 | 存在缺口，保留包 |
| --- | --- | --- | --- |
| 压缩 3 | — | gzip（成员数、明文字节、级别和持久化表达式） | bzip、zstd（原始字典、首帧头长度） |
| 编码 5 | — | pg_base58（两个入口已有改写，坏字符的错误码改变） | base36、base62（已存类型），url_encode（URI），pg_hashids（二批） |
| 哈希 2 | xxhash（十个旧签名，五个输出须转回 varchar） | hashlib（十九个旧签名可重算小端值；未知算法的错误码改变） | — |
| 聚合 11 | — | first_last_agg、argm、quantile（排序键、NULL 或组内分位参数） | lower_quantile、count_distinct、extra_window_functions、financial、aggs_for_vecs、aggs_for_arrays、weighted_statistics、pg_statkit |

**第 0 环时为 1 个整包改写候选、6 个条件迁移、14 个存在缺口。** 早期横评尚未冻结 pg_base58 的新签名，也低估了 hashlib 的错误差异。pg_base58 0.0.1 解坏串触发 Rust `expect`，pgrx 0.20.1 映射为 `XX000`；hashlib 1.1 找不到算法时调用裸 `elog(ERROR)`，也是 `XX000`。两套新接口均报 `22023`。依赖旧 SQLSTATE 的调用都须改写。xxhash 是唯一整包改写候选。`pg_hash/ACCEPTANCE.md` 已记录 10 条 xxhash 改写的类型、值与 NULL 差分。旧包供应和已有持久依赖仍单独核对。[hashlib 的错误分支](https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/src/pghashlib.c#L141-L147) · [pg_base58 源码](https://github.com/Fell-x27/pg_base58/blob/0acd4422f4dc862eb0f691605a93fbef248cdfc3/src/lib.rs#L6-L14) · [pgrx 错误映射](https://github.com/pgcentralfoundation/pgrx/blob/357d7580436f0b637d81741aa68fdb1a4c3d394d/pgrx-pg-sys/src/submodules/panic.rs#L865-L890)

六环交付后，`count_distinct`、`financial`、`aggs_for_arrays` 新增有条件的改写。按相同的 21 包口径，现为 **1 个整包改写候选、9 个条件迁移、11 个仍有缺口**。实际下架数仍为 0。对应的空组、时间粒度与数组布局见[聚合迁移表](/zh/spec/pg_agg/architecture/#legacy)。

1. **并存安装。** 记录旧扩展版本和安装 schema，另行安装新扩展。用两个限定名对照生产样本，比较值、类型、SQL NULL、错误和命名参数。对压缩值等可互操作但字节表示有条件的格式，使用该栏目的验收标准。
2. **找出依赖。** 用下列查询列出直接依赖，随后检查视图的重写规则、表达式索引、生成列、约束以及使用旧类型的列。另查客户端 SQL 和动态 SQL，这些调用可能没有目录依赖记录。[PostgreSQL 依赖跟踪](https://www.postgresql.org/docs/19/ddl-depend.html)
3. **改写并复核。** 将业务调用和持久化定义改为新 schema 中的函数，按需重建索引、重新计算生成值、校验已有数据。调整 `search_path` 仅影响之后按名称解析的 SQL。已有视图仍引用原函数的 OID。
4. **退出旧扩展。** 仍依赖旧类型或其他专属对象的数据库继续保留旧扩展。迁移完成的数据库先验证备份恢复与回退路径，确认旧对象无业务依赖后再使用 `DROP EXTENSION … RESTRICT`。

### 从未发布的 0.1.0 长名开发版迁移 {#short-name-migration}

新安装直接使用上方命名表。对已经安装长名开发版的数据库，先用旧二进制和原始备份恢复一个副本，在副本中以对象所有者执行下列事务。重命名保留对象 OID，已有视图、表达式索引及生成列表达式会在下一份逻辑备份中按短名导出。客户端 SQL、动态 SQL 和以字符串保存的函数体要单独改写。

```sql
BEGIN;
ALTER FUNCTION codec.bytes_encode(bytea,text,boolean,integer,boolean,text,text,integer) RENAME TO encode;
ALTER FUNCTION codec.bytes_decode(text,text,boolean,boolean,integer,boolean,text,text,integer) RENAME TO decode;
ALTER FUNCTION codec.is_valid_encoded_text(text,text,boolean,boolean,integer,boolean,text,text,integer) RENAME TO is_valid;
ALTER FUNCTION compression.is_valid_stream(bytea,text,bytea) RENAME TO is_valid;
ALTER FUNCTION compression.available_compression_formats() RENAME TO formats;
ALTER FUNCTION hash.available_crc_algorithms() RENAME TO crc_algorithms;
COMMIT;
```

对副本执行 `pg_dump -Fc`。从归档导出 pre-data SQL，将 PGSTY 原型的 `CREATE EXTENSION IF NOT EXISTS pg_aggregates` 和相应的 `COMMENT ON EXTENSION pg_aggregates` 改为 `pg_agg`。在已安装四个新模块的空库依次恢复修订后的 pre-data、归档的 data 和 post-data，再验证依赖对象。PG 19.0 的实测覆盖已有行、六个长函数名、表达式索引、存储生成列和聚合视图。第三方同名 `pg_agg` 的数据库须先区分实现来源。

以 `gzip` 为例，下面的查询也会列出成员之间的直接依赖。视图通常以其 `_RETURN` 重写规则出现在结果中。

```sql
SELECT pg_catalog.pg_describe_object(m.classid, m.objid, m.objsubid) AS old_member,
       pg_catalog.pg_describe_object(d.classid, d.objid, d.objsubid) AS dependent
FROM pg_catalog.pg_extension AS e
JOIN pg_catalog.pg_depend AS m
  ON m.refclassid = 'pg_catalog.pg_extension'::regclass
 AND m.refobjid = e.oid
 AND m.deptype = 'e'
JOIN pg_catalog.pg_depend AS d
  ON d.refclassid = m.classid AND d.refobjid = m.objid
WHERE e.extname = 'gzip'
ORDER BY 1, 2;
```

这个查询已在 PostgreSQL 18.7 的临时库用 `pgcrypto` 验证。切换搜索路径后，新写的 SQL 调用了新 schema 的函数，原有视图仍调用旧函数。另测得同一 schema 下 `f(text)` 与 `f(text, int DEFAULT 0)` 会让 `f('abc')` 报 `42725`。这些是内核行为验证，扩展自身的差分测试列在各栏目中。

## 发布与验收 {#acceptance}

| 项目 | 发布前需留下的证据 |
| --- | --- |
| 平台 | 目标为 PG 15–19，覆盖 Pigsty 支持的 Linux 发行版及 x86_64、aarch64，macOS 验证 Homebrew PostgreSQL。软件包可用性以发布清单为准。按包记录实际通过的组合。 |
| 安装和升级 | 比对全新安装与服务器带数据 `pg_upgrade` 后的函数清单、定义和业务结果。`pg_agg` 另验 0.1.0 至 0.6.0 的五步 `ALTER EXTENSION … UPDATE`。其余三个首版没有已发布的前版升级入口。备份恢复同时检查成员与依赖对象。 |
| 结果与兼容 | 以固定版本上游的 SQL 和回归用例、标准测试向量，以及旧新扩展同库的差分结果为准。对浮点误差、同值排序、压缩字节等例外逐项定义比较方式。 |
| 性能 | 对相同输入复用同一组 SQL、硬件、库版本与会话配置，记录输入规模、延迟或吞吐以及内存峰值。各栏目里的门槛是验收目标，实测结果随版本发布。 |
| 许可 | 四个扩展本体使用 Apache-2.0。逐项核对移植来源与版本，保留宽松许可代码的原始版权和许可，汇入分发材料及 NOTICE。对 GPL、AGPL、LGPL 来源按项目约定隔离重写，只使用公开规范和允许使用的向量。未声明许可的实现也按独立实现处理。 |
| 版本 | 0.x 允许讨论和调整 API。1.0 起公开 SQL 接口只增不删，后续版本提供可测试的升级路径。持久化值依赖的字母表、哈希算法等，按各自规格冻结。 |

## 已交付范围与后续决策 {#roadmap}

压缩已实现四种线格式，编码已实现八项能力，哈希支持按旧算法重算持久化值。聚合六环均已通过本地开发验收，含第 1 环的 `set_agg` 和第 5 环的单数组标量。Hashids 和下表中的新能力仍按后续范围处理。

| 能力边界 | 归属与验收 |
| --- | --- |
| 跨行哈希 | 首版四家均不提供。小输入的有序字节拼接可用 `string_agg(b, ''::bytea ORDER BY k)` 后求摘要，调用方要规定唯一顺序、NULL 和字段边界。`bit_xor` 会把成对重复值抵消，只能用于粗略检查。 |
| 校验位 | 独立的 Luhn 等归哈希下一批，须有实际用例。Base58Check、Bech32 等协议内的校验随编码格式一起交付。 |
| 标识 | 已有标识的可逆表示归编码。命名空间 UUID v3/v5 由 `uuid-ossp` 提供，时钟、随机和序列生成由内核或原项目提供。 |
| CBOR、MessagePack | 两种协议都有 jsonb 无法无损表示的值。通用互转继续用原项目，四家首版均不接手。 |

发行打包、首次公开发布和 Pigsty 模板默认安装另行决定。只有整包迁移、依赖与恢复均有对应证据，目录才可标为由新包取代。
