---
title: "实战案例与工作流"
linkTitle: "实战案例"
description: "通过五个贴近生产的完整案例掌握 acdat：处理重叠规则与脱敏策略、提取安全日志 IOC 并建立反查表、词典原子发布与回滚、二进制特征扫描以及跨库导出导入。"
weight: 20
icon: fa-solid fa-code
aliases:
  - /zh/docs/acdat/usage/
  - /zh/docs/acdat/usage/dictionaries/
  - /zh/docs/acdat/usage/matching/
  - /zh/docs/acdat/usage/replacement/
  - /zh/docs/acdat/usage/scanning-tables/
  - /zh/docs/acdat/usage/machines/
---

以下每个案例都是完整可运行的 SQL，适用于 `acdat` v0.1.1。

## 1. 重叠规则抉择与脱敏策略 {#policy}

<a id="example"></a>
<a id="limits"></a>

真实词库里几乎必然存在重叠词，例如同时包含 `"信用卡"`、`"信用卡套现"` 和 `"套现"`。`acdat` 提供三种确定性重叠策略：

- `all_overlapping`（`matches` 默认）：枚举所有候选命中，包括前缀、后缀以及不同 ID 的重复文本。
- `leftmost_longest`（`replace` 默认）：从左到右不重叠消费；同一起点优先选**更长**的模式，其次选**优先级数值更小**、ID 更小的规则。
- `leftmost_priority`：从左到右不重叠消费；同一起点优先选**优先级数值更小**的规则（例如 priority `10` 高于 `20`），其次选更长、ID 更小的规则。

```sql
WITH dict AS (
    SELECT acdat.compile(
        ARRAY['信用卡', '信用卡套现', '套现'],
        ARRAY[1, 2, 3]::bigint[],
        ARRAY['[金融词]', '[高危违规]', '[违规词]'],
        ARRAY[10, 20, 5]::integer[]
    ) AS m
)
SELECT
    acdat.replace('办理信用卡套现业务', m, 'leftmost_longest')  AS longest,
    acdat.replace('办理信用卡套现业务', m, 'leftmost_priority') AS by_priority,
    (SELECT count(*) FROM acdat.matches('办理信用卡套现业务', m, 'all_overlapping')) AS total_hits
FROM dict;
```

```text
      longest       |      by_priority       | total_hits
--------------------+------------------------+------------
 办理[高危违规]业务 | 办理[金融词][违规词]业务 |          3
```

两种策略结果差异的原因一目了然：
- 在 `leftmost_longest` 下，第 3 个字符处 `"信用卡套现"`（5 字）长于 `"信用卡"`（3 字），整段被替换为 `[高危违规]`。
- 在 `leftmost_priority` 下，第 3 个字符处 `"信用卡"`（优先级 `10`）优先于 `"信用卡套现"`（优先级 `20`），先替换为 `[金融词]`，随后继续从 `"套现"` 处匹配并替换为 `[违规词]`。

使用 `acdat.replace()` 时需牢记三条细节：
- **空串 `''` 表示删除**：替换值设为空字符串会删除命中片段；若被选中的规则替换值为 `NULL`，则会直接报错（`acdat pattern ID <n> has no replacement`）。
- **单趟非递归**：替换结果绝不会被二次重扫，把 `"A"` 替换为 `"AB"` 不会死循环。
- **防膨胀护栏**：当短输入可能被替换成大输出时，显式收紧 `max_replacements`（默认 `10000`）与 `max_output_bytes`（默认 `256 MiB`）。候选数上限在重叠消歧**之前**计数，外层 SQL 的 `LIMIT` 无法限制内部物化上限。

## 2. 安全日志 IOC 提取与反查索引 {#scan}

<a id="hits"></a>
<a id="persist"></a>
<a id="encoding"></a>

在安全审计或业务打标场景中，通常既要知道“某条日志命中了哪些 IOC（威胁指标）”，又希望日后能快速反查“命中规则 402 的全部日志有哪些”。

