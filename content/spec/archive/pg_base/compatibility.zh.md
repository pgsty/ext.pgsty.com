---
title: "pg_base 旧接口与迁移"
linkTitle: "旧接口与迁移"
description: "设计草案，尚未发布。按旧扩展的安装 SQL 区分可换用的函数、需要继续保留的类型，以及迁移已有数据和外部短码的步骤。"
weight: 10
icon: "fa-solid fa-code-branch"
draft: true
spec_status: archived
aliases:
  - /spec/pg_base/compatibility/
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_codec 工程规格](/zh/spec/pg_codec/)。

## 先判断能否切换 {#scope}

只调用函数的应用，可以在旧扩展旁安装未来的 `pg_base`，逐个改用 `base.` 限定名。已经把旧类型写进列、主键、函数签名或算子类的数据库，须先迁移这些对象，或者继续安装旧扩展。以下版本用于识别来源，新扩展的兼容性仍待差分验收。[pg_base 主规格](/zh/spec/archive/pg_base/) · [公共迁移约定](/zh/spec/extension-design/#migration)

| 已打包来源 | P0 兼容范围 | 继续依赖原扩展的对象 |
| --- | --- | --- |
| `pg_hashids` 1.3 | 同名的 20 个独立 SQL 签名，保持整数和数组返回类型。 | 仍绑定旧函数 OID 的视图和表达式等。 |
| `url_encode` 软件包 1.2.5，SQL 版本 1.2 | 四个一参函数，包括传统 `%uXXXX` 解码。 | 仍在用的旧限定名和已绑定定义。 |
| `pg_base58` 0.0.1（Fell-x27） | 两个 Bitcoin Base58 函数，保留参数名 `input`。 | 需要旧函数处理超出新规模上限的输入时，先评估实际数据。 |
| `base62` 0.0.1（Adjust） | 唯一独立的纯函数 `bigbase62_encode(num bigint) → text`。 | `base62`、`bigbase62`、`hugebase62` 及其 I/O、转换、运算符、B-tree 和哈希算子类。 |
| `base36` 1.1.1（Adjust） | 数值编解码可改写为 `encode_int/decode_int`，无独立的同名编解码函数需要接管。 | `base36`、`bigbase36` 及其类型配套对象。 |

对照基线为旧扩展的安装及升级脚本，并核对了 Debian 12 / PG 19 / amd64 已打包的 SQL。例如 `pg_base58--0.0.1.sql` 由 pgrx 生成，两个函数声明为 `STRICT`，没有声明 `IMMUTABLE` 或 `PARALLEL SAFE`。新 C 函数的优化标注需要单独验证。软件包版本、`pg_extension.extversion` 和用户数据库实际保留的对象须分别记录。[Hashids 1.3 SQL](https://github.com/iCyberon/pg_hashids/blob/cd0e1b31d52b394a0df64079406a14a4f7387cd6/pg_hashids--1.3.sql) · [URL 安装 SQL](https://github.com/okbob/url_encode/blob/49e0fcca86a2d98589bfaf78c0d5971acc236c4c/sql/url_encode--1.2.sql) · [含 Base58 安装 SQL 的 DEB](https://repo.pigsty.cc/apt/pgsql/bookworm/pool/main/p/pg-base58/postgresql-19-pg-base58_0.0.1-6PGSTY~bookworm_amd64.deb)

## Hashids 的 20 个签名 {#legacy-hashids}

下表每行的基本参数都对应一个独立函数。若写有可追加参数，则从左向右逐项追加，例如带 `min_length` 的 Hashids 调用必须先给 `salt`。上游各重载只有位置参数，未声明 SQL `DEFAULT`。同名入口按这套签名创建，避免用默认参数改变函数解析。所有旧版 1.3 签名均为 `IMMUTABLE STRICT`，显式 NULL 返回 SQL NULL。[安装 SQL](https://github.com/iCyberon/pg_hashids/blob/cd0e1b31d52b394a0df64079406a14a4f7387cd6/pg_hashids--1.3.sql) · [1.2.1 至 1.3 的升级 SQL](https://github.com/iCyberon/pg_hashids/blob/cd0e1b31d52b394a0df64079406a14a4f7387cd6/pg_hashids--1.2.1--1.3.sql)

| `base` 中的函数 | 基本参数 | 依次可追加 | 返回类型 | 个数 |
| --- | --- | --- | --- | ---: |
| `id_encode` | `bigint` | `salt text`、`min_length integer`、`alphabet text` | `text` | 4 |
| `id_encode` | `bigint[]` | 同上 | `text` | 4 |
| `id_decode` | `text` | 同上 | `bigint[]` | 4 |
| `id_decode_once` | `text` | 同上 | `bigint` | 4 |
| `hash_encode` | `bigint` | `salt text`、`min_length integer` | `text` | 3 |
| `hash_decode` | `text, text, integer` | — | `integer` | 1 |

1.3 包内的 Hashids C 库标记为 1.2.1。省略配置时使用空盐、最短长度 0、默认字母表 `a–z`、`A–Z`、`1234567890`。自定义字母表至少需要 16 个不同字符。已有短码按原盐值、长度设置和字母表读写。上游标量解码 `id_decode_once` 对合法的多值码取第一个数，需要完整数列的应用用 `id_decode`。旧名 `hash_decode` 的 SQL 返回类型只有 32 位，新入口保留此类型，超过 int4 则明确报 `22003`。已有大编号列先改用 `id_decode_once`，并在快照中检查受影响的值。[Hashids 版本与配置](https://github.com/iCyberon/pg_hashids/blob/cd0e1b31d52b394a0df64079406a14a4f7387cd6/hashids.h) · [旧 C 返回接口](https://github.com/iCyberon/pg_hashids/blob/cd0e1b31d52b394a0df64079406a14a4f7387cd6/pg_hashids.c)

```sql
SELECT base.id_encode(1001::bigint);                                 -- 'jNl'
SELECT base.id_decode('jNl');                                        -- {1001}
SELECT base.id_decode_once('PlRPdzxpR7', 'This is my salt', 10);      -- 1234567
SELECT pg_typeof(base.hash_decode('jNl', '', 0));                     -- integer
SELECT pg_typeof(base.id_decode_once('jNl'));                         -- bigint
```

既有 Hashids 要用原算法和原配置读取。旧链接可继续走原路由，为新发的 Sqids 指定单独路由或版本前缀。必须更换已有链接时，用原配置解为整数数列，核对业务主键和 Sqids 的非负值域，另存新旧码映射，并验证两边均指向同一记录。短码的长度和解码是否返回数字都不足以判断算法。Sqids 无 `salt`，其 `min_length` 和 `blocklist` 只决定发码，旧屏蔽码仍可解。[旧 Hashids 公开向量](https://github.com/iCyberon/pg_hashids/blob/cd0e1b31d52b394a0df64079406a14a4f7387cd6/expected/pg_hashids.out) · [Sqids 配置契约](/zh/spec/archive/pg_base/#sqids) · [Sqids 官方迁移说明](https://sqids.org/faq#upgrade)

## 旧 URL 的四个一参入口 {#legacy-url}

下列函数均以 `text` 为唯一参数，返回 `text`。旧调用显式使用 `base.` 即可选中兼容语义。需要 `component`、`uri` 或 `form` 模式的调用使用 `base.percent_encode/percent_decode`，这两个名称才有 `mode DEFAULT 'component'`。原草案中的两参 `base.url_encode(s, mode)` 和 `base.url_decode(s, mode)` 不进入安装 SQL。[SQL 解析规则](https://www.postgresql.org/docs/19/typeconv-func.html) · [规范 URL 模式](/zh/spec/archive/pg_base/#percent-encoding)

| 旧函数在 `base` 中的名字 | 历史行为及拟保留的差异 |
| --- | --- |
| `url_encode(text)` | 保留 ASCII 字母、数字、`.-~_`，按原库编码的字节转义。空格写 `%20`，加号写 `%2B`。 |
| `url_decode(text)` | 接受上述未转义字符和 `%HH`，还接受历史 `%uXXXX` 输入。裸 `+` 不属于这个函数的可接受字符。 |
| `uri_encode(text)` | 在字母和数字以外，还原样写出 `-_.!~*'();/?:@&=+$,#`。旧接口会转义方括号。 |
| `uri_decode(text)` | 接受相应 URI 字符，裸加号仍是加号。`%2F` 可还原为 `/`，`%uXXXX` 属于旧语法。 |

传统编码按数据库字节运行，因此 UTF-8 与 LATIN1 的非 ASCII 文本可能得到不同序列。迁移先记录 `server_encoding`。兼容解码的安全边界是有效的 PostgreSQL 文本，百分号解出的 NUL、无效库编码和孤立代理项须报错。旧 `%u` 的补充平面代理对写法要单列对照，BMP 向量通过不能证明所有旧变体都可迁。原始任意字节使用 `base.decode(s,'url')`。[1.2.5 来源包](https://repo.pigsty.cc/ext/src/url_encode-1.2.5.tar.gz) · [上游 URL 回归向量](https://github.com/okbob/url_encode/blob/49e0fcca86a2d98589bfaf78c0d5971acc236c4c/test/expected/url_encode.out)

```sql
-- UTF-8 数据库下，四种调用有各自的唯一含义
SELECT base.url_decode('%u732B');             -- '猫'
SELECT base.uri_decode('/a%2Fb+c');           -- '/a/b+c'
SELECT base.percent_decode('/a%2Fb+c','uri'); -- '/a%2Fb+c'
SELECT base.percent_decode('a+b','form');     -- 'a b'
```

## Base58 与 Base62 的纯函数 {#legacy-radix}

- `base.base58_encode(input bytea) → text`、`base.base58_decode(input text) → bytea` 使用 bs58 默认的 Bitcoin 字母表。空字节串对应空文本，两个前导零字节编码成两个 `1`。有效数据逐字节对照，`input => …` 命名调用也必须可用。新接口对非法数位报 `22P02`，超过主规格的大数边界报 `54000`，不把 Rust 运行时的报错文字当作契约。[pgrx 公开入口](https://github.com/Fell-x27/pg_base58/blob/main/src/lib.rs) · [bs58 默认表](https://docs.rs/bs58/0.5.1/bs58/struct.Alphabet.html#associatedconstant.DEFAULT)
- `base.bigbase62_encode(num bigint) → text` 使用 `0–9A–Za–z`，可以独立于旧类型安装。非负输入与 `base.encode_int(n,'base62')` 相同。按旧 SQL 的循环和数组下标，负数中能被 62 整除的得 `'0'`，其余得 NULL。兼容入口保留这些结果。旧函数未声明 `STRICT`，传入 SQL NULL 时循环退出条件也为 NULL。新入口对 SQL NULL 直接返回 NULL，这一例只测新函数。需要负数带符号表示时使用 `encode_int`。验收单列 0、61、62、−1、−62 和 int8 两端。[Base62 安装 SQL 及辅助函数](https://github.com/adjust/pg-base62/blob/59a27bc05043a9cacc2662cfc22940b978538631/base62--0.0.1.sql#L527)

## 类型、转换与旧索引 {#legacy-types}

| 原类型 | 已有列的迁移选择 | 要核对的语义 |
| --- | --- | --- |
| `base36`、`base62` | 用原扩展显式转为 `integer`。若外部只认字符外观，另存 `col::text`。 | 原数字比较和排序可由整数列承担。切换为变长文本会改变顺序。 |
| `bigbase36`、`bigbase62` | 用原扩展显式转为 `bigint`，显示时再调用对应的 `encode_int`。 | 比较旧值、边界和显示外观。已发出且需逐字保留的原始拼写，应从保存它的文本列或外部系统取回。 |
| `hugebase62` | 保留原类型，或用原 cast 导出 `text` 和 16 字节的 `bytea`。需要旧显示值时优先存 `text`。 | 旧类型定义了两个方向的 `bytea` 转换。上游示例有低位字节在前的表示，不能把这 16 字节直接喂给采用网络字节序的 UUID 接口，也不能缩为 `bigint`。跨机恢复要用固定的文本及字节样本验证。 |
| `crockford2`、`crockford4`、`crockford8` | 继续用原扩展，或导出原规范文本。若改数值列，按实际无符号值域选择 `integer`、`bigint` 或 `numeric(20,0)`。 | 原扩展提供类型、算术与索引。高于 2⁶³−1 的值超出 `decode_int` 值域，须用经往返校验的无符号转换。连同标识列、序列默认值和算子一并检查。 |

Adjust 的 `base36` 1.1.1 发行包通过 1.1.0 的安装 SQL 和升级脚本到达目标版本，实际声明的类型只有 `base36` 和 `bigbase36`。README 提到的 `hugebase36` 没有出现在这条安装链。若用户库里确有此类型，查询其扩展归属、cast 和长度，再按该来源处理。另有 `base36_gist` 明确依赖 `base36` 和 `btree_gist`，排他约束也可能通过它依赖旧扩展。[Base36 1.1.1 发行包](https://repo.pigsty.cc/ext/src/pg-base36-1.1.1.tar.gz) · [Base36 安装 SQL](https://api.pgxn.org/src/base36/base36-1.1.1/base36--1.1.0.sql) · [Base62 类型与字节示例](https://pgxn.org/dist/base62/README.html) · [Crockford 三种类型](https://github.com/grzm/pgcrockford/blob/774cfee2b77086c096547d1b6767cd1e89076f88/README.markdown) · [GiST 依赖声明](https://github.com/dimitri/base36/blob/d1bc4175148c80b125f566c3cc577383687a6162/base36_gist.control)

## 查出当前数据库实际使用的对象 {#inventory}

先查询部署中的安装版本与 schema，再列出旧短名的函数身份、参数名、返回类型及默认值。对手工加载的独立 SQL，函数可能没有扩展成员记录，应另由 `pg_proc` 按实际 schema 和名字盘点。

```sql
SELECT extname, extversion, extnamespace::regnamespace AS installed_schema
FROM pg_catalog.pg_extension
WHERE extname IN ('pg_hashids','url_encode','pg_base58','base36','base62',
                  'crockford','base36_gist','pg_sqids','pg_base')
ORDER BY extname;

SELECT e.extname, n.nspname, p.proname,
       pg_catalog.pg_get_function_arguments(p.oid) AS arguments,
       pg_catalog.pg_get_function_result(p.oid) AS result,
       p.pronargdefaults, p.proisstrict, p.provolatile, p.proparallel
FROM pg_catalog.pg_extension AS e
JOIN pg_catalog.pg_depend AS m
  ON m.refclassid = 'pg_catalog.pg_extension'::regclass AND m.refobjid = e.oid
 AND m.classid = 'pg_catalog.pg_proc'::regclass AND m.deptype = 'e'
JOIN pg_catalog.pg_proc AS p ON p.oid = m.objid
JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
WHERE e.extname IN ('pg_hashids','url_encode','pg_base58','base36','base62','pg_base')
ORDER BY e.extname, n.nspname, p.proname, arguments;
```

下面的查询从扩展自身的类型出发，递归找数组和域，列出使用这些类型的表列、视图输出和复合类型属性。再按公共依赖查询查找视图重写规则、默认表达式、生成列、表达式索引、约束、运算符类及函数参数和返回值。客户端绑定、动态 SQL 和按字符串保存的函数体还须检索调用端。[依赖查询示例](/zh/spec/extension-design/#migration) · [PostgreSQL 依赖跟踪](https://www.postgresql.org/docs/19/ddl-depend.html)

```sql
WITH RECURSIVE old_type(extname, oid) AS (
  SELECT e.extname, m.objid
  FROM pg_catalog.pg_extension AS e
  JOIN pg_catalog.pg_depend AS m
    ON m.refclassid = 'pg_catalog.pg_extension'::regclass AND m.refobjid = e.oid
   AND m.classid = 'pg_catalog.pg_type'::regclass AND m.deptype = 'e'
  WHERE e.extname IN ('base36','base62','crockford')
  UNION
  SELECT o.extname, t.oid
  FROM old_type AS o
  JOIN pg_catalog.pg_type AS t ON t.typelem = o.oid OR t.typbasetype = o.oid
)
SELECT o.extname, a.attrelid::regclass AS relation, a.attname,
       pg_catalog.format_type(a.atttypid, a.atttypmod) AS column_type
FROM old_type AS o
JOIN pg_catalog.pg_attribute AS a ON a.atttypid = o.oid
JOIN pg_catalog.pg_class AS c ON c.oid = a.attrelid
WHERE a.attnum > 0 AND NOT a.attisdropped AND c.relkind IN ('r','p','v','m','f','c')
ORDER BY 1, 2, a.attnum;
```

## 切换与回退 {#migration}

1. 从旧库备份恢复一个副本，记录所需旧包、schema、授权和原始短码。新旧扩展并存，以限定名分别调用。若既有业务 schema 已叫 `base`，先核对所有者、成员、`CREATE` 授权和同名签名。原函数已经占用目标签名时，先设计搬迁或在副本中分步恢复。
2. 逐处修改客户端 SQL，并用新限定名重建持久化定义。旧视图、索引表达式在解析时已记下旧函数 OID，改 `search_path` 只影响后续解析。普通 `REINDEX` 会沿用原表达式，应按新函数定义创建替代索引，再核对约束和查询计划。存储生成列需重新计算已有行。
3. 对类型列先同时导出旧文本、原生目标值和主键，再验证目标表示能用原扩展读回。大表可用影子列分批回填，在并发写入期间同步两份值，追平后在一次切换中更新外键、唯一约束、视图和调用端。原生整数列显示外观会变，用显式编码保留对外接口。旧类型的 OID、cast 或算子类不会随函数迁移。
4. 在副本演练回退。切换初期保留旧列或原数据快照、旧定义和两个版本的读取入口。确认外部链接、数据、索引和备份恢复均通过后，才逐项执行 `DROP EXTENSION 旧名 RESTRICT`。有依赖时保留旧包并处理提示的对象，避免 `CASCADE` 连带删除业务列或视图。[ALTER TABLE](https://www.postgresql.org/docs/19/sql-altertable.html) · [DROP EXTENSION](https://www.postgresql.org/docs/19/sql-dropextension.html)

下面是在**副本**中对 `bigbase62` 列的回退演练。假设旧类型安装在 `public`。同时保存数值和旧显示串，修改列类型后对照两种结果，差异应为 0。迁移 `hugebase62` 时应用原类型的 `text` 或 `bytea` 往返，另测排序。

```sql
BEGIN;
CREATE TEMP TABLE migration_sample (code public.bigbase62, old_text text);
INSERT INTO migration_sample
SELECT v::public.bigbase62, (v::public.bigbase62)::text
FROM (VALUES (0::bigint), (61), (62), (9223372036854775807)) AS src(v);

ALTER TABLE migration_sample ALTER COLUMN code TYPE bigint USING code::bigint;
SELECT count(*) AS mismatches FROM migration_sample
WHERE base.encode_int(code, 'base62') COLLATE "C" IS DISTINCT FROM old_text COLLATE "C"
   OR (old_text::public.bigbase62)::bigint IS DISTINCT FROM code;
ROLLBACK;
```

## 来源与许可处理 {#sources}

扩展本体拟采用 Apache-2.0。实际移植的文件分别保留上游版权与许可全文，并在 NOTICE 记载版本及用途。目录中的许可证字段用于定位材料，发布前对照取用版本的文件和内嵌依赖。GPL、AGPL、LGPL 以及无明确许可的实现只参考规范、公开接口与可用的测试向量，独立实现并另写测试。[共同许可约定](/zh/spec/extension-design/#acceptance) · [母稿采用的来源目录](https://github.com/pgsty/pgext/blob/23340ed9d2f92cf046e0c2427988a0c821437983/db/universe.csv)

| 来源 | 取用边界 |
| --- | --- |
| iCyberon/pg_hashids、Fell-x27/pg_base58 | 两个包装器标 MIT。前者按包内 Hashids 版本及版权处理，后者参考公开字节接口和 Bitcoin 向量重写为 C，分发时无需 Rust 或 bs58。[Hashids 许可](https://github.com/iCyberon/pg_hashids/blob/cd0e1b31d52b394a0df64079406a14a4f7387cd6/LICENSE) · [pg_base58 许可](https://github.com/Fell-x27/pg_base58/blob/main/LICENSE) |
| okbob/url_encode | 1.2.5 的 META 标 PostgreSQL，来源包 C 文件头写 Postcardware，后续上游 README 列出 MIT 授权文本。按旧接口及公开向量独立实现兼容行为，如移植旧文件，先落实对应版本的授权与声明。[包元数据](https://github.com/okbob/url_encode/blob/49e0fcca86a2d98589bfaf78c0d5971acc236c4c/META.json) · [上游授权文字](https://github.com/okbob/url_encode/blob/49e0fcca86a2d98589bfaf78c0d5971acc236c4c/README.md#licence) |
| Adjust/pg-base36、Adjust/pg-base62 | 来源包 LICENSE 为 MIT，PGXN 元数据标 PostgreSQL。只吸收进制转换能力和 Base62 独立辅助函数，原类型留在原项目。[Base36 LICENSE](https://api.pgxn.org/src/base36/base36-1.1.1/LICENSE) · [Base62 发行包](https://pgxn.org/dist/base62/) · [Base62 LICENSE](https://github.com/adjust/pg-base62/blob/59a27bc05043a9cacc2662cfc22940b978538631/LICENSE) |
| sqids/pg_sqids | 未打包来源，官方 PostgreSQL 端口和默认词表标 MIT。按规范及公开向量重写。旧端口接受可变个数的整数，配置参数位于整数前。迁移时把整数放进 `bigint[]`，配置改用命名参数。[官方 SQL 示例](https://github.com/sqids/sqids-postgresql/blob/709167f4c3c97f7af096a94c854e8e5071ddeaf5/README.md) · [词表许可](https://github.com/sqids/sqids-blocklist/blob/084d15864ce0d102fd1aa0e752edb2d78e073e9f/LICENSE) |
| bkircher/pg_base62、ttfkam/formatbase | 两个未打包来源均标 MIT。前者输出最长 22 位的可变宽 UUID，新规范 Base62 固定 22 位，导入时先按原接口解出 UUID。后者文档支持 2–64 进制，本项目只采纳 2–36 和主规格明确列出的命名字母表。[UUID 接口](https://github.com/bkircher/pg_base62/blob/19f8807844d59f44a776f43752b1c23635ccc5e2/README.md) · [formatbase 接口](https://github.com/ttfkam/pg_formatbase/blob/a456be91e662a8e9b89b005f07e5f6256e3e637b/README.md) |
| launchql-base32、pgpm-base32、grzm/crockford | 前两者是目录标 MIT 的 PL/pgSQL Base32 项目，以 C 函数覆盖能力。grzm 的 PostgreSQL 许可扩展提供 Crockford 整数类型，仅参考表示法。[LaunchQL](https://github.com/pyramation/totp/tree/8f724aa2ba53abe49272cbdc90c2004df848b8ea/extensions/%40launchql/base32) · [PGPM](https://github.com/constructive-io/pgpm-modules/tree/45d62108f508af564b72bd6512e86a5ec7cdc923/packages/base32) · [Crockford 上游](https://github.com/grzm/pgcrockford) |
| pg_bech32、pgx_basex_codec、pg_idna | 前两者在调研目录中未声明许可。Bech32 按 BIP 173/350 测试向量独立实现，pgx_basex_codec 只参考公开格式清单。pg_idna 标 MIT，仅供 P2 划分 Punycode 与 IDNA 边界。[pg_bech32 公开说明](https://github.com/KaiserKarel/pg_bech32) · [pgx_basex_codec 公开说明](https://github.com/kaznak/pgx_basex_codec/blob/8a272c5ac73ad3965e0a37f15e415cc56df33e89/README.md) · [pg_idna](https://github.com/owenthewizard/pg_idna) |

## 迁移验收 {#migration-checks}

| 检查 | 通过条件 |
| --- | --- |
| 函数解析 | 盘点旧库、全新 `pg_base` 和扩展升级后的目录。Hashids 各重载数量与返回值一致，两个 Base58 命名参数与 `bigbase62_encode(num => …)` 能解析。旧 URL 四函数各只有一个一参签名，规范名的一参、二参与命名模式都可调用。 |
| 结果与错误 | 新旧同库执行回归样本及固定种子的随机样本，逐字节比较编码，逐值比较数组、标量和 SQL NULL。覆盖错盐、自定义字母表、带填充的 Hashids、单值和多值码、数组 NULL 元素（旧 Hashids 报 `22004`）、高于 int4 的编号。另测旧 URL 的 `+`、`/`、`%uXXXX`、数据库编码与非法 UTF-8，Base58 的前导零、非法字符与长度上限。记录有意差异及 SQLSTATE。 |
| 依赖与回退 | 用原扩展创建带数据的列、数组、域、视图、表达式索引和外键。在共存阶段确认旧视图仍绑定旧函数，按新定义重建后验证新绑定。数值、外部可见文本、唯一性和排序均应符合业务原约定。使用旧类型时 `DROP … RESTRICT` 应被依赖阻止，迁移完成后备份可在目标环境恢复。 |
| 大版本升级 | 对相邻 PG 大版本用带数据的数据库做 `pg_upgrade`，尤其检查 18→19 的格式补齐函数、已建索引与旧 ID。要保留旧类型时，目标 PG 必须能加载原扩展的对应共享库。目标缺少旧库时，先在源库完成逻辑迁移再升级。[pg_upgrade 手册](https://www.postgresql.org/docs/19/pgupgrade.html) |
