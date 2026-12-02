---
title: "pg_codec 早期设计稿"
linkTitle: "pg_codec"
weight: 50
icon: "fa-solid fa-font"
description: "保留 pg_codec 初步调研时的功能范围、备选接口和取舍依据。当前安装名与接口以共同设计约定为准。"
no_list: true
draft: true
spec_status: archived
aliases:
  - /spec/pg_base/
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_codec 工程规格](/zh/spec/pg_codec/)。

## 范围与优先级 {#scope}

母稿为 @Ron 于 2026 年 11 月 30 日起草的《PGSTY 扩展合集 PRD》。本规格约定将要实现的 SQL 行为。PG 15–19 是验证目标，以下示例给出期望值，发布前须用扩展本身复核。[共同设计约定](/zh/spec/extension-design/) · [旧接口与迁移明细](/zh/spec/archive/pg_base/compatibility/)

| 优先级 | 交付范围 |
| --- | --- |
| P0 | 二进制的十六进制、PG escape、Base64 系列、Base32 系列、Base36、三套 Base58、Base62 与百分号编码。另提供整数进制转换、定长 UUID、三种 URL 文本模式、Sqids，以及五个已打包来源中可独立使用的兼容函数。 |
| P1 | Base58Check、Bech32 与 Bech32m、Base45、Adobe ASCII85、ZeroMQ Z85、z-base-32。涉及校验和、前缀或分组限制的格式逐项验收。 |
| P2 | basE91、MIME quoted-printable、单个 Unicode 标签的 Punycode。是否增加新的整数显示类型，另作存储类型提案评审。 |

首版只处理 SQL 值。表列、强制转换、运算符和索引算子类仍由原类型扩展提供。短码可逆，授权、加密、签名和密钥生成均在范围之外。完整 IDNA 域名校验和 UTS #46 映射也留给专用实现。[RFC 3492](https://www.rfc-editor.org/rfc/rfc3492.html) · [Unicode UTS #46](https://www.unicode.org/reports/tr46/)

## P0 SQL 接口 {#sql-api}

