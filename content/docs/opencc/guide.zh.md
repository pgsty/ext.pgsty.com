---
title: "实战指南与运维"
linkTitle: "实战指南"
description: "在真实 PostgreSQL 业务中发挥 opencc 价值：跨简繁异词统一搜索索引、多地区文案本地化、入库字形质检约束、出版级歧义排查、共享内存预加载与安全升级。"
weight: 20
icon: fa-solid fa-wand-magic-sparkles
aliases:
  - /zh/docs/opencc/usage/
---

## 1. 用表达式索引实现跨简繁与异词统一搜索 {#search}

<a id="convert"></a>

由于 `opencc` 转换函数均为 `IMMUTABLE`，可以直接放进表达式索引。把繁体字形与台湾词汇统一归一化为简体（`opencc.tw2sp`）后，一次普通 B-tree 索引查询即可同时命中各种地区写法：

```sql
CREATE TEMP TABLE articles (
    id       int PRIMARY KEY,
    title    text NOT NULL,
    title_tw text GENERATED ALWAYS AS (opencc.s2twp(title)) STORED
);

INSERT INTO articles (id, title) VALUES
    (1, '輝達'), (2, '英伟达'), (3, '辉达'), (4, '演算法'), (5, '算法');

CREATE INDEX articles_fold_idx ON articles (opencc.tw2sp(title));

SELECT q,
       (SELECT string_agg(title, ' / ' ORDER BY id)
        FROM articles WHERE opencc.t2s(title) = opencc.t2s(q))     AS glyph_only,
       (SELECT string_agg(title, ' / ' ORDER BY id)
        FROM articles WHERE opencc.tw2sp(title) = opencc.tw2sp(q)) AS phrase_aware
FROM (VALUES ('英伟达'), ('算法')) AS v(q);
```

```text
   q    | glyph_only | phrase_aware
--------+------------+---------------
 英伟达 | 英伟达     | 輝達 / 英伟达
 算法   | 算法       | 演算法 / 算法
```

`opencc.tw2sp(title)` 与 `opencc.convert(title, 'tw2sp')` 展开后是同一个表达式，两种写法都能命中 `articles_fold_idx`。在 PostgreSQL 18+ 中，调用扩展函数的生成列请显式写明 `STORED`。

## 2. 按地区标签本地化路由（`opencc.localize`） {#regions}

如果业务层使用语言地区标签（`zh-Hans`、`zh-Hant`、`zh-CN`、`zh-TW`、`zh-HK`、`ja`）而非 OpenCC 配置名，直接调用 `opencc.localize(input, target, source => 'auto')`。地区标签不区分大小写，且下划线与连字符等价（`zh-tw` 等价于 `ZH_TW`）。

### 关键注意点：`source => 'auto'` 只识别字形，不识别地区

自动检测只能区分简体、繁体或日文，无法判断一段繁体来自台湾还是香港。因此把台湾或香港用语转回大陆用语时，务必显式传入 `source`：

```sql
SELECT opencc.localize('滑鼠裡面的矽二極體壞了', 'zh-CN', source => 'zh-TW') AS explicit_tw,
       opencc.localize('滑鼠裡面的矽二極體壞了', 'zh-CN')                    AS auto_detect;
```

```text
      explicit_tw       |      auto_detect
------------------------+------------------------
 鼠标里面的硅二极管坏了 | 滑鼠里面的矽二极体坏了
```

随时可以查询任意源/目标地区组合底层使用的配置链：

```sql
SELECT source, target, chain, maturity
FROM opencc.routes
WHERE target = 'zh-HK'
ORDER BY source;
```

## 3. 字形检测与入库 `CHECK` 质检约束 {#detect}

<a id="inspect"></a>

`opencc.detect()` 将文本归类为 `simplified`、`traditional`、`mixed`、`japanese`、`neutral`（简繁同形字，如 `中文`）或 `none`（无中日汉字）；`opencc.script_stats()` 返回各类字符的精确计数（`han`、`simplified`、`traditional`、`kana`）：

```sql
SELECT x AS input, opencc.detect(x) AS script, s.*
FROM (VALUES
    ('为什么你在床里面睡着？'),
    ('為什麼你在床裡面睡著？'),
    ('抬头 擡头 抬頭 擡頭'),
    ('旧字体の歴史'),
    ('中文'),
    ('PostgreSQL 18')
) AS v(x),
LATERAL opencc.script_stats(x) AS s;
```

