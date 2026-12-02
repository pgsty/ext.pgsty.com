---
title: "pg_zlib 旧接口与迁移"
linkTitle: "旧接口与迁移"
weight: 10
icon: "fa-solid fa-right-left"
description: "设计草案，未发布。按上游标签列出 gzip、bzip、zstd 和 flate 的 SQL 签名、线格式与迁移顺序，供保留旧压缩列和调用方时核对。"
draft: true
spec_status: archived
aliases:
  - /spec/pg_zlib/compatibility/
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_compression 工程规格](/zh/spec/pg_compression/)。

## 兼容函数 {#signatures}

下表以安装 SQL 为准。左列是原扩展和代码标签，右边是拟在 `zlib` schema 创建的函数。gzip、bzip、zstd 是合集列出的三个已打包来源。flate 是目录收录的未打包来源，两个别名拟一起验收。来源标签、打包版本和数据库里的 `pg_extension.extversion` 应分别记录。[PGSTY 扩展目录](https://github.com/pgsty/pgext/blob/main/db/universe.csv) · [规范 SQL](/zh/spec/archive/pg_zlib/#sql)

| 上游（代码许可） | 拟保留的 SQL 签名 | 调用约定 |
| --- | --- | --- |
| gzip v1.1.1（MIT） | `gzip(uncompressed bytea, compression_level integer DEFAULT -1) → bytea`、`gzip(uncompressed text, compression_level integer DEFAULT -1) → bytea`、`gunzip(compressed bytea) → bytea` | 两个压缩重载保留参数名。`-1` 取 zlib 默认值，另接受 0–9。三者均 `STRICT`，显式 NULL 级别返回 NULL。[安装 SQL](https://github.com/pramsey/pgsql-gzip/blob/v1.1.1/gzip--1.0.sql) |
| bzip v1.0.0（MIT） | `bzip2(data bytea, compression_level integer DEFAULT 9) → bytea`、`bzcat(data bytea) → bytea` | 级别 1–9，显式 NULL 返回 NULL。保留 `bzcat` 和原参数名。该标签的 Makefile 将 `EXTVERSION` 设为 `0.1.0`，由 `sql/bzip.sql` 生成安装 SQL。[安装 SQL 模板](https://github.com/steve-chavez/pg_bzip/blob/v1.0.0/sql/bzip.sql) · [Makefile](https://github.com/steve-chavez/pg_bzip/blob/v1.0.0/Makefile) |
| zstd v1.1.2（ISC） | `zstd_compress(bytea, bytea DEFAULT NULL, integer DEFAULT NULL) → bytea`、`zstd_decompress(bytea, bytea DEFAULT NULL) → bytea`、`zstd_length(bytea) → integer` | 安装 SQL 没有输入参数名。位置依次是数据、字典、级别。缺省字典为无，缺省级别为 3，数据为 NULL 返回 NULL。[安装 SQL](https://github.com/grahamedgecombe/pgzstd/blob/v1.1.2/zstd--1.1.0.sql) · [上游说明](https://github.com/grahamedgecombe/pgzstd/blob/v1.1.2/README.markdown) |
| flate v1.0.1（ISC） | `deflate(bytea, bytea DEFAULT NULL, integer DEFAULT NULL) → bytea`、`inflate(bytea, bytea DEFAULT NULL) → bytea` | 同样只有位置参数，压缩第二位是字典，第三位是级别。数据为 NULL 返回 NULL，选项为 NULL 仍要执行编解码。[安装 SQL](https://github.com/grahamedgecombe/pgflate/blob/v1.0.1/flate--1.0.1.sql) |

有参数名的旧调用可以按名绑定。pgzstd 和 pgflate 的 README 用 `data`、`dictionary`、`level` 解释位置，安装脚本没有声明这些名字。旧名保留位置调用，要用 `dict =>` 或 `level =>` 请调规范函数。两个带 `DEFAULT NULL` 的压缩函数及相应解压函数必须进入函数体处理 NULL，不能标 `STRICT`。[PostgreSQL 命名参数](https://www.postgresql.org/docs/15/sql-syntax-calling-funcs.html)

```sql
-- 拟保留的命名调用
SELECT zlib.gunzip(compressed => zlib.gzip(uncompressed => 'abc'::text, compression_level => -1));
SELECT zlib.bzcat(data => zlib.bzip2(data => decode('00ff', 'hex'), compression_level => 9));

-- 两个调用都只设级别。旧接口用 NULL 占据字典位置，规范接口可按名传级别
SELECT zlib.zstd_decompress(zlib.zstd_compress(decode('00ff', 'hex'), NULL, 5));
SELECT zlib.decompress(zlib.compress(decode('00ff', 'hex'), method => 'zstd', level => 5));
```

## pgflate 的原始流和字典 {#pgflate}

pgflate v1.0.1 用 `deflateInit2` 和 `inflateInit2` 的 `-MAX_WBITS` 模式读写 RFC 1951 raw DEFLATE。返回的 `bytea` 载荷直接从压缩数据块开始，没有 RFC 1950 头、Adler-32 尾、gzip 头或私有原长前缀。传入非 NULL 字典时，压缩端调用 `deflateSetDictionary`，解压端在读第一块前调用 `inflateSetDictionary`。`level` 省略或为 NULL 时使用 `Z_DEFAULT_COMPRESSION`。只传第三位要把第二位明确写为 NULL。[pgflate v1.0.1 线格式与参数处理](https://github.com/grahamedgecombe/pgflate/blob/v1.0.1/flate.c) · [上游公开向量](https://github.com/grahamedgecombe/pgflate/blob/v1.0.1/README.markdown) · [zlib 手册](https://zlib.net/manual.html)

| 操作 | pgflate 兼容入口 | 规范入口 |
| --- | --- | --- |
| 带字典压缩 | `zlib.deflate(body, d, 9)` | `zlib.compress(body, 'deflate', 9, d)` |
| 只指定级别 | `zlib.deflate(body, NULL, 9)` | `zlib.compress(body, 'deflate', level => 9)` |
| 读取已有字节 | `zlib.inflate(blob, d)` | `zlib.decompress(blob, method => 'deflate', dict => d)` |

这两条路径用相同的原始线格式，SQL 的参数顺序和默认值各自保留。`method => 'zlib'` 才选择 RFC 1950 包装。两端都必须事先知道 raw 的格式及字典。自动检测没有识别它的可靠依据。

从外部协议取数据时先分清包装。HTTP 的标准 `Content-Encoding: deflate` 使用 RFC 1950，应指定 `'zlib'`。PNG 的 IDAT 数据拼接后也是 zlib 流，且禁止预设字典。MySQL `COMPRESS()` 对非空输入还加四字节小端原长，须先按 MySQL 的规则拆封。[HTTP deflate](https://datatracker.ietf.org/doc/html/rfc9110#section-8.4.1.2) · [PNG 压缩方法](https://www.w3.org/TR/png-3/) · [MySQL COMPRESS](https://dev.mysql.com/doc/refman/8.4/en/encryption-functions.html#function_compress)

```sql
-- 用上游公开向量检查两个解码入口，均应还原同一明文
WITH v AS (
  SELECT decode('cb00110a182400', 'hex') AS b,
         convert_to('hello', 'UTF8') AS d,
         convert_to('hello hello hello hello', 'UTF8') AS plain
)
SELECT zlib.inflate(b, d) = plain AS legacy_ok,
       zlib.decompress(b, method => 'deflate', dict => d) = plain AS canonical_ok,
       zlib.detect(b) IS NULL AS needs_method
FROM v;
```

用 Python 标准库 `zlib.decompressobj(wbits=-15, zdict=b'hello')` 可独立复核这个向量。把等长字典换成 `world`，同样能到达流末，明文却变为 `horld horld horld horld`。改用 RFC 1950 模式则无法识别这个头。迁移测试应使用原字典与原文摘要同时校验，不能只断言解码函数成功返回。

## 旧数据的行为边界 {#legacy-data}

- **gzip 和 bzip2。** 上游 `gunzip` 可读 gzip 和无字典的 RFC 1950 zlib 流，兼容入口保留两种输入。规范入口显式指定 `'gzip'` 时只收 gzip。旧版 `gunzip`、`bzcat` 和 `inflate` 可在第一个流末返回。新解码器消费完整输入。因此拼接 gzip／bzip2 会读出后续成员，单流格式的附加字节会报错。应先抽查带尾缀的历史数据。gzip v1.1.1 的 `gzip.max_size` 是原扩展的设置，迁移时由 DBA 对应到新的输出和工作内存限额。[gzip v1.1.1](https://github.com/pramsey/pgsql-gzip/blob/v1.1.1/pg_gzip.c) · [bzip v1.0.0](https://github.com/steve-chavez/pg_bzip/blob/v1.0.0/src/pg_bzip.c) · [多帧与尾缀契约](/zh/spec/archive/pg_zlib/#framing)
- **zstd 长度。** `zstd_length` 保留 `integer` 和上游读取**首帧**声明长度的语义。有 `ZSTD_getFrameContentSize` 的构建能区分长度未知（NULL）、合法空帧（0）和坏头（错误）。超过 int32 报错。旧库的后备接口可能把未知与零合并。规范函数 `decompressed_size` 返回整个输入的可知声明长度，类型是 `bigint`，不能直接替换拼接帧上的旧查询。[pgzstd v1.1.2](https://github.com/grahamedgecombe/pgzstd/blob/v1.1.2/zstd.c)
- **zstd 解压与编码选项。** 上游 v1.1.2 在可用时先取声明长度，未知长度会报错。新解码路径须能在限额内流式处理。兼容压缩应保留原库默认的帧选项，单独与 `ZSTD_compress_usingDict` 的输出对照。规范入口开启内容校验和，两个入口可产生不同的合法 zstd 帧。字典随业务列一起备份。只备份帧头中的 ID 无法还原字典。[pgzstd 编解码](https://github.com/grahamedgecombe/pgzstd/blob/v1.1.2/zstd.c) · [Zstandard 帧与字典](https://www.rfc-editor.org/rfc/rfc8878.txt)
- **兼容判据。** 对普通有效数据先验证签名、NULL 行为与双向还原。同后端库、同编码选项再验证旧名输出逐字节一致。所有旧编解码入口受同一组资源限额和取消规则约束。旧用户依赖宽松尾缀、错误文案或特定库字节的，逐项记录差异后再切换。[资源上限](/zh/spec/archive/pg_zlib/#limits)

## 旧表达式索引与存储生成列 {#persisted-expressions}

四个上游的安装 SQL 都把编码函数声明为 `IMMUTABLE`。在 `pg_zlib` 中，兼容名 `gzip`（两个重载）、`bzip2`、`zstd_compress`、`deflate` 全部改为 `STABLE`。调用签名兼容，建索引和生成列的资格随之改变。旧解压名在 P0 也要执行运行时限额，登记为 `STABLE`。固定读首帧头的 `zstd_length` 保留 `IMMUTABLE`。[函数属性裁决](/zh/spec/archive/pg_zlib/#volatility) · [CREATE INDEX](https://www.postgresql.org/docs/15/sql-createindex.html) · [生成列限制](https://www.postgresql.org/docs/15/ddl-generated-columns.html)

| 已有对象 | 切换办法 |
| --- | --- |
| 在 `gzip(body)` 等表达式上做查找或唯一性约束 | 先查清使用的是压缩字节相等还是原文相等。若按原文判等，在原值上建立替代索引并检查重复，切换查询后再撤旧索引。若业务本来就查找外部给定的压缩字节，在普通 `bytea` 列保存原字节并索引该列。 |
| 存储生成列的表达式调用旧编码器或解码器 | 新建普通目标列，使写入路径或触发器同步维护它，再分批回填旧行。若要保留现有压缩字节，直接复制旧列。若要改用新编码，从原值重算，用原字典逐行解压比对。切换前核对 NULL、行数、唯一性及回填期间的新写入，再重建引用该列的索引和约束。 |
| 索引或生成列表达式只读 `zstd_length` | 在同一批旧帧上比对正常长度、未知长度、0、坏头和 int32 越界，再按新限定名重建并与顺序扫描结果对照。其他固定格式函数需分别核对易变性。 |

暂时保留旧表达式时，应同时冻结旧扩展、编码库及构建选项，在所有写入节点保留字典和可复现的编码向量。操作系统已换库时，在副本比较旧键、重新编码的键及顺序扫描结果，隔离混用新旧库的会话后再切换。对仍用旧不可变表达式的直接索引，确定采用同一构建后重建索引。存储生成列须从源列重算，再重建它的索引。单做 `REINDEX` 只会重读表中现存的列值。迁到新 `STABLE` 接口走上表的改表路线，自建 `IMMUTABLE` 包装会重新引入旧键问题。[表达式索引的存储方式](https://www.postgresql.org/docs/15/indexes-expressional.html) · [REINDEX](https://www.postgresql.org/docs/15/sql-reindex.html)

实现后可在空测试表上以自动提交模式逐条核对 DDL。两条编码表达式应被拒绝，最后一条首帧长度索引应能建立。

```sql
CREATE TEMP TABLE zip_ddl_probe (payload bytea);
CREATE INDEX ON zip_ddl_probe (zlib.gzip(payload));
ALTER TABLE zip_ddl_probe ADD COLUMN packed bytea
  GENERATED ALWAYS AS (zlib.compress(payload)) STORED;
CREATE INDEX ON zip_ddl_probe (zlib.zstd_length(payload));
```

## 并存与迁移顺序 {#migration}

1. **盘点原库。** 备份库、原扩展的包版本、压缩列和字典，保留可校验明文的样本。以下查询从扩展成员出发，可查出真实 schema、参数名、默认值、返回类型及 NULL 属性。

   ```sql
   SELECT e.extname, e.extversion, n.nspname, p.proname,
          pg_get_function_arguments(p.oid) AS arguments,
          pg_get_function_result(p.oid) AS result, p.proisstrict, p.provolatile
   FROM pg_extension AS e
   JOIN pg_depend AS m ON m.refclassid = 'pg_extension'::regclass
                       AND m.refobjid = e.oid AND m.deptype = 'e'
                       AND m.classid = 'pg_proc'::regclass
   JOIN pg_proc AS p ON p.oid = m.objid
   JOIN pg_namespace AS n ON n.oid = p.pronamespace
   WHERE e.extname IN ('gzip', 'bzip', 'zstd', 'flate')
   ORDER BY e.extname, p.oid::regprocedure::text;
   ```

2. **找依赖。** 视图、生成列、表达式索引、默认值和约束可能保存函数 OID。下列查询从旧函数追到直接依赖，视图通常显示为重写规则。另查应用 SQL、函数体字符串、显式写死的 schema 名和连接池预备语句。

   ```sql
   SELECT DISTINCT e.extname, m.objid::regprocedure AS old_function,
          pg_describe_object(d.classid, d.objid, d.objsubid) AS dependent_object
   FROM pg_extension AS e
   JOIN pg_depend AS m ON m.refclassid = 'pg_extension'::regclass
                       AND m.refobjid = e.oid AND m.deptype = 'e'
                       AND m.classid = 'pg_proc'::regclass
   JOIN pg_depend AS d ON d.refclassid = 'pg_proc'::regclass AND d.refobjid = m.objid
   WHERE e.extname IN ('gzip', 'bzip', 'zstd', 'flate')
   ORDER BY 1, 2, 3;
   ```

3. **并存对照。** 确认 `zlib` schema 的属主、CREATE 权限和已有对象。原函数在别的 schema 时，先安装 `pg_zlib`，保留旧扩展。显式写两边的 schema，对旧压缩列、字典、NULL 和命名调用做差分。已有同签名对象占用 `zlib` 时停止安装，先查清归属并在副本演练迁移。
4. **切换调用与依赖。** 新 SQL 使用 `zlib.` 限定名。按上节处理索引和存储生成值，重新绑定视图等对象，让连接池重新预备语句。调整 `search_path` 只影响以后解析的名字，不能改写既有依赖。回滚时保留原包、原调用及字典，可在恢复副本上复核。
5. **移除旧扩展。** 重跑依赖查询和业务读写样例，备份恢复通过后，才对已迁完的扩展分别执行如 `DROP EXTENSION gzip RESTRICT`。如有残留依赖，保留旧扩展继续处理。[PostgreSQL 依赖追踪](https://www.postgresql.org/docs/15/ddl-depend.html) · [扩展的备份和更新](https://www.postgresql.org/docs/15/extend-extensions.html)

## 来源与许可 {#provenance}

PGSTY 的新代码拟采用 Apache-2.0。上表 MIT／ISC 来源允许按各自条款移植。发布包保留原版权、许可文本及 NOTICE 归属。可复用的宽松许可回归用例须记录来源版本。对 GPL、AGPL、LGPL 和许可未明确的实现遵守合集的 clean-room 约定，只依据规范、公开接口及公开测试向量独立编写，不读取实现或复制测试代码。

| 其他研究来源 | 在本项目中的用途 |
| --- | --- |
| pgbrotli、postgresql-zlib | 目录未列明许可。Brotli 按 RFC 7932 和库公开 API 设计，postgresql-zlib 仅参考功能，两者均无旧名承诺。[目录记录](https://github.com/pgsty/pgext/blob/main/db/universe.csv) · [RFC 7932](https://www.rfc-editor.org/rfc/rfc7932.txt) |
| pgzstd_rs | MIT，仅参考 zstd 的 SQL 使用场景。后台多线程批处理不在 P0 范围。[上游项目](https://github.com/stella3d/pgzstd_rs) |
| pgcompress、已有的 compress 扩展 | 目录列为 GPL-3.0。只参考向 text／json／jsonb 解压的公开需求，本稿提供 `decompress_text`、`decompress_jsonb`。其中 `snaiffer/pg_compress` 是独立的旧上游。@Ron 的《compress》是本设计的专稿名称。[pgcompress](https://github.com/onshorechet/pgcompress) · [旧 compress 项目](https://github.com/snaiffer/pg_compress) |
| pg_lz4、pg_z | pg_lz4 对应打补丁的 PostgreSQL 存储压缩接口。pg_z 仅作多算法接口与命名对照。其短名、`*_ng` 及并行实现没有二进制或 SQL 替换承诺。[pg_lz4](https://github.com/zilder/pg_lz4) · [pg_z 公开接口](https://github.com/bmironov/pg_z) |
