---
title: "四个扩展合集横评（Gemini）"
linkTitle: "合集横评 · Gemini"
description: "以单一产品标准横评 pg_zlib、pg_codec、pg_hash、pg_agg 四份设计：核查风格统一性、范围标尺、PostgreSQL 内核先例与社区一手讨论，裁决十处接缝并给出替换版 SQL 契约。"
weight: 95
icon: "fa-solid fa-magnifying-glass-chart"
draft: true
spec_status: archived
aliases:
  - /spec/review-collection-gemini/
---

> [!NOTE]
> 本次横评已经结束。最终命名与范围见[共同设计约定](/zh/spec/extension-design/#installation)，下文保留评审者当时的判断。

## 裁决 {#verdict}

2026 年 12 月 1 日 · Gemini。

**裁决：不统一，要先重写共同约定。**

现行[共同设计约定](/zh/spec/extension-design/#sql)在旧签名去留、`22P02`/`XX001` 报错码、窗口函数归属及 `pg_base` 命名上已被四份分稿推翻，四位作者各自补写了局部规则，导致与 `pg_catalog` 重名、跨模式重名、`text` 取字节、可选 `NULL` 语义、自定义 GUC 权限与 `try_` 形态六处直接冲突。范围更未用同一把尺子：原目录 21 个已打包旧包在首版发布后仅能下架 9 个（`pg_codec` 首版 5 去 1，与被撤销的 `pg_json` 同绩），而 `pg_agg` 收入 24 个非聚合数组标量函数、`pg_codec` 留着 45 行未砍清单且尚缺接口设计页。下文严格区分已核实的事实、设计建议与未测猜测。

## 一、对照表 {#matrix}

### 四扩展十维现状对照 {#spec-matrix}

| 维度 | 状态 | pg_zlib（[接口设计](/zh/spec/pg_compression/design/)） | pg_codec（[评审二、三轮](/zh/spec/archive/pg_base/review-claude/#r2)） | pg_hash（[接口设计](/zh/spec/pg_hash/design/)） | pg_agg（[接口](/zh/spec/pg_agg/api/) · [架构](/zh/spec/pg_agg/architecture/)） |
| --- | --- | --- | --- | --- | --- |
| 命名 | 不一致 | 库名 `pg_zlib` / `zlib`；通用动词 + 格式串；`is_valid`；目录 `codecs()`（`#reference`） | 拟改 `pg_codec` / `codec`，目录仍为 `pg_base`；与内核重名 `encode`/`decode`；`is_valid`、`try_decode`（`#r2-api`、`#r3-todo`） | 类别名 `pg_hash` / `hash`；逐算法函数，唯 `crc`/`hmac` 用串；与内核重名 `crc32`/`crc32c`；目录 `crc_catalog()`（`#reference`） | 类别名 `pg_agg` / `agg`，撞目录未打包同名项；严禁与 `pg_catalog` 重名；无目录函数（`api#rule-naming`、`arch#naming`） |
| 参数顺序与可选参数 | 不一致 | `(data, codec text, level int DEFAULT NULL, dict bytea DEFAULT NULL)`；支持命名参数（`#reference`） | `(data, format, wrap/upper/sep/alphabet/strict DEFAULT ...)`；整数基数与 `min_length` 用 `int`（`#r2-api`） | `(data, seed bigint DEFAULT 0)`；`hmac(d, k, algorithm)`；`num_buckets integer`；兼容入口靠不同元数重载（`#reference`） | 数据→伴随列→常量；聚合禁命名参数与 `DEFAULT`，靠不同元数重载；个数参数一律用 `bigint`（`api#rule-arguments`） |
| NULL 与空输入 | 不一致 | 非 `STRICT`：`data` 或 `codec` 为 NULL 返 NULL，`level`/`dict` 显式传 NULL 取默认（`#rules` 4） | 未规定 `STRICT`；若标 `STRICT` 则 `wrap DEFAULT NULL` 会使双参调用全返 NULL（`#r2-api` 漏定） | 全部 `STRICT`：`seed` 显式传 NULL 返 NULL 而省略时取 0（`#rules` 4、7） | 伴随键 NULL 跳过，`max_by` 载荷 NULL 保留，`ROW(ts,id)` 内 NULL 列算最大；空组仅计数返 0（`api#rule-null`） |
| 返回类型 | 不一致 | `bytea`、`boolean`、`text`、`zstd_dict_id` 返 `bigint`、`codecs()` 返行集（`#reference`） | `text`、`bytea`、`bigint`、`bigint[]`、`uuid`、`boolean`（`#q1`、`#r2-api`） | `<=32` 位返非负 `bigint`，64 位返有符号 `bigint`，`>=128` 位返 `bytea`；`hashlib` 旧入口返有符号 `integer`（`#output`、`#hashlib`） | 选取类同输入，计数与直方图返 `bigint`/`bigint[]`，计算类一律返 `float8`（仅分位多 `interval`）（`api#rule-types`） |
| 报错码 | 不一致 | 坏压缩流报内部错误 `XX001`，坏参数 `22023`，超限 `54000`；`is_valid` 遇超限仍抛 `54000`（`#codecs`） | 未单列完整表；沿用共同约定则坏编码文本落入 `22P02`（与内核 `decode` 的 `22023` 相悖） | 种子越界、SipHash 密钥非 16 字节、未知算法名一律报 `22023`（`#seed`、`#crc`） | `q` 越界 `22003`，直方图 `2201G`，数组维度 `2202E`，组内非常量或负权重 `22023`，超限 `54000`（`api#rule-errors`） |
| 易变性与并行 | 不一致 | `compress` 标 `STABLE`，`decompress`/`is_valid`/`detect`/`zstd_dict_id` 标 `IMMUTABLE`，漏标 `codecs()`；全 `PARALLEL SAFE`（`#rules` 10） | 声称全纯函数 `IMMUTABLE`；`percent_*` 为保 `IMMUTABLE` 拟限 UTF-8 库（`#q1`、`#r2-api`） | 全部 `IMMUTABLE STRICT PARALLEL SAFE`（含依赖 `server_encoding` 的 `text` 重载）；`LEAKPROOF` 待审（`#rules` 7、`#open`） | 聚合配 `combine`/序列化/`PARALLEL SAFE`，分位与去重配逆转移，无界态设 `SSPACE = -1`；`array_*` 标 `IMMUTABLE STRICT`（`arch#composability`） |
| 配置参数 | 不一致 | `zlib.max_output_size`、`zlib.max_memory` 默认 `256 MiB`（单位写法非法），`PGC_SUSET`（`#reference`） | 无配置参数，未设单值输入上限（`#r2-api`） | 无配置参数（`#rules` 7） | `agg.max_state_mem` 默认 `1 GB`，`api` 未写权限级别，`arch#memory` 写“提高它需要 `SET` 权限” |
| 旧接口 | 不一致 | 零保留旧签名，给 `gzip`/`zstd` 改写表（`#migration`） | 首版零保留旧签名；`Hashids` 推迟二批，`uri_*` 不做（`#rewrite`） | 保留 `hashlib` 全部 19 个旧签名；不保留 `xxhash`/`fnvhash` 旧名（`#hashlib`、`#migration`） | 零保留旧签名，给 10 个已打包与 7 个未打包来源的改写表（`api#mapping`） |
| 依赖 | 基本一致 | 动态链接 PG 已依赖的 `libz`、`libzstd`、`liblz4`，7 个发行版镜像零新增开发包（`#build`） | C 实现，仅用 PG 内置能力，零外部库依赖（`extension-design#installation`） | C 源码内嵌 `xxhash.h` 等固定版本实现，`sha1`/`hmac` 调内核 `common/`，零外部动态库（`#vectors`） | 纯 C / PGXS，调内核类型缓存与聚合接口，零外部库依赖（`arch#objects`） |
| 文档结构 | 不一致 | 单页定稿体例：范围→规则→函数表→字典→迁移→不做→质疑→待定 | 仍是三轮对话评审记录，45 行目录未砍定，无独立接口设计页 | 单页定稿体例：规则→函数表→取字节→返回值→CRC→兼容→迁移→不做→质疑→向量 | 拆成 `architecture` 与 `api` 两页共千余行，含原型实测与各引擎对照 |

上表有四处题面未点破的隐蔽冲突：`XX001` 误把用户脏输入报成服务器磁盘损坏；可选参数显式传 `NULL` 在 `pg_zlib`（取默认）与 `pg_hash`/`pg_agg`（返 `NULL`）语义相反且 `pg_codec` 未设防；未预加载扩展配 `PGC_SUSET` 在会话首次调用前 `SET` 会建 `PGC_USERSET` 占位符并静默回退，且 `'256 MiB'` 在 PG 中是语法错误；`zlib.codecs()` 含运行时库版本却漏标 `STABLE`。

### 主流引擎与标准库参照 {#engines}

| 领域与议题 | PostgreSQL 19 内核 | DuckDB / ClickHouse | Trino / Snowflake / BigQuery | Go / Python / Rust 标准库 |
| --- | --- | --- | --- | --- |
| 压缩接口 | SQL 层空白；备份工具用 `gzip`/`lz4`/`zstd` 名字（`compression.c`） | ClickHouse：`compress`/`decompress` 或编解码列，显式格式；DuckDB 仅文件级压缩 | Snowflake：`COMPRESS(bin, method)` / `DECOMPRESS_BINARY`（无默认方法） | Python `zlib`/`gzip`/`zstd`，Go `compress/*`，Rust `flate2`/`zstd`：全部收发字节流 |
| 编码与容错 | `encode(bytes, format)` / `decode(string, format)`；无 `try_*`，校验用 `pg_input_is_valid` | ClickHouse：`base58Encode`、`tryBase58Decode`；DuckDB：`to_base64`、通用 `TRY(expr)` | Trino：`to_base64url`、通用 `TRY(expr)`；Snowflake：`TRY_BASE64_DECODE_BINARY`；BQ：`SAFE.FROM_BASE64` | Go `Encoding.Strict()`，Python `b64decode(validate=True)`，JS `fromBase64({lastChunkHandling})` |
| 哈希与输入类型 | `sha224..512(bytea)`、`crc32(bytea)`、`crc32c(bytea)`：逐算法函数，仅收 `bytea` | ClickHouse：`xxh3`、`cityHash64`、`CRC32` 逐算法命名；DuckDB：`md5`/`sha256` 收文本或 `BLOB` | Trino：`xxhash64(varbinary)`、`murmur3(varbinary)`、`crc32(varbinary)` 仅收字节，文本先 `to_utf8`；BQ：`FARM_FINGERPRINT` | Go `hash/crc32`、`crypto/sha256`，Python `hashlib.new(name)` + 具名构造，一概只收 `bytes` |
| 统计与数组聚合 | `percentile_cont`（有序集，禁 `OVER`/并行）、`width_bucket(..., int4)` | DuckDB：`max_by`/`median`/`mad`/`quantile_cont`/`list_*`；ClickHouse：`argMax`/`skewSamp`/`-ForEach` | Snowflake/Spark/Trino：`max_by(v,k,n)`、`approx_percentile`、`array_min`/`array_max`；偏度默认口径分裂 | Python `statistics.quantiles`、SciPy `trim_mean`（截尾向下取整） |

## 二、必须改的项（按严重程度排序） {#issues}

### 1. [P0] 与 `pg_catalog` 重名及 `text` 重载静默劫持字面量（接缝 1） {#p0-catalog-collision}

- **出处**：[pg_hash 接口设计](/zh/spec/pg_hash/design/#rules)规则 2“每个函数的 `bytea` 形式是规范定义。`text` 形式取该字符串在数据库编码下的字节，与内核的 `md5(text)` 相同”与`#ref-checksum` 表 `hash.crc32(data)`、`hash.crc32c(data)`；[pg_base 评审稿](/zh/spec/archive/pg_base/review-claude/#r2-api)`codec.encode(data, ...)`、`codec.decode(s, ...)`。
- **问题**：直接违背 [pg_agg 接口设计](/zh/spec/pg_agg/api/#rule-naming)规则 3，制造两类反向故障：签名相同时被隐式排首位的 `pg_catalog` 遮蔽，`SET search_path = public, codec` 下未限定的 `encode(b, 'base58')` 落入 `pg_catalog.encode` 报 `unrecognized encoding: "base58"`，多传一个修饰参数却突然成功；多出 `text` 重载时绕过遮蔽并按字符串首选类型抢走未定类型字面量，`SET search_path = public, hash` 下 `crc32('\x00ff')` 从内核 `bytea` 版静默切到 `hash.crc32(text)`，算出完全不同的值且不报错。`pg_hash` 还引反了自己列在第 30 行的社区证据。
- **证据**：本机 PG 18.7 实测 `crc32('\x00ff')` 在默认路径得 `1826356594`，加 `hash` 后静默变为 `1075500892`（脚本见 `~/tmp/ext-site/review-collection-gemini-20261201/verify_out.txt`）；`REL_19_0` `pg_proc.dat` 中 `sha224..sha512`（提交 `10cfce3`）与 `crc32`/`crc32c`（提交 `760162f`）均只收 `bytea`；`pg_hash` 所引讨论串里 Alekseev 初稿正是 `Add crc32(text) & crc32(bytea)`，经 Nathan Bossart 质问“Do we need a version of the function that takes a text input? It's easy enough to cast to a bytea”（[邮件 `ZqPD6Jb3FLjPHaSm@nathan`](https://www.postgresql.org/message-id/ZqPD6Jb3FLjPHaSm%40nathan)）后在 v2 删去了 `text` 重载。
- **改法**：全系列严禁公开函数与 PG 15–19 `pg_catalog` 任何函数同名：`pg_hash` 删除独立的 `hash.crc32` 与 `hash.crc32c`，PG 15–17 统一写 `hash.crc(b, 'crc32')` / `'crc32c'`；`pg_codec` 将字节入口改为 `codec.bytea_encode` / `codec.bytea_decode`，与 `int_encode`、`uuid_encode`、`percent_encode`、`sqids_encode` 保持五组前缀对称。

### 2. [P0] 损坏输入误报存储故障码 `XX001`，非法编码文本误定 `22P02`（接缝 7 + 新发现） {#p0-sqlstate}

- **出处**：[共同设计约定](/zh/spec/extension-design/#sql)第 5 条“非法文本、非法参数、损坏数据、超过资源上限分别以 `22P02`、`22023`、`XX001`、`54000` 为基线”；[pg_zlib 接口设计](/zh/spec/pg_compression/design/#codecs)“数据损坏、截断、校验不符、有尾随字节，报 `XX001`”。
- **问题**：两条基线均与内核相反。`XX` 类在 PostgreSQL 中专指服务器内部与磁盘页/TOAST 存储损坏，向外部传入的脏压缩包抛 `XX001` 会触发监控与云管平台的数据库存储损坏告警；`22P02` 专供类型输入函数 `typinput`，四个扩展不建新类型，普通函数解码失败用 `22P02` 与内核不符。
- **证据**：`REL_19_0` `src/backend/utils/errcodes.txt` 将 `XX001`（`ERRCODE_DATA_CORRUPTED`）归于 `Class XX - Internal Error`（内核仅在 `detoast.c`、`heapam.c` 等底层存储损坏时抛出）；`REL_19_0` `src/backend/utils/adt/encode.c` 第 291、550、601、928、939 行对 `hex`、`base64`、`base64url`、`base32hex` 的非法字符、错误填充和截断尾组全部报 `ERRCODE_INVALID_PARAMETER_VALUE`（`22023`），仅复用 `byteain` 的 `'escape'` 分支报 `22P02`。
- **改法**：删去共同约定里的 `22P02` 与 `XX001`；普通函数遇到未知格式名、越界参数、非法编码文本、损坏或截断压缩流一律报 `22023`（算术与分桶特定错误如 `22003`、`2201G`、`2202E` 仍对齐对应内核函数），超过内存或输出上限报 `54000`。

### 3. [P0] 四个扩展未用同一把范围尺子，首版仅能下架 21 个旧包中的 9 个，且下载量判据失真（接缝 9 + 需求证据） {#p0-scope-ruler}

- **出处**：[共同设计约定](/zh/spec/extension-design/#scope)“只收编一个来源达不到合集的目的”；对比 [pg_zlib 迁移表](/zh/spec/pg_compression/design/#migration)、[pg_base 改写表与票数](/zh/spec/archive/pg_base/review-claude/#rewrite)、[pg_hash 迁移表](/zh/spec/pg_hash/design/#migration)、[pg_agg 全景规划](/zh/spec/pg_agg/architecture/#rings)及 `#differences`“统计 Pigsty 仓库里各旧包的下载量，用它校正环的先后”。
- **问题**：四份设计用了四把不同的尺子：`pg_zlib` 严砍至 4 格式 7 入口；`pg_hash` 22 个新函数外加 19 个旧签名；`pg_agg` 为凑齐网格装入 24 个非聚合的 `array_*` 标量函数（占 60 个函数名的 40%），还纳入 7 个未打包野生项目；`pg_codec` 留着 45 行目录未砍定接口页，首版却把高需求 `pg_hashids` 推到二批。`pg_codec` 首版 5 去 1，按 `pg_json` 的撤项标准同样不及格。此外两份稿件把“统计 Pigsty 仓库旧包下载量”列为改判条件，忽略了分类元包捆绑带来的严重失真。
- **证据**：核查本机 `~/pgsty/cdnstat`（`20260509-pkg-ranking-comparison.csv`）与 `~/pgsty/pigsty/roles/node_id/vars/`：`pgsql-func` 元包一次拉取约 35 个包，导致 0 星的 `lower_quantile` 录得 3142 次安装（全站第 23），而走 PGDG 源的 `extra_window_functions` 在 Pigsty 源仅录得 16 次；真实需求须交叉核对 `pigsty.cc/ext` 人工浏览量（`20260520-ext-popularity-full.csv`，共 511 个扩展）与 GitHub 星标/云厂商支持。原目录 21 个已打包旧包的首版去留账本如下：

| 所属组 | 原目录已打包旧包（共 21 个） | 需求证据（GitHub 星标 / 站内人工 PV 排名） | 首版能否下架 | 不能下架的具体原因 |
| --- | --- | --- | --- | --- |
| 压缩（3） | `pg_gzip`、`pg_zstd` | `gzip` 88 星 / PV #20；`zstd` 43 星 / PV #18 | 能（2） | 非标准裸字典 `zstd` 存量除外；库内交换需求见 [`pg_z` 邮件](https://www.postgresql.org/message-id/flat/PH0PR08MB7020F23D3096DA304388E6EA88C12%40PH0PR08MB7020.namprd08.prod.outlook.com)与 [#7471](https://commitfest.postgresql.org/patch/7471/) |
| 压缩 | `pg_bzip` | 3 星 / PV #109 | 留（1） | 构建需额外装 `bzip2-devel` / `libbz2-dev`，已裁定保留独立包 |
| 编解码（5） | `pg_base58` | 2 星 / PV #184 | 能（1） | 唯一无列类型且首版改写表全覆盖的旧包 |
| 编解码 | `pg_hashids` | 324 星 / PV #324 / Supabase 官方支持 | 留（1） | 首版未收 `Hashids`（推迟二批），反而先收未打包的 `Sqids` |
| 编解码 | `url_encode` | 52 星 / PV #189 | 留（1） | `uri_encode` / `uri_decode` 无对应入口 |
| 编解码 | `pg_base62`、`pg_base36` | `base62` 3 星 / PV #148；`base36` 17 星 / PV #220 | 留（2） | 提供 5 个持久化列类型及 B-tree/Hash 算子类 |
| 哈希（2） | `pg_hashlib`、`pg_xxhash` | `hashlib` 58 星 / PV #195；`xxhash` 11 星 / PV #108 | 能（2） | 算法与改写全覆盖 |
| 聚合（11） | `first_last_agg`、`argm`、`quantile`、`lower_quantile` | `quantile` 39 星 / PV #91；`first_last_agg` 34 星；`lower_quantile` 0 星 / PV #355 | 能（4） | 第 0 环覆盖前三者，`lower_quantile` 给原生 SQL 改写 |
| 聚合 | `count_distinct` | 80 星 / PV #303 | 留（1） | 其 `array_agg_distinct` 对应第 1 环 `set_agg`，第 0 环未交付 |
| 聚合 | `extra_window_functions` | 31 星 / PV #348（PGDG 源） | 留（1） | 28 个窗口函数明确不收（内核见 [#6667](https://commitfest.postgresql.org/patch/6667/)） |
| 聚合 | `pg_financial`、`aggs_for_vecs`、`aggs_for_arrays`、`pg_weighted_statistics`、`pg_statkit` | `aggs_for_arrays` 50 星；`aggs_for_vecs` 38 星 / PV #127；`financial` 29 星 / PV #111；`statkit` 1 星 | 留（5） | 排在第 2–5 环；且向量逐元素算术、Harrell–Davis 分位、6 个效应量永不收 |

- **改法**：统一准入尺子——首版以“无外部新依赖 + 纯函数/普通聚合 + 优先覆盖高需求旧包函数面”为准：`pg_codec` 立即补齐接口页，将 `Hashids`（新名 `hashids_encode`/`hashids_decode` 原样封装 `hashids.c`）提入首版，砍掉 Punycode、HTML 实体、`quoted-printable`、PEM、UTF-16 等无旧包对应的二批膨胀项；`pg_agg` 把 `set_agg` 从第 1 环提入第 0 环以完整替代 `count_distinct`，并将第 5 环 24 个 `array_*` 标量函数单列为末期可选交付，未验证第 0 环真实性能前不开工。

### 4. [P0] 跨模式裸名 `is_valid` 互相劫持，且 `zlib.is_valid` 遇超限抛错中断筛选（接缝 2 + 新发现） {#p0-cross-schema}

- **出处**：[pg_zlib 接口设计](/zh/spec/pg_compression/design/#reference)`zlib.is_valid(data bytea, codec text, ...)` 及 `#codecs` 第 171 行“`is_valid` 只把数据损坏报告为假。参数错误、超限和取消照常报错”；[pg_base 评审稿](/zh/spec/archive/pg_base/review-claude/#r2-api)`codec.is_valid(s, 'base64url', strict => true)`。
- **问题**：两个 schema 同时放入 `search_path` 时，`is_valid('\x1f8b08', 'gzip')` 因未定类型字面量优先匹配字符串类别首选类型 `text`，静默解析到 `codec.is_valid` 而非 `zlib.is_valid`；此外 `pg_zlib` 拒绝 zstd 20–22 级（窗口 `> 8 MiB`）且对超 `zlib.max_output_size` 的帧抛 `54000`，导致用户执行示例 `WHERE NOT zlib.is_valid(body, 'zstd')` 时只要表里有一条 `zstd --ultra` 合法帧或压缩炸弹，整条筛选查询直接报错中止，且使标为 `IMMUTABLE` 的 `is_valid` 行为随会话 GUC 改变。
- **证据**：本机 PG 18.7 实测 `SET search_path = public, zlib, codec; SELECT is_valid('\x1f8b08', 'gzip');` 命中 `codec.is_valid`（`verify_out.txt`）；`REL_19_0` `pg_proc.dat` 从不用裸 `is_valid`，而是带受检对象名如 `pg_input_is_valid`（`oid 6210`）、`xml_is_well_formed`（`oid 3051`）。
- **改法**：四个模式之间禁止同名函数：`zlib.is_valid` 改为 `decompress_is_valid`（超窗口或超输出上限时同样返回 `false`，仅参数名非法报 `22023`，使筛选查询永不被单行脏数据打断，同时标为 `STABLE` 因受 GUC 阈值约束）；`pg_codec` 按入口拆为 `bytea_is_valid`、`int_is_valid`、`uuid_is_valid`。

### 5. [P1] `text` 参数三套编码口径，破坏字面量对称与跨库可复算契约（接缝 4 + 新发现） {#p1-text-bytes}

- **出处**：[pg_hash 接口设计](/zh/spec/pg_hash/design/#input)第 89、92 行（`text` 取数据库编码字节）；[pg_zlib 接口设计](/zh/spec/pg_compression/design/#rules)规则 2（只收发 `bytea`）；[pg_base 评审稿](/zh/spec/archive/pg_base/review-claude/#q1)第 155 行“建议文本入口只支持 UTF-8 数据库，换取 `IMMUTABLE`。主稿为了支持其他编码把它标成了 `STABLE`”。
- **问题**：同一套产品里，`sha256('\x00ff')` 与 `zlib.compress('\x00ff', 'gzip')` 处理 2 个字节，而 `hash.xxh64('\x00ff')` 因存在 `text` 重载变成哈希 6 个 ASCII 字符；同时 `pg_hash` 在非 UTF-8 库取 `server_encoding` 字节，导致同一文本在不同编码的库上算出不同哈希，违背其自身“跨库可复算”的核心主张。另 `pg_base` 第 155 行理由有误：`server_encoding` 建库后永不改变，`md5(text)` 与 `hashtext(text)` 在内核均为 `IMMUTABLE`（`convert_to` 标 `STABLE` 是因为查询可变的 `pg_conversion` 目录），限制 UTF-8 的真正理由是 RFC 3986 §2.5 要求百分号编码按 UTF-8 八位组输出。
- **证据**：`REL_19_0` `pg_proc.dat` 中 PG 11 以来的二进制/摘要/校验函数（`sha224..sha512`、`bit_count(bytea)`、`crc32`、`crc32c`）100% 只收 `bytea`，PG 19 官方手册 `functions-binarystring.html` 直接写 `encode(sha256('abc'), 'hex')`（字面量无歧义转 `bytea`），Trino 的 `xxhash64`/`murmur3`/`crc32` 同样只收 `varbinary`。
- **改法**：按字节定义的函数（`pg_zlib`、`pg_hash` 全部函数）统一只收 `bytea`，删除 `pg_hash` 的 `text` 重载；按文本定义的函数（`codec.percent_encode`/`percent_decode`）及新增辅助函数 `codec.to_utf8(text) → bytea`（供表达式索引写 `hash.xxh3_64(codec.to_utf8(col))`）标 `IMMUTABLE`，在非 UTF-8 库统一报 `0A000`（`feature_not_supported`）。

### 6. [P1] 唯独 `pg_hash` 原样保留 `hashlib` 19 个旧签名并破坏返回类型规则（接缝 5） {#p1-legacy-signatures}

- **出处**：[pg_hash 接口设计](/zh/spec/pg_hash/design/#hashlib)第 143、151 行“hashlib 1.1 的 19 个签名原样保留……`hash_string` 返回有符号的 `integer`，不遵守规则 3”；[共同设计约定](/zh/spec/extension-design/#sql)第 1 条“兼容入口保留承诺支持的旧签名”。
- **问题**：违背 @Ron“不迁就旧扩展的函数名，给改写表”的总要求，与其余三份设计“零旧签名”相悖，且把 7 个随 CPU 端序改变结果的旧算法和有符号 `int4` 返回类型直接带进 `hash` 模式。把“保留历史算法以重算落盘值”混同于“原样照搬 19 个旧签名”。
- **证据**：`pg_hash/design.zh.md` 规则 1、3 与 `#migration` 对 `xxhash`/`fnvhash` 均不留旧名；`pg_base` 对 324 星的 `pg_hashids` 20 个旧签名同样全部不留。
- **改法**：重写共同约定，删除“保留旧签名”；`pg_hash` 删去 19 个旧签名，仅设单一显式迁移入口 `hash.hashlib(data bytea, algorithm text, iv1 bigint DEFAULT NULL, iv2 bigint DEFAULT NULL) → bytea`（或按位宽设 `hashlib_int4`/`hashlib_int8`/`hashlib_bytea`），在改写表中给出旧调用的一行映射。

### 7. [P1] `pg_codec` 独设内核无先例的 `try_decode`（接缝 3） {#p1-try-variant}

- **出处**：[pg_base 评审稿](/zh/spec/archive/pg_base/review-claude/#r2-lessons)第 416 行与 `#r2-api` 第 436 行 `codec.try_decode(s, 'base32')`，对比 [pg_zlib 接口设计](/zh/spec/pg_compression/design/#objections)第 267 行“为什么是 `is_valid`，没有 `try_decompress`”。
- **问题**：违反四份设计共同主张的“坏输入报错，筛选用谓词”。且成本倒挂：短码解码重跑一遍仅纳秒级，多 MB 压缩流重跑一遍要解压两次，反而是短码设了 `try_decode`、重负载的压缩不设 `try_decompress`。
- **证据**：扫描 `REL_19_0` `pg_proc.dat` 全部条目，`proname` 以 `try_` 开头的转换或解码函数数量为 **0**；Tom Lane 在提交 `1939d26282` 中建立的内核范式是布尔谓词 `pg_input_is_valid`（配合 `CASE WHEN` 筛选）。DuckDB 与 Trino 之所以少见逐函数 `try_*`，是因为它们有语言级 `TRY(expr)`，PostgreSQL 并未采用 `try_` 函数命名族。
- **改法**：首版从 `pg_codec` 删除 `try_decode`，与压缩扩展统一只提供 `*_is_valid` 布尔谓词；若未来实测证明大对象解压两遍成为瓶颈，再在两扩展同步评估。

### 8. [P1] 未预加载下 `PGC_SUSET` 参数存在静默回退与权限死锁，且 `'256 MiB'` 单位非法（接缝 7 + 新发现） {#p1-guc}

- **出处**：[pg_zlib 接口设计](/zh/spec/pg_compression/design/#reference)第 117–120 行（默认 `256 MiB`，“只有超级用户能改。DBA 可以用 `ALTER ROLE … SET` 给某个角色收紧”）；[pg_agg 接口设计](/zh/spec/pg_agg/api/#settings)第 497 行（`agg.max_state_mem` 默认 `1 GB`）与[架构方案](/zh/spec/pg_agg/architecture/#memory)第 348 行“提高它需要 `SET` 该参数的权限”。
- **问题**：三处与内核实情不符：(1) PG 内存 GUC 不认 `MiB`；(2) `PGC_SUSET` 不区分“提高”和“收紧”，普通用户连在当前会话调小上限自保都被拒绝，而在 `trusted = true` 场景下非超管 DBA 执行 `ALTER ROLE app_user SET ...` 也会被拒；(3) 扩展不预加载时，普通用户在首次调函数前执行 `SET zlib.max_memory = '512MB'` 会成功写入 `PGC_USERSET` 占位符，首次加载 `.so` 时仅吐 `WARNING` 并静默回退为默认值。
- **证据**：`REL_19_0` `guc.c` 第 123–156 行内存单位表仅含 `B`/`kB`/`MB`/`GB`/`TB`；第 1075、3497、4916、6627 行及本机 C 模块 `testguc.dylib` 在 PG 18.7 实测证实：`SET zlib.max_memory = '256 MiB'` 报错；加载前 `app_user` `SET '512MB'` 成功，调函数时吐 `WARNING: permission denied` 回退至 `256MB`，之后 `SET '64MB'` 报 `ERROR: permission denied`；非超管角色 `ALTER ROLE` 同样被拒（`verify_out.txt`）。
- **改法**：参数统一用 `GUC_UNIT_KB`，文档与默认值写作 `'256MB'`（压缩两项）与 `'256MB'` 或 `'1GB'`（`agg.max_state_mem`，须注明多分组乘数）；明确 `PGC_SUSET` 下无论调高调低均需超管或超管执行的 `GRANT SET ON PARAMETER`，删去“提高才需权限”和“非超管 DBA 直接 `ALTER ROLE` 收紧”的说法；验收用例必须覆盖“加载前 `SET` 触发回退”。

### 9. [P1] 逐算法函数与按格式分派共存边界未写清，`pg_codec` 混入专属修饰参数（接缝 6 + 新发现） {#p1-dispatch}

- **出处**：[pg_hash 接口设计](/zh/spec/pg_hash/design/#rules)规则 1、3、4（引 `hashtextextended`）与规则 6；[pg_zlib 接口设计](/zh/spec/pg_compression/design/#rules)规则 1；[pg_base 评审稿](/zh/spec/archive/pg_base/review-claude/#r2-api)第 431–433 行 `codec.encode(data, format, wrap => ..., upper => ..., sep => ..., alphabet => ...)`。
- **问题**：两套分派放在一起本可成立，但缺一条清晰的统一判据；同时 `pg_codec` 在通用入口上堆叠了只对部分格式生效的修饰参数（`wrap` 之于 `base58`、`alphabet` 之于 `hex`），制造大量运行期报错组合，且漏定了 `DEFAULT NULL` 禁标 `STRICT`。另 `pg_hash` 规则 3、4 引用 `hashtextextended` 作 SQL 接口先例不当——其自身评审稿已考证该函数未进手册，Tom Lane 明确指出它仅供内部算子类使用（[邮件 `24463.1329854466@sss.pgh.pa.us`](https://www.postgresql.org/message-id/24463.1329854466%40sss.pgh.pa.us)）。
- **证据**：`REL_19_0` 中单向、返回类型随位宽变化、常写进表达式索引的哈希用逐算法函数（`sha256`、`crc32`），双向对称、签名恒定、格式常来自协议列的变换用格式串（`encode`、`convert_to`）；`pg_stat_reset_shared`（`oid 3775`）因 `target DEFAULT NULL` 显式设 `proisstrict => 'f'`。
- **改法**：在共同约定写明分派判据（单向异构逐算法命名；双向同构带必填 `format text`）；`pg_codec` 的通用 `bytea_encode` 仅保留跨格式通用的少量修饰或将单行 Base64 定为独立格式名 `'base64-raw'`（如 `deflate-raw`），自定义字母表拆为独立函数；64 位有符号 `bigint` 先例改引内核 `bit_count` / `int8` 算术并如实说明符号位，不再引 `hashtextextended`；凡含 `DEFAULT NULL` 选项的函数一律禁标 `STRICT`。

### 10. [P1] 选择串参数名、目录函数名、计数参数类型与漏标的易变性（接缝 7 + 新发现） {#p1-conventions}

- **出处**：[pg_zlib 接口设计](/zh/spec/pg_compression/design/#rules)规则 10 与 `#reference`（参数 `codec text`、`zlib.codecs()`、`dict_size integer`）；[pg_hash 接口设计](/zh/spec/pg_hash/design/#crc)`hash.crc_catalog()`；[pg_agg 接口设计](/zh/spec/pg_agg/api/#rule-arguments)“个数一律是 `bigint`，与 `LIMIT` 相同”及 `#histogram` `n bigint`。
- **问题**：四处细部打架：(1) `codec text` 与扩展 `pg_codec` 撞名，且 `gzip` 与 `zlib` 同属 DEFLATE 算法的不同封装格式，叫 `codec` 名不副实；(2) `pg_agg` 引语法子句 `LIMIT` 把桶数与前 `n` 个定为 `bigint`，违背全部内核函数先例，且返回数组的 `histogram` 与 `max_by(v,k,n)` 受 PG 数组最大维度 `int4` 限制，不可能超过 `integer`；(3) 目录函数三个叫法；(4) `zlib.codecs()` 返回实际加载的动态库版本，却未在规则 10 标为 `STABLE`。
- **证据**：PG 19 官方手册 `functions-binarystring.html` 将 `encode`/`decode` 第二参数定名为 `format text`；`REL_19_0` `pg_proc.dat` 中 `width_bucket`（`oid 320, 2170`）、`ntile`（`3105`）、`nth_value`（`3114`）、`lead`/`lag`（`3107, 3110`）、`repeat`（`1622`）、`cardinality`（`3179`）全部用 `int4`；`pg_available_extensions`（`3082`）因读取外部环境标 `provolatile => 's'`。
- **改法**：表示与封装参数统一叫 `format text`，算法名录参数统一叫 `algorithm text`，禁用 `codec` 作参数名；目录函数统一按 `<领域>_<复数名词>()` 命名为 `compression_formats()`（标 `STABLE`）、`encoding_formats()`（标 `IMMUTABLE`）、`crc_algorithms()`（标 `IMMUTABLE`）；所有个数、桶数、长度、基数输入参数统一用 `integer`（`agg.max_by` 与 `agg.histogram` 的 `n` 改为 `integer`）。

### 11. [P1] 四个扩展名字裁定：`pg_zlib` 以偏概全且自撞，`pg_codec` 仓库未同步（接缝 10 + 评四名） {#p1-names}

- **出处**：[共同设计约定](/zh/spec/extension-design/#installation)命名表；[pg_zlib 接口设计](/zh/spec/pg_compression/design/#objections)第 275 行“`zlib.compress(x, 'zlib')` 读起来别扭”；[pg_agg 架构方案](/zh/spec/pg_agg/architecture/#naming)。
- **问题**：四个名字里三个是功能类别名，唯独 `pg_zlib` 是单一底层库与单一格式名，出现 `zlib.compress(x, 'zlib')` 与 `zlib.zstd_train_dict` 的错位；若机械改成 `pg_compress` / `compress`，又会产生 `compress.compress(x, 'zstd')` 的重复。`pg_codec` 已定名但仓库仍叫 `pg_base`。`pg_agg` 撞目录未打包项的 `pg_agg.control`。
- **证据**：核查本机 `~/pgsty/pgext/db/universe.csv`（2867 行）、PGXN 与 `REL_19_0` `kwlist.h`，四个栏目命名对比如下：

| 栏目 | 现名与模式 | 典型调用或问题 | 目录 / PGXN / 关键字核查 | 裁定与改名建议 |
| --- | --- | --- | --- | --- |
| 压缩 | `pg_zlib` / `zlib` | `zlib.compress(x, 'zlib')`、`zlib.zstd_train_dict` 名实相悖；`compress.compress` 重复 | `zlib` 撞 `postgresql-zlib`（2 星）；`compress` 撞 `snaiffer/pg_compress`（1 星）；`pg_comp`/`comp` 零冲突、非关键字 | 改为 **`pg_comp`**（schema **`comp`**，与 `pg_agg`/`agg` 词根缩写对称，`comp.compress(b, 'zstd')` 自然顺畅） |
| 编解码 | `pg_base` → `pg_codec` / `codec` | `pg_base` 装不下百分号编码与短码；仓库目录与共同约定尚未改名 | `pg_codec`/`codec` 在 `universe.csv`、PGXN、`kwlist.h` 均零冲突 | 确认 **`pg_codec`**（schema **`codec`**），统稿时改齐路径、菜单与 `aliases` |
| 哈希 | `pg_hash` / `hash` | `hash.xxh3_64(b)`、`hash.crc(b, 'crc32')` 清晰直白 | `pg_hash` 零冲突；`hash` 不在 `kwlist.h` 中（`USING hash` 按普通标识符解析） | 保留 **`pg_hash`**（schema **`hash`**） |
| 聚合 | `pg_agg` / `agg` | 塞入 24 个 `array_*` 标量函数后身份变杂；撞 `pg_agg.control` | `mikeizbicki/pg_agg` 0 星、未打包、仅装 `plpython3u`，PGXN 404 | 保留 **`pg_agg`**（schema **`agg`**），目录给旧项加注，收敛非聚合函数 |

- **改法**：采用 `pg_comp`（`comp`）、`pg_codec`（`codec`）、`pg_hash`（`hash`）、`pg_agg`（`agg`）四名组合，四个 schema 均为 3–5 字母非关键字类别词。

### 12. [P2] 五处能力缝隙归属悬空，四份设计页体例不一（接缝 8 + 文档结构） {#p2-gaps}

- **出处**：[pg_agg 架构方案](/zh/spec/pg_agg/architecture/#scope-never)第 62 行（把 `sha256_agg` 列在“不是聚合”下并写“哈希聚合归 `pg_hash` 讨论”）；[pg_hash 接口设计](/zh/spec/pg_hash/design/#non-goals)第 178 行（不做聚合）；[pg_base 评审稿](/zh/spec/archive/pg_base/review-claude/#r2-h)第 555–579 行（校验码、UUID v3/v5、标识生成、CBOR/MessagePack 待定）；[共同设计约定](/zh/spec/extension-design/#scope)第 15 行仍写“窗口函数”。
- **问题**：哈希聚合两家互推（且 `sha256_agg` 明明是聚合）；其余四项在 `pg_json` 撤销后悬空；四份设计页有的单页 230 行、有的两页 1200 行、有的缺接口页。
- **证据**：`REL_19_0` `pg_proc.dat` 自 PG 14 起内置并行安全的 `bit_xor(int8)`（无序多重集校验直接写 `bit_xor(hash.xxh3_64(b))`），内置 contrib `uuid-ossp` 已覆盖 UUID v3/v5（`pgdoc-en/uuid-ossp.html`），PG 18+ 内置 `uuidv7()`；CBOR（RFC 8949 标签/字节串/整数键）与 `jsonb` 非双射，违背 `pg_codec` 无损往返规则。
- **改法**：明确裁定五处缝隙——(1) **哈希聚合**：两家都不做，文档给出 `bit_xor(hash.xxh3_64(...))` 无序多重集写法，跨行保序摘要留给原扩展；(2) **UUID v3/v5**：交给内置 contrib `uuid-ossp`；(3) **校验位（Luhn 等）**：单向检错归 `pg_hash` 二批待证，不进 `pg_codec`；(4) **随机/单调标识生成**：`VOLATILE`/有状态，排除在本合集外，留给内核 `uuidv7()` 与 `pg_idkit`；(5) **CBOR / MessagePack**：与 `jsonb` 有损，本合集明确不做。同步删去共同约定第 15 行的“窗口函数”，并统一四份设计页章节骨架（见下节）。

## 三、建议替换的“SQL 契约”与设计页骨架 {#contract}

以下内容可直接替换 [extension-design.zh.md](/zh/spec/extension-design/#sql) 的 `## SQL 契约 {#sql}` 一节：

```markdown
## SQL 契约 {#sql}

- **零重名与零旧签名。** 公开函数与聚合不得与 PG 15–19 `pg_catalog` 的任何对象同名，四个固定 schema（`comp`、`codec`、`hash`、`agg`）之间也不得出现同名函数。不保留旧扩展的函数签名；确需承接已落盘历史算法（如 `hashlib`、`Hashids`）时，只设符合本契约的新名入口，并在兼容页提供逐行改写表。
- **分派粒度与参数顺序。** 单向、返回类型随位宽变化或常用于表达式索引的算法采用“一算法一函数”（外部标准百项名录如 CRC、HMAC 例外，选参统一叫 `algorithm text`）；双向对称、输入输出类型固定且格式常取自数据列的变换采用“动词 + 必填 `format text`”，不设默认格式。参数顺序固定为：被处理数据 → 逐行伴随列/密钥 → 必填选择串 → 可选修饰/常量参数。通用入口只放全格式通用的可选参数。目录自省函数统一按 `<领域>_<复数名词>()` 命名。
- **输入字节与编码。** 按字节定义的函数（`pg_comp`、`pg_hash` 全部入口及 `codec.bytea_*`）只收 `bytea`，不设 `text` 重载。按文本语义定义的函数（如百分号编解码与 `codec.to_utf8(text) → bytea`）固定按 UTF-8 定义并标 `IMMUTABLE`；在非 UTF-8 数据库中调用时报 `0A000`。
- **类型与位宽。** 个数、桶数、长度、基数、级别等计数与配置输入参数一律用 `integer`；行数计数返回 `bigint`。无符号 `<=32` 位结果返回非负 `bigint`，64 位位模式结果返回保留全 64 位的 `bigint`，`>=128` 位结果返回 `bytea`。不提供仅把结果转成十六进制文本的变体。
- **NULL 与 STRICT。** 仅当“任一参数（含显式传入 `NULL` 的可选参数）为 `NULL` 都应返回 `NULL`”时才标 `STRICT`。凡用 `DEFAULT NULL` 表示“采用格式默认等级或省略字典/修饰项”的函数，禁止标 `STRICT`，仅在必填主参数为 `NULL` 时返回 `NULL`。聚合空组除计数类返回 `0` 外一律返回 `NULL`。
- **易变性、并行与滑窗。** 输出随运行库版本、会话 GUC 阈值或环境变化的函数（如 `compress`、`decompress_is_valid`、`compression_formats`）如实标 `STABLE`，严禁伪标 `IMMUTABLE`。标量函数无副作用时标 `PARALLEL SAFE`；普通聚合仅在数学上严格可结合时登记 `combine` 与序列化函数，仅在可精确逆推时登记移动窗口逆转移（浮点累加类不登记），状态随输入无界增长的聚合设 `SSPACE = -1`。
- **报错、谓词与资源上限。** 坏输入一律报错：非法编码文本、损坏或截断的压缩字节、未知格式/算法名及一般越界参数统一报 `22023`（禁用类型输入专属的 `22P02` 和服务器存储损坏专属的 `XX001`；对齐特定内核函数的算术/分桶/数组错误除外）。筛选脏数据只提供 `*_is_valid` 布尔谓词（不设 `try_*` 变体），谓词对数据损坏和超限返回 `false`，仅对非法格式名等参数错误报 `22023`。资源上限使用各自 schema 前缀的 `GUC_UNIT_KB` 参数（写作 `'256MB'` 等）并设为 `PGC_SUSET`，超限报 `54000` 不降级；验收须覆盖模块未加载前执行 `SET` 的占位符回退行为。
```

### 四份接口设计页共用章节骨架 {#skeleton}

统稿时四份 `design.zh.md` 统一采用以下八节结构（每页控制在 250–350 行，`pg_agg` 的性能基准拆入独立 `benchmark.zh.md`）：
1. **定位与范围裁决 `{#scope}`**：三句话说明解决什么问题、构建依赖检查结果、候选能力去留表。
2. **设计规则与内核先例 `{#rules}`**：逐条列出本扩展特化规则及对应的 `REL_19_0` 先例与偏差说明。
3. **函数与配置参数一览 `{#reference}`**：完整签名、返回类型、易变性/`STRICT`/并行属性，以及 GUC 参数表。
4. **语义边界与算例 `{#semantics}`**：取字节、NULL、排序/并列、报错 SQLSTATE 表及可执行的最小 SQL 算例。
5. **与旧扩展的改写对照 `{#migration}`**：逐函数改写表、行为变化点、首版后可下架与须保留的旧包清单。
6. **明确不做的事 `{#non-goals}`**：不收的能力及各自交由内核、contrib 或其他扩展承担的去向。
7. **基准测试向量 `{#vectors}`**：每个函数对应的 RFC / 上游标准向量或只用内核功能写出的参考 SQL 等式。
8. **事实、建议与待验证假设 `{#open}`**：区分已核实证据与待实测项，列出可推翻当前设计的触发条件。

## 四、未查未测范围与证据分级 {#limits}

- **已核实的事实**：`REL_19_0` 的 `pg_proc.dat`、`encode.c`、`compression.c`、`misc.c`、`guc.c`、`errcodes.txt`、`kwlist.h` 源码与 PG 19 官方手册；上游提交 `10cfce3`、`760162f`、`1939d26282`、`e1d9171`、`497c117` 及 `crc32`、`pg_z`、`hashtext` 邮件讨论串；本机一次性 PG 18.7 集群（`127.0.0.1:55439`）对 `codec.encode/decode`、`hash.crc32`、`zlib/codec.is_valid` 的 `search_path` 解析实测，以及自编 C 模块 `testguc.dylib` 对非预加载 `PGC_SUSET` 参数与 `'256 MiB'` 单位的实测；本机 `pgext` 2867 条目录数据、`pigsty` 角色包组定义与 `cdnstat` 下载及页面浏览统计。
- **设计建议**：重写共同约定七条规则；压缩扩展改名 `pg_comp`（`comp`）；删 `hash.crc32`/`crc32c` 与 `pg_hash` 全部 `text` 重载和 19 个 `hashlib` 旧签名；`pg_codec` 改 `bytea_encode`/`bytea_decode`、删 `try_decode`、将 `Hashids` 提入首版；`pg_agg` 将 `n` 改为 `integer`、首版补齐 `set_agg`；统一八节文档骨架与五处缝隙归属。
- **未查未测与猜测**：未在 PG 15–17 及 19.0 实例上实跑；未全量创建四个扩展逾百个桩函数穷举全部参数组合下的重载冲突；未安装 21 个旧包逐行核对其安装 SQL 与各稿改写表是否完全吻合；`cdnstat` 现有汇总表未剥离 `pgsql-func` 等分类元包会话，单包真实独立安装排序含推断成分；DuckDB、ClickHouse、Trino、Snowflake、BigQuery 的行为据官方文档与公开源码核对，未在本机起实例实跑。
