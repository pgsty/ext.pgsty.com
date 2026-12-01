---
title: "Restore and fork in SQL"
description: "Use SQL to make an old object version current or copy a bucket’s latest metadata into an independent bucket. Work inside a transaction as the tenant that owns the source."
weight: 20
---

Use SQL to make an old object version current or copy a bucket’s latest metadata into an independent bucket. Work inside a transaction as the tenant that owns the source.

## Create, restore and fork {#example}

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

Use psql for the version variable and create fresh bucket names for a repeat run. Restore publishes a new version. Fork shares payloads and copies latest metadata and delete markers. The destination must be new. Later writes are independent; fork cost grows with object rows, indexes and WAL.

## SQL operations {#functions}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `restore(p_bucket text, p_key text, p_version_id bigint, p_if_match text)` | `object_info` | `p_if_match = NULL` | Publish a historical payload as latest, optionally conditional on ETag. |
| `fork_bucket(p_source_bucket text, p_destination_bucket text, p_destination_config jsonb)` | `bigint` | `p_destination_config = NULL` | Return the number of latest entries copied. |
{.fields meta="type default"}

[S3-to-SQL contract](/spec/pgs3/api-sql-mapping/)
