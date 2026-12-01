---
title: "在 SQL 中恢复版本与分叉桶"
description: "要把历史内容恢复为最新版，或从当前桶派生独立的桶，可以直接使用 SQL。以下示例在租户身份下执行。"
weight: 20
---

要把历史内容恢复为最新版，或从当前桶派生独立的桶，可以直接使用 SQL。以下示例在租户身份下执行。

## 写入、恢复与分叉 {#example}

```sql
BEGIN;
SET LOCAL ROLE pgs3_demo;
SELECT pgs3.create_bucket('sql-artifacts');
SELECT (pgs3.put('sql-artifacts','notes/hello',convert_to('original','UTF8'))).version_id AS original_id \gset
SELECT pgs3.put('sql-artifacts','notes/hello',convert_to('revised','UTF8'));
SELECT pgs3.restore('sql-artifacts','notes/hello',:original_id);
SELECT convert_from((pgs3.get('sql-artifacts','notes/hello')).body,'UTF8');
SELECT * FROM pgs3.list('sql-artifacts','notes/');
SELECT pgs3.fork_bucket('sql-artifacts','sql-artifacts-fork');
COMMIT;
```

使用 psql 保存实际返回的版本 ID；重跑时换一对新桶名。恢复会产生新版本。分叉复制 latest 元数据和删除标记、共享载荷，目标桶必须不存在。两桶后续写入相互独立，创建成本随对象行、索引和 WAL 增长。

## SQL 接口 {#functions}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `restore(p_bucket text, p_key text, p_version_id bigint, p_if_match text)` | `object_info` | `p_if_match = NULL` | 以历史载荷发布新版本，可用 ETag 作前置条件。 |
| `fork_bucket(p_source_bucket text, p_destination_bucket text, p_destination_config jsonb)` | `bigint` | `p_destination_config = NULL` | 返回复制的 latest 条目数。 |
{.fields meta="type default"}

[完整 S3 / SQL 操作对照](/spec/pgs3/api-sql-mapping/)
