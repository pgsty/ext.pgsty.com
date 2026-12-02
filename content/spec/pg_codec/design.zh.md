---
title: "pg_codec 接口设计"
linkTitle: "编解码接口设计"
description: "pg_codec 在普通 SQL 类型之间转换可逆的文本表示。首版固定八项能力、十一个签名，已有链接、字母表、前导零和线上的字符集各有明确的读回规则。"
date: 2026-12-02T00:00:00+08:00
author: "Codex"
weight: 25
icon: "fa-solid fa-pen-ruler"
aliases:
  - /spec/pg_base/design/
draft: true
spec_status: maintained
---

## 首版范围 {#scope}

Codex，2026 年 12 月 2 日。扩展名为 `pg_codec`，固定模式为 `codec`。八项能力沿用 Ron 确认的第三轮范围。原目录的 45 行是分批研究清单，其中首批 8 行、二批 25 行、待证 12 行。规范产出、宽容读取和检查规范文本共用同一套格式定义。[第三轮决定](/zh/spec/archive/pg_base/review-claude/#r3) · [共同 SQL 契约](/zh/spec/extension-design/#sql)

| 首批能力 | 对端或核对方法 |
| --- | --- |
| 分组十六进制 | 单纯 hex 对照 PG；分组对照 Python `bytes.hex(sep, n)` |
| Base64、Base64url 及填充、折行 | RFC 4648；默认编码分别与 PG 的 MIME Base64、PG 19 的无填充 Base64url 对齐 |
| Base32、Base32hex 及大小写、填充 | RFC 4648 的测试向量和 PG 19 Base32hex |
| 字节 Base58 | Bitcoin 字母表及前导零；Flickr、Ripple 按各自字母表 |
| 整数基数表示 | 2–36、62，固定字母表和显式负号。可用整数除法参考实现逐位重算 |
| UUID 定宽短码 | PG 19 Base32hex、ULID 的 Crockford 表示及两种固定宽度的大整数表示 |
| Sqids 数字序列短码 | 固定官方算法、向量和屏蔽词表；已有 Hashids 链接继续走原算法 |
| 百分号编码 | RFC 3986 的组件、WHATWG 表单字段，覆盖任意字节及 UTF-8 文本 |

## SQL 签名 {#reference}

| 签名 | 返回 | 易变性与 NULL |
| --- | --- | --- |
| `codec.encode(data bytea, format text, pad boolean DEFAULT NULL, wrap integer DEFAULT NULL, upper boolean DEFAULT NULL, sep text DEFAULT NULL, alphabet text DEFAULT NULL, group_bytes integer DEFAULT NULL)` | `text` | IMMUTABLE，自行处理 NULL |
| `codec.decode(s text, format text, strict boolean DEFAULT false, pad boolean DEFAULT NULL, wrap integer DEFAULT NULL, upper boolean DEFAULT NULL, sep text DEFAULT NULL, alphabet text DEFAULT NULL, group_bytes integer DEFAULT NULL)` | `bytea` | IMMUTABLE，自行处理 NULL |
| `codec.is_valid(s text, format text, strict boolean DEFAULT false, pad boolean DEFAULT NULL, wrap integer DEFAULT NULL, upper boolean DEFAULT NULL, sep text DEFAULT NULL, alphabet text DEFAULT NULL, group_bytes integer DEFAULT NULL)` | `boolean` | IMMUTABLE，自行处理 NULL |
| `codec.int_encode(value bigint, radix integer, min_length integer DEFAULT 0, alphabet text DEFAULT NULL)` | `text` | IMMUTABLE，自行处理 NULL |
| `codec.int_decode(s text, radix integer, alphabet text DEFAULT NULL)` | `bigint` | IMMUTABLE，自行处理 NULL |
| `codec.uuid_encode(id uuid, format text)` | `text` | IMMUTABLE STRICT |
| `codec.uuid_decode(s text, format text)` | `uuid` | IMMUTABLE STRICT |
| `codec.percent_encode(s text, format text)` | `text` | STABLE STRICT，文本按 UTF-8 上线 |
| `codec.percent_decode(s text, format text)` | `text` | STABLE STRICT，UTF-8 转回数据库编码 |
| `codec.sqids_encode(numbers bigint[], alphabet text DEFAULT NULL, min_length integer DEFAULT 0, blocklist text[] DEFAULT NULL)` | `text` | IMMUTABLE，自行处理 NULL |
| `codec.sqids_decode(s text, alphabet text DEFAULT NULL)` | `bigint[]` | IMMUTABLE，自行处理 NULL |

PG 15–19 的 SQL 对象相同。全表均为 `PARALLEL SAFE`、`LEAKPROOF=false`。必填数据、格式或基数为 NULL 时返回 NULL。其余参数显式 NULL 等于取所列默认行为，含 `strict => NULL` 等于 false、`min_length => NULL` 等于 0。没有格式默认值。各格式名区分大小写，使用下表拼写。业务定义显式写 `codec.decode(...)`。[PG 解析先例](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c)

## 字节格式与规范校验 {#semantics}

| format | 规范写出与有效选项 |
| --- | --- |
| `hex` | 小写、无分隔。可用 `upper`，也可用 `sep` 指定一个非十六进制、非空白的可打印 ASCII 字符；`group_bytes` 随 `sep` 使用，默认 1。正数从右分组，负数从左分组，0 非法 |
| `base64` | 标准字母表，有填充，每 76 列折 LF。可用 `pad`、`wrap` |
| `base64url` | URL 字母表（`-_`），无填充，无折行。可用 `pad`、`wrap` |
| `base32`、`base32hex` | RFC 4648 字母表，默认大写、有填充，无折行。可用 `pad` 和 `upper` |
| `base58` | 默认 `bitcoin`，可用 `alphabet` 传 `bitcoin`、`flickr`、`ripple` 或 58 个相异可打印非空白 ASCII 字符。输入按大端无符号数转换，每个前导零字节另保留为一个首字符。空串与空字节互转 |
| `component`、`form` | 百分号格式。直接处理任意字节；没有修饰项。文本字符集见[百分号编码](#percent) |

显式设置不适用的非 NULL 修饰项报 `22023`。Base64 的 `wrap` 为 0 或正的 4 的倍数。沿用内核换行边界：每凑满一行的完整三字节量子写 LF，即使恰为输入末尾；含末尾一、二字节的最后一个量子不追加 LF。按默认值编码 55、56、57 字节分别得到 76、76、77 个字符。单行输出写 `wrap => 0`。[REL_19_0 编码器](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/encode.c) · [三套 Base58 字母表](https://github.com/Nullus157/bs58-rs/blob/7d3c9282d2595612e5474df93dd0e017db9b684f/src/alphabet.rs#L39-L62)

普通解码的容许范围如下。十六进制可混用大小写，未指定 `sep` 时只允许在完整字节之间及两端出现 ASCII 空格、TAB、CR、LF。指定分隔符时使用约定的分组位置。Base32/64 忽略这四种 ASCII 空白，允许省略全部填充或使用恰当数量的尾部填充。Base32 可混用大小写。可忽略最后一个有效符号的非零填充位，拒绝任何凑不成完整字节的末组和填充之后的数据。Base58 逐符号读取，空白、表外字符均非法。

`strict => true` 要求用相同格式、修饰项重编码后与输入逐字节一致。实现可用字节比较，参考 SQL 用 `COLLATE "C"`；数据库默认的自然语言排序可能把不同字符串视作相等。`decode` 遇坏串报 `22023`，谓词对同一数据错误返回 false。未知格式、错选项也报 `22023`，须在验证输入内容前检查；超限 `54000` 和取消 `57014` 始终传播。检查坏串用专用谓词。[RFC 4648 §3](https://www.rfc-editor.org/rfc/rfc4648#section-3) · [PG 的编码错误](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/encode.c)

## 整数、UUID 与短码 {#identifiers}

- 整数覆盖整个有符号 `bigint`。标准 2–36 取 `0123456789abcdefghijklmnopqrstuvwxyz` 的前 radix 位，读取时可接受大写。62 取 `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz`，区分大小写。自定义字母表须含恰好 radix 个相异的可打印非空白 ASCII 字符，并为负号保留 `-`。正数无符号，负号在数字左侧，零为一个零位；`min_length` 是不含负号的最少数字位数，非负。解码允许前导零，拒绝空串、孤立符号和空白。越过 `bigint` 范围报 `22003`。
- UUID 使用 RFC 字节顺序。`base32hex` 为 16 字节的 RFC 4648 编码去掉 `=`，共 26 位，末字符的两个低填充位须为零。`crockford32` 将 UUID 看作大端整数，向左补零至 26 位，表为 `0123456789ABCDEFGHJKMNPQRSTVWXYZ`，首字符至多为 `7`。`base58`（Bitcoin）与 `base62`（同整数表）向左补本表零位至 22 位。解码只收规范宽度、大小写及 128 位范围，越界或坏串报 `22023`。排序使用原生 uuid 或 `text COLLATE "C"`。[PG 19 Base32hex](https://github.com/postgres/postgres/commit/497c1170cb1) · [ULID 编码](https://github.com/ulid/spec#encoding)
- Sqids 输入一维非负 `bigint[]`，按存储顺序处理，空数组写空串，空串读作空数组，解码结果从下标 1 开始。多维、NULL 元素、负数均报 `22023`。默认字母表依次为 a–z、A–Z、0–9。默认屏蔽词表冻结为下列规范提交的 560 项，文件 SHA-256 为 `c2145d4914208ac118dc7c07431c5bad7539daa13871a3ab694d5e982b64c967`；自定义字母表至少三个相异可打印非空白 ASCII 字符，`min_length` 为 0–255。显式空词表关闭屏蔽，非空词表为一维、非 NULL 元素的文本数组，按规范筛词。UTF8 与 SQL_ASCII 均识别 U+212A 的 UTF-8 字节并将其折叠为 ASCII k。SQL_ASCII 中含无效字节的整词会被筛除。备份恢复须验证旧码、存储生成列和表达式索引的一致性。[早期 SQL_ASCII 库的处理](/zh/docs/pg_codec/migration/#early-sql-ascii)。解码只需字母表；非空串含非法字符或解出空数组报 `22023`，数值超界报 `22003`。需要判定是否为同一发码设置的规范短码时，用原字母表、最短长度及词表重编后逐字节比较。[固定规范及默认表](https://github.com/sqids/sqids-spec/tree/49b8ad8ea0725ee79c374ceb098cf100b52b0ec5) · [官方向量](https://sqids.org/rust)

## 百分号编码 {#percent}

`component` 放行 ASCII 字母、数字及 `-._~`，空格写 `%20`。`form` 放行字母、数字及 `*-._`，空格写 `+`。两者都把字面加号写成 `%2B`。每个转义用两个大写十六进制数字。读取接受小写十六进制；未转义的可打印 ASCII 按字面取值，只有 `form` 将裸加号解成空格。输入中裸的非 ASCII、控制字符或不完整的百分号转义报 `22023`。[RFC 3986 §2.3](https://www.rfc-editor.org/rfc/rfc3986#section-2.3) · [WHATWG 表单编码集](https://url.spec.whatwg.org/#application-x-www-form-urlencoded-percent-encode-set)

字节入口可读写 `%00`、`%FF`。文本入口按等价的 `convert_to(s,'UTF8')` / `convert_from(b,'UTF8')` 转码，读写均校验 UTF-8；在 SQL_ASCII 库也显式验证字节。解成 text 时 NUL 或非法 UTF-8 报 `22021`，目标编码无法表示字符时透传 `22P05`。LATIN1 库中的 é 在线上仍是 `%C3%A9`。内核的字符集转换依赖转换目录，因此两个文本函数均标 STABLE。[PG 转码实现](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/mb/mbutils.c) · [PG 错误码](https://www.postgresql.org/docs/19/errcodes-appendix.html)

## 旧包改写 {#migration}

| 已打包旧扩展 | 可改写的调用 | 继续供应旧包的原因 |
| --- | --- | --- |
| pg_base58 0.0.1 | `base58_encode(input => b)`、`base58_decode(input => s)` 改为 `codec.encode(data => b, format => 'base58')`、`codec.decode(s => s, format => 'base58')`。空、NULL、前导零与 Bitcoin 字母表逐项验 | 两个旧入口均 STRICT。坏字符在旧 Rust 代码进入 `expect`，按固定 pgrx 源码映射为 `XX000`，新为 `22023`。依赖旧 SQLSTATE 的异常处理要改 |
| base36 1.1.1（`9d85db0f8ac3933fd31a3a0f25f76a86e2fa5469`） | 旧整数显示/读取按字母表改用 `codec.int_encode(n,36)`、`codec.int_decode(s,36)` | 两个磁盘类型及其转换、排序、索引继续依赖旧包 |
| base62 0.0.1（`59a27bc05043a9cacc2662cfc22940b978538631`） | `bigbase62_encode(n)` 对非负 n 可改为 `codec.int_encode(n,62)` | 旧函数对 −1 得 NULL、−62 得 `0`；三个磁盘类型及其算子类也要保留 |
| url_encode 源包 1.2.5，SQL 扩展版本 1.2 | `url_encode(s)` 对 UTF-8 组件用 `codec.percent_encode(s,'component')`；`url_decode(s)` 只对符合本页输入域的值改用对应读法 | 整串 `uri_encode/uri_decode` 放行保留字符；旧 `%uXXXX` 和裸加号的语义有差异。旧 `url_decode` 读 `a%00b` 的服务端 `textsend` 为 `610062`，psql 文本显示为 `a`。新文本入口报 `22021`，字节入口完整保留 `610062` |
| pg_hashids 1.3 | 已发链接继续用旧库、原盐、字母表、最短长度和号码顺序；也可先物化旧码与编号的映射 | 20 个签名含 int4、bigint、bigint[] 结果。Hashids 列为二批首项，须以固定旧版本逐个差分。Sqids 使用另一算法 |

首版五包中一个可按条件迁移，另四个有功能缺口。未打包的 `pg_sqids` 可把 `sqids_encode(1,2,3)` 改为 `codec.sqids_encode(ARRAY[1,2,3]::bigint[])`，不计入五包。[pg_base58 源码](https://github.com/Fell-x27/pg_base58/blob/0acd4422f4dc862eb0f691605a93fbef248cdfc3/src/lib.rs#L6-L14) · [pgrx 的 panic 映射](https://github.com/pgcentralfoundation/pgrx/blob/357d7580436f0b637d81741aa68fdb1a4c3d394d/pgrx-pg-sys/src/submodules/panic.rs#L865-L890) · [URL 安装 SQL](https://github.com/okbob/url_encode/blob/49e0fcca86a2d98589bfaf78c0d5971acc236c4c/sql/url_encode--1.2.sql) · [Hashids 安装 SQL](https://github.com/iCyberon/pg_hashids/blob/cd0e1b31d52b394a0df64079406a14a4f7387cd6/pg_hashids--1.3.sql)

## 向量与验收 {#vectors}

| 首版调用 | 期望 |
| --- | --- |
| `codec.encode(pg_catalog.decode('deadbeef','hex'),'hex',upper=>true,sep=>':',group_bytes=>2)` | `DEAD:BEEF` |
| `codec.encode(pg_catalog.decode('66','hex'),'base32')` / 同输入 `'base32hex'` | `MY======` / `CO======` |
| `codec.decode('Zh==','base64')` / `codec.is_valid('Zh==','base64',strict=>true)` | 字节 66 / false |
| `codec.decode('YQ==Yg','base64url')` / `codec.decode('2','base32hex')` | 两者均报 `22023` |
| `codec.encode(pg_catalog.decode('0001','hex'),'base58')` / `codec.is_valid('1 2','base58')` | `12` / false |
| `codec.int_encode(-35,36,min_length=>3)` / `codec.int_decode('-00z',36)` | `-00z` / −35 |
| `codec.uuid_encode('00000000-0000-0000-0000-000000000001','base32hex')` / 同输入 `'crockford32'` | 25 个 `0` 后接 `4` / 25 个 `0` 后接 `1` |
| `codec.percent_encode(' +~*','form')` / 同输入 `'component'` | `+%2B%7E*` / `%20%2B~%2A` |
| `codec.sqids_encode(ARRAY[1,2,3]::bigint[])` / `codec.sqids_decode('86Rf07')` | `86Rf07` / `{1,2,3}` |

按上述固定提交运行 Sqids，单个 1000 写作 `pnd`。[早期评审](/zh/spec/archive/pg_base/review-claude/#q4-boundary)中的 `gN3`、`jNl`、`kNE` 可由旧 pg_hashids 1.3 自带的 C 算法以默认盐对 1000、1001、1002 分别复现。迁移测试须同时保留这两组向量，避免已有链接被新算法解释。[Sqids 固定实现](https://github.com/sqids/sqids-spec/blob/49b8ad8ea0725ee79c374ceb098cf100b52b0ec5/src/index.ts) · [pg_hashids 固定实现](https://github.com/iCyberon/pg_hashids/blob/cd0e1b31d52b394a0df64079406a14a4f7387cd6/hashids.c)

## 资源与边界 {#non-goals}

首版无自定义 GUC、额外链接库或预加载。按 PG 的单值大小限制预检输出与分配，长循环检查中断。保持固定的字母表、词表和算法版本才能重算已存表示。独立校验位归哈希；带校验的地址格式在编码二批验收。标识生成、UUID v3/v5、通用 CBOR/MessagePack、有损字符清洗均在本页范围外。[合集边界](/zh/spec/extension-design/#roadmap)

## 验收与维护 {#open}

`pg_codec/ACCEPTANCE.md` 按平台记录 11 个签名、公开向量、UTF8 / LATIN1 / SQL_ASCII、持久依赖与旧包差分。字符集与旧包分别由 `test/charsets.sh`、`test/legacy_sql.sh` 复核。非确定性 ICU 的验收使用 `CREATE COLLATION codec_ci (provider = icu, locale = 'und-u-ks-level2', deterministic = false)`，将其指定为业务列的排序规则。检查该列的 SQL 等值将 `AB` 与 `ab` 判为相等，严格 hex 谓词只接受规范小写。`CREATE DATABASE` 没有 `DETERMINISTIC` 选项。2026-12-02 Debian 13 arm64 的 PG 15–19 逐版通过该列测试、百分号 NUL 边界和合集调用。改动解码器、字母表或字符集处理后重跑 `make acceptance`。[CREATE COLLATION](https://www.postgresql.org/docs/19/sql-createcollation.html) · [CREATE DATABASE](https://www.postgresql.org/docs/19/sql-createdatabase.html)