```sql
CREATE TEMP TABLE ioc_rules (
    pattern_id bigint PRIMARY KEY,
    pattern    text NOT NULL,
    severity   text NOT NULL
);

INSERT INTO ioc_rules VALUES
    (401, 'malicious.example', 'critical'),
    (402, '198.51.100.77',     'high'),
    (403, 'powershell -enc',   'critical');

CREATE TEMP TABLE ioc_machine AS
SELECT acdat.compile(pattern, pattern_id) AS machine
FROM ioc_rules;

CREATE TEMP TABLE access_logs (
    log_id bigint PRIMARY KEY,
    line   text NOT NULL
);

INSERT INTO access_logs VALUES
    (1, 'GET https://malicious.example/payload from 198.51.100.77'),
    (2, 'GET https://docs.example.org/index.html from 203.0.113.5'),
    (3, 'exec: PowerShell -Enc SQBFAFgA');
```

注意第 3 条日志包含大小写混写（`PowerShell -Enc`）。因为 `acdat` 按精确字节匹配，不做大小写折叠或 Unicode 规范化，需要大小写无关匹配时，请对**规则与待扫输入做完全一致的规范化**（例如统一 `lower()`）：

```sql
-- 物化命中明细并建反查索引
CREATE TEMP TABLE log_ioc_hits AS
SELECT l.log_id,
       h.pattern_id,
       r.severity,
       h.start_byte,
       h.byte_length,
       h.start_char,
       h.char_length,
       substring(lower(l.line) FROM h.start_char FOR h.char_length) AS matched_token
FROM access_logs AS l
CROSS JOIN LATERAL acdat.matches(
    lower(l.line),
    (SELECT machine FROM ioc_machine),
    'all_overlapping',
    1000
) AS h
JOIN ioc_rules AS r USING (pattern_id);

CREATE INDEX ON log_ioc_hits (pattern_id, log_id);

SELECT log_id, pattern_id, severity, start_char, char_length, matched_token
FROM log_ioc_hits
ORDER BY log_id, start_byte;
```

```text
 log_id | pattern_id | severity | start_char | char_length |   matched_token
--------+------------+----------+------------+-------------+-------------------
      1 |        401 | critical |         13 |          17 | malicious.example
      1 |        402 | high     |         44 |          13 | 198.51.100.77
      3 |        403 | critical |          7 |          15 | powershell -enc
```

有了 `(pattern_id, log_id)` 索引，按规则反查文档就是一次普通索引扫描。生产环境建议同时记录 `dictionary_version` 与 `build_id`，便于审计和在词库升级后按版本增量重算。

> [!NOTE]
> 所有偏移均从 1 起算。对 UTF-8 文本，`start_byte`/`byte_length` 为字节坐标，`start_char`/`char_length` 为 Unicode 码点坐标（可直接传给 PostgreSQL 的 `substring(... FROM start_char FOR char_length)`）。如需确定返回顺序，请显式加 `ORDER BY`。

## 3. 生产词典的原子发布、切流与一键回滚 {#publish}

<a id="build"></a>

生产词库频繁迭代时，不要直接 `UPDATE` 覆盖旧自动机，而应使用 `acdat` 内置目录：`acdat.publish()` 写入不可变的语义版本并返回 32 字节 `build_id`，`acdat.activate()` 在事务内原子切换 `acdat.active_dictionary` 指针，在线查询依托 MVCC 无锁平滑过渡。

```sql
-- 1. 从规则表编译并发布第 1 版
CREATE TEMP TABLE dict_releases (version bigint PRIMARY KEY, build_id bytea NOT NULL);

INSERT INTO dict_releases (version, build_id)
SELECT 1,
       acdat.publish(
           'security_ioc',
           1,
           acdat.compile(pattern, pattern_id),
           '{"ticket":"SEC-101"}'::jsonb
       )
FROM ioc_rules;

-- 2. 激活第 1 版
SELECT acdat.activate('security_ioc', build_id)
FROM dict_releases WHERE version = 1;

-- 3. 新增规则、发布第 2 版并原子切流
INSERT INTO ioc_rules VALUES (404, 'credential-dump', 'critical');

INSERT INTO dict_releases (version, build_id)
SELECT 2,
       acdat.publish(
           'security_ioc',
           2,
           acdat.compile(pattern, pattern_id),
           '{"ticket":"SEC-102"}'::jsonb
       )
FROM ioc_rules;

SELECT acdat.activate('security_ioc', build_id)
FROM dict_releases WHERE version = 2;

-- 业务查询统一从 acdat.active_machine 读取当前生效版本
SELECT name, version, acdat.contains('detected credential-dump', machine) AS hit
FROM acdat.active_machine
WHERE name = 'security_ioc';
```

