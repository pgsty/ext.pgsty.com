---
title: "Convert and inspect text"
description: "Choose a named config for a fixed conversion, or specify a source and target region to route between regional vocabularies. Use inspection functions to review individual decisions."
weight: 20
---

Choose a named config for a fixed conversion, or specify a source and target region to route between regional vocabularies. Use inspection functions to review individual decisions.

## Characters and phrases {#convert}

```sql
SELECT opencc.convert('海内存知己，安装内存条','s2twp');
SELECT opencc.s2t('安装内存条'),opencc.s2twp('安装内存条');
```

The wrapper and `convert` with the same config use the same immutable expression. A phrase-aware config changes vocabulary where matched.

## Regional routes {#regions}

```sql
SELECT opencc.localize('滑鼠裡面的矽二極體壞了','zh-CN',source=>'zh-TW');
SELECT source,target,chain FROM opencc.routes WHERE target='zh-HK';
```

Auto-detection distinguishes scripts. To translate Taiwan terms to mainland terms pass `zh-TW` explicitly. Script tags change forms; region tags include regional vocabulary. Region names ignore case and accept underscores in place of hyphens.

## Detect and proofread {#inspect}

```sql
SELECT opencc.detect('中文'), * FROM opencc.script_stats('汉漢かな');
SELECT * FROM opencc.ambiguities('大战文丑的时候，他的头发很干燥','s2t');
SELECT * FROM opencc.explain('数据库连接池','s2twp');
SELECT opencc.candidates('文丑','s2t');
```

Characters shared between scripts are neutral. Use sentences for detection. Review ambiguous spans with their alternatives; explain exposes each segment through the intermediate dictionary steps.

## Stored results and upgrades {#stored}

```sql
CREATE TEMP TABLE ext_article(body text, body_tw text GENERATED ALWAYS AS (opencc.s2twp(body)) STORED);
INSERT INTO ext_article(body) VALUES ('安装内存条');
SELECT body_tw FROM ext_article;
SELECT kind,object,action FROM opencc.dependents();
```

On PG18 spell out STORED for generated columns that call extension functions. When dictionaries change, review suggested rebuild SQL for expression indexes, generated columns, checks and materialized views. Calls hidden in application functions may need a manual inventory. `DROP EXTENSION` leaves the empty fixed schema.

## Converter memory {#memory}

Each backend caches converters it uses. For many connections with the same workload, preload only those configs at server start so forked backends can share pages. Check the current backend’s `loaded` flags.

See the [SQL reference](/docs/opencc/reference/#configuration).

[Memory and throughput measurements from the initial release](/release/opencc/0.1.0/#measurements).