```text
         input          |   script    | han | simplified | traditional | kana
------------------------+-------------+-----+------------+-------------+------
 为什么你在床里面睡着？ | simplified  |  10 |          1 |           0 |    0
 為什麼你在床裡面睡著？ | traditional |  10 |          0 |           3 |    0
 抬头 擡头 抬頭 擡頭    | mixed       |   8 |          2 |           4 |    0
 旧字体の歴史           | japanese    |   5 |          2 |           0 |    1
 中文                   | neutral     |   2 |          0 |           0 |    0
 PostgreSQL 18          | none        |   0 |          0 |           0 |    0
```

利用 `opencc.detect()` 的 `IMMUTABLE` 特性，可以直接在建表时通过 `CHECK` 约束拦住混入繁体的脏数据（建议作用于整句或整段文本，单字容易判为 `neutral`）：

```sql
CREATE TABLE zh_cn_posts (
    id   int PRIMARY KEY,
    body text NOT NULL
        CONSTRAINT body_is_simplified
        CHECK (opencc.detect(body) IN ('simplified', 'neutral', 'none'))
);
```

## 4. 出版级人工校对与歧义排查 {#proofread}

在出版物、字幕或正式文档的简转繁流程中，常会遇到“一简对多繁”的经典坑（例如人名 `文丑` 或多义字 `里`）。结合 `opencc.ambiguities()`、`opencc.candidates()` 与 `opencc.explain()` 可以把所有存在歧义的片段自动筛出来交由人工复核：

```sql
-- 找出文本中所有一简对多繁的歧义片段及候选结果
SELECT * FROM opencc.ambiguities('大战文丑的时候，他的头发很干燥', 's2t');
```

```text
 pos | len | source | output | candidates
-----+-----+--------+--------+-------------
   3 |   2 | 文丑   | 文丑   | {文丑,文醜}
```

```sql
-- 查看单个词在指定配置下的全部候选形式（默认项排第一）
SELECT opencc.candidates('里', 's2t')  AS s2t,
       opencc.candidates('里', 's2tw') AS s2tw;
```

```text
    s2t     |    s2tw
------------+------------
 {裏,里,哩} | {裡,里,哩}
```

```sql
-- 逐段追踪输入在每一级词典转换后的中间结果
SELECT * FROM opencc.explain('数据库连接池', 's2twp');
```

```text
 seq | source |      steps      | output
-----+--------+-----------------+--------
   1 | 数据库 | {數據庫,資料庫} | 資料庫
   2 | 连接池 | {連接池,連線池} | 連線池
```

## 5. 预加载共享内存与安全升级 {#stored}

<a id="memory"></a>

### 高并发连接池预加载配置

默认情况下，每个 PostgreSQL 后端进程在首次用到某个配置时才在私有内存中加载词典。如果实例并发连接很多且都在用相同的几套配置，建议在启动时仅预加载常用配置，让 fork 出的子进程通过写时复制共享只读词典页：

```conf
shared_preload_libraries = 'opencc'
opencc.preload = 's2twp,tw2sp'
```

重启 PostgreSQL 后，查看当前后端已加载的配置：

```sql
SELECT name, loaded FROM opencc.configs WHERE loaded ORDER BY name;
```

各配置的内存占用与吞吐实测见[opencc 规格](/zh/spec/opencc/#measurements)与[初始发布说明](/zh/release/opencc/0.1.0/#measurements)。

### 词典更新后的安全升级

未来的 `opencc` 版本如果升级了内置 OpenCC 词典，同一输入的转换结果可能出现细微变化。升级扩展后，调用 `opencc.dependents()` 即可一次性查出库内所有直接依赖 `opencc` 的索引、存储生成列、`CHECK` 约束和物化视图，并直接给出重建或重新校验的 SQL：

```sql
SELECT kind, object, uses, action
FROM opencc.dependents();
```

```text
       kind        |                    object                    |              uses               |                    action
-------------------+----------------------------------------------+---------------------------------+-----------------------------------------------
 constraint        | constraint body_simplified on table app.post | opencc.detect(text)             | ALTER TABLE app.post DROP CONSTRAINT ...
 generated column  | column body_tw of table app.post             | opencc.localize(text,text,text) | UPDATE app.post SET body_tw = DEFAULT
 index             | index app.post_fold_idx                      | opencc.t2s(text)                | REINDEX INDEX CONCURRENTLY app.post_fold_idx
 materialized view | materialized view app.post_hk                | opencc.s2hk(text)               | REFRESH MATERIALIZED VIEW app.post_hk
```

注意 `opencc.dependents()` 仅覆盖目录中存在直接依赖的对象；如果业务把调用封装在自定义 PL/pgSQL 函数内，需要另行排查。执行 `DROP EXTENSION opencc` 后会保留空的固定 `opencc` 模式。