调用者显式使用 `base`。扩展拟采用 Apache-2.0，以纯 C 实现，无新增外部库依赖。control 固定 `schema = 'base'`、`relocatable = false`，`trusted = true` 须通过安装与权限验收。各目标大版本安装同一份 SQL 成员清单，无需预加载。内核的格式表是静态表，新格式通过扩展自己的入口调用。[PostgreSQL 格式表](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/encode.c) · [扩展安装约定](/zh/spec/extension-design/#installation) · [各来源的许可与取用边界](/zh/spec/archive/pg_base/compatibility/#sources)

| 函数 | 返回类型 | 省略参数时 | 契约 |
| --- | --- | --- | --- |
| `base.encode(data bytea, format text)` | `text` | — | 将全部字节按指定格式写出。 |
| `base.decode(data text, format text)` | `bytea` | — | 共享格式按 PG 解码，其余按下文对应格式解码。 |
| `base.decode_strict(data text, format text)` | `bytea` | — | 在需要验证外部编码时检查字母表、长度、填充及未使用的位。 |
| `base.formats()` | `TABLE (format text, alphabet text, padding boolean, case_sensitive boolean, spec text)` | — | 每个已实现的通用二进制格式一行。`alphabet` 按数位顺序列出字符，`padding` 指输出会否使用 `=` 填充，`case_sensitive` 表示解码是否区分大小写。规则无法用单一字母表或布尔值描述时，相应列为 NULL，见 `spec`。 |
| `base.encode_int(n bigint, format text)` | `text` | `format = 'base62'` | 有符号整数的最短进制表示。 |
| `base.decode_int(s text, format text)` | `bigint` | `format = 'base62'` | 验证进制、符号及 int8 范围。 |
| `base.uuid_encode(u uuid, format text)` | `text` | `format = 'base62'` | 16 字节 UUID 的定长规范串。 |
| `base.uuid_decode(s text, format text)` | `uuid` | `format = 'base62'` | 要求该 UUID 格式的规范大小写、位数和数值范围。 |
| `base.percent_encode(s text, mode text)` | `text` | `mode = 'component'` | 对文本的 UTF-8 字节转义。 |
| `base.percent_decode(s text, mode text)` | `text` | `mode = 'component'` | 解开一层转义，校验 UTF-8 并转回数据库编码。 |
| `base.sqids_encode(numbers bigint[], alphabet text, min_length integer, blocklist text[])` | `text` | `NULL, 0, NULL` | 按数组元素次序生成一个短码。 |
| `base.sqids_decode(id text, alphabet text, min_length integer, blocklist text[])` | `bigint[]` | `NULL, 0, NULL` | 用同一字母表还原数列。合法的最短长度和屏蔽词设置均不影响结果。 |
{.fields meta="type default"}

固定格式的值函数计划标注 `IMMUTABLE PARALLEL SAFE`，任一参数为 SQL NULL 就应返回 NULL 的标 `STRICT`。Sqids 的可空配置具有含义，须用 `CALLED ON NULL INPUT`，仅数据参数为 NULL 时直接返回 NULL。两个 `percent_*` 文本入口按 PG 字符集转换函数采用 `STABLE STRICT PARALLEL SAFE`，需要表达式索引时可索引已经生成的文本。UUID 单独命名，使未知类型字面量不会同时匹配 `uuid` 和 `bytea` 重载。[函数解析](https://www.postgresql.org/docs/19/typeconv-func.html) · [PG 字符集转换函数声明](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_proc.dat)

```sql
SELECT base.encode('\x000001'::bytea, 'base58');     -- '112'
SELECT base.decode('112', 'base58');                  -- \x000001
SELECT base.encode_int(62), base.decode_int('10');    -- '10', 62
SELECT base.percent_encode('猫 /+');                  -- '%E7%8C%AB%20%2F%2B'
SELECT base.sqids_encode(ARRAY[1, 2, 3]::bigint[]);  -- '86Rf07'
```

## 二进制格式与 PostgreSQL 语义 {#binary-formats}

格式名按 ASCII 忽略大小写，不去除首尾空格，不自动探测。空 `bytea` 在以下 P0 格式中编码为 `''`，空串解码为零字节。`base.formats()` 只列能直接传给 `base.encode/decode` 的格式。整数专用进制、短码、URL 文本模式和需要 HRP 的 Bech32 各有专门入口。

| P0 格式名 | 写出规则 | 普通解码的边界 |
| --- | --- | --- |
| `hex`、`escape` | `hex` 每字节两位小写十六进制。`escape` 将零字节和高位字节写成三位八进制转义，反斜线写两次。 | `hex` 接受大小写以及字节对之间的空格、TAB、CR、LF，拒绝拆开的半字节和奇数位。`escape` 接受 PG 的反斜线与八进制语法。 |
| `base64` | PG 的 MIME Base64，使用 `+/` 和 `=`。每满 57 个输入字节写 76 个字符和一个 LF，最后不足 3 个字节的组单独补齐。 | 跳过空格、TAB、CR、LF，结尾按 PG 规则处理。57 字节时末尾含 LF，56 字节时虽有 76 个字符，末尾没有 LF。 |
| `base64url` | RFC 4648 §5 的 `-_`，输出单行，省略 `=`。 | 对齐 PG 19，接受正确的有填充和无填充输入。PG 19.0 还接受空白及普通 Base64 的 `+/`。需要强制 URL 字母表时调用 `decode_strict`。 |
| `base32` | RFC 4648 §6，字母表 `A–Z2–7`，大写输出，按 8 字符分组用 `=` 补齐。 | 忽略 ASCII 大小写。接受完整填充或全部省略，未填充位数模 8 只能为 0、2、4、5、7，末位未使用的低位必须为零。适合读取无填充的 TOTP 密钥。 |
| `base32hex` | RFC 4648 §7，`0–9A–V`，大写输出，按 8 字符分组补 `=`。 | 对齐 PG 19，忽略 ASCII 大小写和上述四种空白，可省略填充。内核还会接受非规范尾组。 |
| `crockford32` | `0123456789ABCDEFGHJKMNPQRSTVWXYZ`。本扩展的字节约定把 n 字节按无符号大端数表示，保留恰好 ⌈8n/5⌉ 个数位，在高端补零位。 | 按有效数位数恢复字节数，拒绝不可能的长度和非零高端补位。接受大小写、数字位之间的连接号、`I/L→1` 和 `O→0`。P0 不带可选的模 37 校验符。 |
| `base36`、`base62` | 大端大数转换。Base36 用 `0–9a–z`，Base62 依次用 `0–9A–Za–z`。 | 每个前导零字节独立保留。Base36 接受大写，Base62 区分大小写。 |
| `base58`、`base58_flickr`、`base58_ripple` | 分别使用 Bitcoin、Flickr、Ripple 的数位顺序，见下表。 | 区分大小写，拒绝空白和表外字符。前导零按各表第一个字符恢复。 |
| `url` | 对任意字节执行 RFC 3986 组件转义，未保留字符直接写出，其余用大写 `%HH`。 | 每个转义恰好还原一个字节，接受小写十六进制。未转义部分可含可打印 ASCII，裸 `+` 原样保留，裸 `%` 报错。`%00`、`%FF` 均可还原成 `bytea`。 |

PG 15–18 的 `pg_catalog.encode/decode` 支持 `hex`、`escape`、`base64`。PG 19 增加 `base64url` 和 `base32hex`，普通 RFC Base32 仍由扩展提供。旧 PG 的补齐实现以 PG 19.0 的公开向量为基线。已有核心格式可调用对应内核入口，安装 SQL 不随 PG 大版本增减重载。普通解码对齐返回字节、接受范围和 SQLSTATE，不能在这条路径统一强制零尾位。[PG 18 手册](https://www.postgresql.org/docs/18/functions-binarystring.html) · [PG 19 手册](https://www.postgresql.org/docs/19/functions-binarystring.html) · [PG 19.0 回归向量](https://github.com/postgres/postgres/blob/REL_19_0/src/test/regress/expected/strings.out) · [RFC 2045 §6.8](https://www.rfc-editor.org/rfc/rfc2045#section-6.8)

`decode_strict` 对分组编码逐个检查末组。Base64 的 `=` 必须补足，Base64url、Base32 和 Base32hex 可完全省略或正确补足。拒绝多余填充、填充后数据、非零尾位和任意插入的空白。为读回本扩展的 MIME 输出，`base64` 也接受恰在 PG 编码器位置上的 LF。严格 `hex` 要求连续的十六进制对。严格 Crockford 要求规范大写数位，省去抄录别名和连接号。其余 P0 格式沿用本表语法。RFC 4648 要求编码器将未使用位清零，允许解码器自行决定是否拒绝非零位。[RFC 4648 §§3、10](https://www.rfc-editor.org/rfc/rfc4648#section-3.5) · [Crockford Base32](https://www.crockford.com/base32.html)

```sql
SELECT base.decode('Zh==', 'base64');                 -- \x66，与 Zg== 相同
SELECT base.decode('11=', 'base32hex');               -- \x08，PG 19.0 的向量
SELECT base.decode('2', 'base32hex');                 -- \x，未凑满一个字节
SELECT base.decode('abc-_w==', 'base64url');          -- \x69b73eff
-- 分别执行以下反例，预期均为 22P02
SELECT base.decode_strict('Zh==', 'base64');
SELECT base.decode_strict('11=', 'base32hex');
SELECT base.decode_strict('2', 'base32hex');
```

## 前导零、整数与 UUID 排序 {#order}

对 Base36、三套 Base58 和 Base62，先数开头的 `00`，每个写一个零数位，再把剩余字节转为最短大端数位串。全零输入只写这些零数位。以 Bitcoin 为例，空值串、`00`、`0000`、`01`、`0001` 依次得到 `''`、`1`、`11`、`2`、`12`。这条规则保留字节长度。整数编码只保留数值，例如 `decode_int('001','base36') = 1`。[Bitcoin Core Base58 向量](https://github.com/bitcoin/bitcoin/blob/master/src/test/data/base58_encode_decode.json)

| Base58 格式 | 从零开始的完整字母表 | 等长规范串按 ASCII 是否保序 |
| --- | --- | --- |
| `base58` | `123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz` | 是 |
| `base58_flickr` | `123456789abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ` | 否，`z` 的数位先于 `A` |
| `base58_ripple` | `rpshnaf39wBUDNEGHJKLM4PQRST7VWXYZ2bcdeCg65jkm8oFqi1tuvAxyz` | 否，零数位 `r` 的 ASCII 值大于下一位 `p` |

三套字母表区分大小写，编码后不能用 `lower()` 归一化。UUID 排序保证只适用于同一格式的规范输出和 `COLLATE "C"`。变长整数即使字母表升序也不能按文本排序，例如 Base62 的 `z` 表示 61，`10` 表示 62。[bs58 字母表定义](https://github.com/Nullus157/bs58-rs/blob/master/src/alphabet.rs)

`encode_int/decode_int` 支持 `base2` 至 `base36`，取 `0123456789abcdefghijklmnopqrstuvwxyz` 的前 N 个字符，解码忽略 ASCII 大小写。另支持上述三套 Base58、Base62 和 Crockford32。`encode_int(32,'base32')` 得 `10`，此处的 `base32` 表示整数进制。负数用一个前置 `-` 加数值绝对值，零用该表的零数位。整数解码接受冗余零，拒绝空串、孤立符号、加号和空白。Crockford 整数接受数位别名，`-` 只可用作开头的负号。最小 `bigint` 的取幅值和逆转换须覆盖 `-9223372036854775808`。

| `uuid_encode` 的格式 | 字符数 | 数位与排序 |
| --- | ---: | --- |
| `hex`、`base36`、`base62`、`base58`、`crockford32` | 32、25、22、22、26 | 按 UUID 网络字节序解释为 128 位无符号数，左补本表零数位至固定宽度。五者的规范输出均保序。Crockford 首位最多为 `7`。 |
| `base58_flickr`、`base58_ripple` | 各 22 | 同样左补对应零数位，两套字母表均不保证 ASCII 排序。 |
| `base32hex`、`base64url` | 26、22 | 按 RFC 从首字节高位分组，末组在低位补零，不输出 `=`。Base32hex 保序，Base64url 不保序。 |

`uuid_decode` 先检查宽度，再检查数值 ≤ 2¹²⁸−1 或分组尾位为零，并要求重新编码能还原原串。UUIDv7 的高 48 位是毫秒时间戳，保序格式继承 PostgreSQL 对完整 UUID 的比较顺序，同毫秒内仍由其余位决定。PG 18 起有 `uuidv7()`，PG 19 起才有 `uuid::bytea` 直接转换，跨版本对照使用 `pg_catalog.uuid_send(u)`。[RFC 9562 §5.7](https://www.rfc-editor.org/rfc/rfc9562#section-5.7) · [PG 18 UUID 函数](https://www.postgresql.org/docs/18/functions-uuid.html) · [PG 19 发布说明](https://www.postgresql.org/docs/19/release-19.html)

```sql
WITH x(u) AS (VALUES ('00000000-0000-0000-0000-000000000001'::uuid))
SELECT base.uuid_encode(u) = repeat('0', 21) || '1' AS base62_width,
       base.uuid_encode(u, 'crockford32') = repeat('0', 25) || '1' AS high_padding,
       base.uuid_encode(u, 'base32hex') = repeat('0', 25) || '4' AS low_padding
FROM x;  -- 三列均应为 true
```

## URL 模式与一参调用 {#percent-encoding}

规范函数定名 `percent_encode/percent_decode`，`mode DEFAULT 'component'`。`url_encode(text)`、`url_decode(text)` 等一参名称专供旧接口。这样 `base.url_decode('%u732B')` 只有一个候选，`base.percent_decode('%u732B')` 则按 RFC 语法报告非法转义。同一 schema 内同时声明 `url_decode(text)` 和 `url_decode(text, text DEFAULT 'component')` 会让一参调用报 `42725`。编码函数采用同一裁决。[PG 重载解析规则](https://www.postgresql.org/docs/19/typeconv-func.html) · [旧 URL 的四个接口](/zh/spec/archive/pg_base/compatibility/#legacy-url)

| 模式 | 编码 | 解码 |
| --- | --- | --- |
| `component` | 保留 ASCII 字母、数字和 `-._~`。空格为 `%20`，斜杠为 `%2F`，加号为 `%2B`。 | `%HH` 还原为字节，裸 `+` 表示加号。 |
| `uri` | 在组件集合以外，还保留 RFC 3986 的保留字符 `:/?#[]@!$&'()*+,;=`。用于已有分隔符的整串原文。 | 裸分隔符保持原样，已转义的保留字符仍写成大写 `%HH`，避免将路径数据 `%2F` 解释为路径分隔符。 |
| `form` | 对一个表单键或值操作。保留 ASCII 字母、数字和 `*-._`，空格为 `+`，加号为 `%2B`，`~` 为 `%7E`。 | 先把裸 `+` 转为空格，再解开 `%HH`。键值拆分和 `&`、`=` 拼接由调用者处理。 |

三种文本模式编码时都把字面 `%` 写成 `%25`。解码只扫描一次，非转义部分接受可打印 ASCII。三种模式遇到畸形 `%` 均报 `22P02`，其中 `form` 比 WHATWG 的解码规则更严格。文本出口拒绝 NUL 和无效 UTF-8，目标数据库编码不能表示某字符时返回转换错误。在 `SQL_ASCII` 库中，文本入口遇到非 ASCII 字节或解出非 ASCII 字符均报 `22021`。任意八位数据走 `bytea` 的 `url` 格式。[RFC 3986 §2](https://www.rfc-editor.org/rfc/rfc3986#section-2) · [WHATWG 表单编码](https://url.spec.whatwg.org/#application/x-www-form-urlencoded)

```sql
SELECT base.percent_encode('a+b c~', 'form');        -- 'a%2Bb+c%7E'
SELECT base.percent_decode('a+b%2Bc', 'form');       -- 'a b+c'
SELECT base.percent_decode('/a%2fb', 'uri');         -- '/a%2Fb'
SELECT base.percent_decode('%252F', 'component');    -- '%2F'
SELECT base.decode('%00%FF', 'url');                 -- \x00ff
```

## Sqids 配置与已发行短码 {#sqids}

Sqids 输入是一维非负 `bigint` 数列，保留顺序和重复值，输出数组下标从 1 起。空数组编码为 `''`，包括指定最短长度时。空串、含表外字符的短码均按官方约定解为空数组，解码结果超出 SQL `bigint` 范围报 `22003`。输入数组含 NULL 元素、负数或有多个维度时均报 `22023`。[Sqids 规范与公开向量](https://github.com/sqids/sqids-spec/tree/49b8ad8ea0725ee79c374ceb098cf100b52b0ec5) · [PostgreSQL 端口示例](https://github.com/sqids/sqids-postgresql/blob/709167f4c3c97f7af096a94c854e8e5071ddeaf5/README.md)

- `alphabet IS NULL` 选择官方字母表，依次为 `a–zA–Z0–9`。自定义字母表至少三个互异的单字节 ASCII 字符，数位顺序区分大小写。空串、重复字符和多字节字符均为非法配置。
- `min_length` 的合法范围为 0–255，省略或显式 NULL 取 0。这是非空编码结果的长度下限。解码带填充的旧串只需同一字母表。
- `blocklist IS NULL` 使用随扩展冻结的官方表。显式数组替换整表，空数组关闭屏蔽。匹配按 ASCII 忽略大小写，短于三字符的词跳过，三字符词要求全串相同。较长的词如含数字，只与短码的开头或结尾匹配，其余词按子串匹配。所有候选被屏蔽时终止并报 `22023`。非空词表数组须一维、元素非 NULL。[Sqids 屏蔽规则](https://sqids.org/faq#how-blocklist)
- 草案选用官方 `blocklist.json` 提交 `084d1586`（560 项），文件 SHA-256 为 `757018526eaa1af57b9ccc9439fe672345b3ae85cf8162b74af45c0d6f5a9b1a`。已有入口固定这一份数据。变更默认表会改变同一输入的输出，应通过显式传表或新版本入口启用，避免表达式索引、生成列和已发链接产生分歧。[冻结的词表](https://github.com/sqids/sqids-blocklist/blob/084d15864ce0d102fd1aa0e752edb2d78e073e9f/output/blocklist.json)
- 解码可共用编码的配置参数，校验参数本身后，用字母表还原数列。不因 ID 短于 `min_length` 或已被屏蔽而拒绝旧码。需要规范唯一串时，按**发码时的同一配置**重新编码，并在 `COLLATE "C"` 下逐字节比较。Hashids 还需要原盐值，两套算法生成的 ID 互不兼容。[Sqids 解码约定](https://github.com/sqids/sqids-spec/blob/49b8ad8ea0725ee79c374ceb098cf100b52b0ec5/README.md) · [Hashids 迁移](/zh/spec/archive/pg_base/compatibility/#legacy-hashids)

```sql
SELECT base.sqids_encode(ARRAY[1,2,3]::bigint[], min_length => 10);   -- '86Rf07xd4z'
SELECT base.sqids_encode(ARRAY[1,2,3]::bigint[], blocklist => ARRAY['86Rf07']); -- 'se8ojk'
SELECT base.sqids_decode('86Rf07', min_length => 10, blocklist => ARRAY['86Rf07']); -- {1,2,3}
```

## 后续格式与专用参数 {#later-formats}

| 优先级与格式 | 实现边界与判定依据 |
| --- | --- |
| P1 `base58check` | 调用者给出完整数据（含协议所需的版本前缀），追加双 SHA-256 的前四字节后，用 Bitcoin 字母表编码。解码验证并去掉校验和，保留原前缀。使用 PG 的 `common/cryptohash.h`，扩展不另行链接 OpenSSL 或 pgcrypto。校验失败属于外部输入错误。[Bitcoin 格式说明](https://developer.bitcoin.org/reference/transactions.html#address-conversion) |
| P1 `bech32`、`bech32m` | 拟设 `base.bech32_encode(hrp text, words smallint[], variant text) → text` 和 `base.bech32_decode(s text) → TABLE (hrp text, words smallint[], variant text)`。每个数据字取 0–31，输出小写，拒绝混合大小写、非法 HRP、超过 90 字符或校验和错误。通用接口保留 5 位字，避免丢失前缀及非整字节载荷。SegWit 应用另验网络、见证程序长度与转换尾位，v0 用 Bech32，v1–16 用 Bech32m。其他 HRP（如 Cosmos）按各应用解释。[BIP 173](https://github.com/bitcoin/bips/blob/master/bip-0173.mediawiki) · [BIP 350](https://github.com/bitcoin/bips/blob/master/bip-0350.mediawiki) |
| P1 `base45` | RFC 9285，两个字节对应三个字符，末尾单字节对应两个字符。空格属于字母表，不能裁剪。拒绝一字符尾组和解码数值越界。验收向量 `AB → BB8`。[RFC 9285 §4](https://www.rfc-editor.org/rfc/rfc9285.html#section-4) |
| P1 `ascii85`、`z85` | ASCII85 采用 Adobe PDF 流语法，以 `~>` 结束，整组四个零字节可缩写为 `z`，末组按实际字节数编码。Z85 每四字节对应五字符，拒绝不整组的输入。两者都须检查组值溢出。[Adobe PDF 规范 §7.4.3](https://opensource.adobe.com/dc-acrobat-sdk-docs/standards/pdfstandards/pdf/PDF32000_2008.pdf) · [ZeroMQ RFC 32 与测试向量](https://rfc.zeromq.org/spec/32/) |
| P1 `zbase32` | 人工抄录用的 z-base-32 独立字母表，无 `=` 填充。`bytea` 入口固定输入为整字节，按作者的向量校验末组。[z-base-32 设计](https://philzimmermann.com/docs/human-oriented-base-32-encoding.txt) |
| P2 `base91`、`quoted-printable`、`punycode` | 分别评估 basE91 的高密度表示、RFC 2045 §6.7 的邮件行长及软换行、RFC 3492 的单标签码点往返。Punycode 走文本入口，域名映射另由 IDNA 处理。[basE91 项目](https://sourceforge.net/projects/base91/) · [MIME quoted-printable](https://www.rfc-editor.org/rfc/rfc2045#section-6.7) · [RFC 3492 测试串](https://www.rfc-editor.org/rfc/rfc3492#section-7.1) |

## 资源边界与错误 {#limits}

大数换底的朴素实现随输入长度呈平方增长。对 `base36`、三套 `base58`、`base62`，编码输入及解码结果各限 **65,536 字节**。解码先按进制检查文本长度。以 `r` 为基数，数位上限是满足 `r^k ≥ 256^65536` 的最小整数 `k`，对 36、58、62 进制依次为 101,412、89,500、88,054。解码期间还须检查结果字节数，计入逐个恢复的前导零。Base58Check 的 65,536 字节上限含四字节校验和。

线性格式受 PostgreSQL 单字段约 1 GiB 的上限约束。编码后的文本也受此限，例如十六进制的输出要占原字节数的两倍。分配前须计入膨胀、换行、填充和 varlena 头部。长循环和 Sqids 重新选码均应可取消。[PostgreSQL 字段上限](https://www.postgresql.org/docs/19/limits.html)

| 触发条件 | SQLSTATE 与处理 |
| --- | --- |
| 非法数位、错误填充、非零尾位、UUID 宽度错误、外部校验和错误 | 严格或扩展自定义解码报 `22P02`。PG 兼容解码保留核心 SQLSTATE，如非法十六进制为 `22023`。已有兼容函数的例外见迁移页。 |
| 未知格式或模式、无效 Sqids 配置 | `22023`，说明格式名或有问题的参数。 |
| 文本结果含 NUL 或非法编码、字符无法转入数据库编码 | 分别报 `22021`、`22P05`。同一组任意字节仍可由二进制入口处理。 |
| 整数或定宽数值溢出、输出或工作区超过上限 | 数值越界报 `22003`。超过处理规模报 `54000`，在乘加、分配和写入前检查。 |

新解码器可定位的错误给出格式和从 1 起算的输入字节位置，尾组错误指向相应尾组或输入末尾。外部载荷损坏由调用者处理，`XX001` 只用于数据库自身数据损坏。

## 发布验收 {#acceptance}

以下项目均待实现后运行。每一项记录 PG 小版本、扩展与上游版本、输入生成方式、失败样本和实际结果。

| 检查 | 样本与通过条件 |
| --- | --- |
| 核心差分 | PG 19 将五个核心格式的输出、解码字节和错误码与 `pg_catalog` 比对。PG 15–18 本机对照三种已有格式，再重放 PG 19 的两种新增格式向量。覆盖 0、1、2、3、55、56、57、58、114 字节，空白、混用字母表、奇数位、错误填充、非零尾位。RFC 4648 §10 的逐条期望按本格式的行宽、大小写及填充规则比较。 |
| 字节往返与资源保护 | 固定随机种子，对每个二进制格式的合法输入验证 `base.decode(base.encode(x,f),f) IS NOT DISTINCT FROM x`。另测 SQL NULL、空串、全零、连续前导零、每种单字节值和非法串。大数格式测 65,535、65,536、65,537 字节及最大合法编码的逆向转换。前两组读回原文，超限报 `54000`。检查取消后会话还能执行查询。 |
| 数值与排序 | 对全范围 `bigint` 两端及相邻值做往返，在两端各增加一个溢出反例。对每个承诺保序的 UUID 格式，在 `COLLATE "C"` 下分别比对 10 万个 UUIDv7 的次序与原 UUID 次序，错序数须为 0。另测全零、全一、最高位、同毫秒多值和三种不保序字母表的反例。 |
| 短码与旧应用 | 重放 Sqids 官方向量及上述配置样例，分别断言 NULL、空数组、旧屏蔽码、超范围配置、数组元素和非规范 ID。用已安装的 `pg_hashids`、`url_encode`、`pg_base58` 与 `base` 同库做限定名差分，移植可用的原回归，尤其覆盖旧 URL 全套回归。补测 Base62 独立函数、旧类型数据及视图绑定。[迁移验收](/zh/spec/archive/pg_base/compatibility/#migration-checks) |
| 格式互通 | Bitcoin Core 的 Base58 数据集、三套字母表的零值分别比对。P1 加入 Base58Check 改一位的反例、BIP 173/350 的有效与无效串、RFC 9285 的编码及溢出例、Z85 的 `HelloWorld` 向量。对不能表示任意长度的格式单测拒绝路径。 |
| 性能与升级 | 在同一实例、同一数据和会话配置下，分别测新旧函数的编码、解码。短 ID 记录每秒调用数，大块记录吞吐、延迟及峰值内存。目标为在共同输入域性能不低于旧实现。初装与相邻 PG 大版本带数据升级后比对 SQL 清单、表达式索引结果、既有外部短码及备份恢复结果。[公共发布门槛](/zh/spec/extension-design/#acceptance) |

下列排序检查使用固定的 UUIDv7 样本，PG 15–19 都可以生成。它在相邻 16 个输入中复用时间戳，并改变其余位。期望六行结果的 `misordered` 和 `bad_roundtrip` 均为 0。

```sql
WITH samples AS (
  SELECT (lpad(to_hex(1700000000000::bigint + i / 16), 12, '0')
          || '7' || substr(md5(i::text), 1, 3)
          || '8' || substr(md5(i::text), 4, 15))::uuid AS u
  FROM generate_series(0, 99999) AS g(i)
), encoded AS (
  SELECT f, u, base.uuid_encode(u, f) COLLATE "C" AS code
  FROM samples CROSS JOIN unnest(ARRAY[
    'hex','base36','base62','base58','crockford32','base32hex'
  ]) AS formats(f)
), ordered AS (
  SELECT *, lag(code) OVER (PARTITION BY f ORDER BY u) AS prev FROM encoded
)
SELECT f, count(*) FILTER (WHERE code IS NULL OR prev >= code) AS misordered,
       count(*) FILTER (WHERE base.uuid_decode(code, f) IS DISTINCT FROM u) AS bad_roundtrip
FROM ordered GROUP BY f ORDER BY f;
```

## 未决项与定案依据 {#open-questions}

- **旧函数的异常输入。** 首版冻结前按旧包逐项对照负数、无效 Hashids、非法文本字节和超大输入，记录原值或 SQLSTATE。对无法安全返回 PostgreSQL 有效值的情形，以迁移页的明确差异和真实旧数据检查决定是否开放切换。
- **大数转换的工程成本。** 64 KiB 是拟定边界。用最大合法输入测最坏耗时、可取消性和内存，在同一硬件与旧实现对照后确认实现及边界。更改边界时一并重新计算编码与解码的上限。
- **P2 整数类型。** 当前建议继续以整数列配合显示函数。只有出现函数与表达式索引不能覆盖的存储需求，且给出类型身份、二进制格式、算子类、升级和回退方案后，才单独评审新类型。即使采用新类型，旧类型列仍需要显式迁移。