```text
     name     | version | hit
--------------+---------+-----
 security_ioc |       2 | t
```

一旦发现第 2 版规则有误杀，立刻重新激活第 1 版实现秒级回滚，再退役第 2 版：

```sql
SELECT acdat.activate('security_ioc', build_id)     FROM dict_releases WHERE version = 1;
SELECT acdat.retire_build('security_ioc', build_id) FROM dict_releases WHERE version = 2;
```

编译输入约定：
- 数组重载要求各并行数组均为一维且长度一致；模式不能为空串；显式 `pattern_id` 必须非空且唯一（允许相同字面文本绑定不同 ID）；`NULL` 优先级按 `0` 处理。
- 聚合输入为空行时返回 `NULL`；传入显式类型空数组（`ARRAY[]::text[]`）会构造一个空自动机。
- 内部会按规范顺序排列规则，只要 `pattern_id` 稳定，相同规则集无论行序如何都会产出相同的 `source_fingerprint()`。

## 4. 二进制载荷特征扫描与改写（`bytea`） {#binary}

需要匹配网络报文头、文件魔数或包含 `\x00` 的任意二进制数据时，使用 `bytea` 重载。二进制命中的 `start_char` 和 `char_length` 固定返回 `NULL`：

```sql
WITH sigs AS (
    SELECT acdat.compile(
        ARRAY[decode('00ff', 'hex'), decode('beef', 'hex')],
        ARRAY[20, 21]::bigint[],
        ARRAY[decode('1122', 'hex'), decode('dead', 'hex')]
    ) AS m
)
SELECT
    (SELECT array_agg(pattern_id ORDER BY start_byte)
     FROM acdat.matches(decode('aa00ffbeef', 'hex'), m)) AS hit_ids,
    encode(acdat.replace(decode('aa00ffbeef', 'hex'), m), 'hex') AS patched
FROM sigs;
```

```text
 hit_ids |  patched
---------+------------
 {20,21} | aa1122dead
```

文本自动机不能用于 `bytea` 输入，反之亦然（会报 `acdat machine input kind does not match function input`）。在非 UTF8 且非单字节编码的数据库上，请使用 `bytea` 重载。

## 5. 检查元信息与跨库分发编译产物 {#transport}

<a id="inspect"></a>

对于包含十万条规则的大型词库，可以在 CI 或专用构建库完成编译，检查摘要信息后通过 `acdat.export()` 导出 `bytea`，再在业务库校验并导入，避免在线库承担编译开销：

```sql
WITH d AS (
    SELECT acdat.compile(ARRAY['病毒', '特征码'], ARRAY[1, 2]::bigint[]) AS m
)
SELECT acdat.info(m)->>'engine'                         AS engine,
       acdat.info(m)->>'pattern_count'                  AS patterns,
       encode(acdat.source_fingerprint(m), 'hex')       AS source_sha256,
       encode(acdat.artifact_checksum(m),  'hex')       AS artifact_sha256
FROM d;
```

导出、校验与导入往返：

```sql
WITH exported AS (
    SELECT acdat.export(acdat.compile(ARRAY['病毒', '特征码'])) AS blob
)
SELECT acdat.validate(blob) AS valid,
       acdat.contains('发现病毒告警', acdat.import(blob)) AS works
FROM exported;
```

```text
 valid | works
-------+-------
 t     | t
```

- `source_fingerprint()` 标识规范规则集本身；`build_fingerprint()` 额外纳入引擎、编译器和格式版本；`artifact_checksum()` 校验序列化产物完整性。
- 产物损坏时 `validate()` 返回 `false`，`import()` 直接抛错。
- 跨库传输 `text` 自动机要求目标库与源库服务端编码兼容；`bytea` 自动机与数据库文本编码无关。
