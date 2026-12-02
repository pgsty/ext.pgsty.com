---
title: "Zstandard dictionaries"
description: "Train a dictionary on representative samples and reuse it for similar small payloads. Keep the exact dictionary with the data so future readers can decompress it."
weight: 40
icon: fa-solid fa-book
draft: true
---

## Train, write and read with the same dictionary {#train}

```sql
WITH samples AS (
  SELECT i, convert_to(format('invoice=%s region=%s details=%s',
                              i, i % 7, md5(i::text)), 'UTF8') AS b
  FROM generate_series(1, 500) AS s(i)
), trained AS (
  SELECT compression.zstd_train_dict(b, 8192 ORDER BY i) AS d FROM samples
), packet AS (
  SELECT d, compression.compress('invoice=501 region=4'::bytea, 'zstd', dict => d) AS b
  FROM trained
)
SELECT compression.zstd_dict_id(b) = compression.zstd_dict_id(d) AS matching_id,
       compression.is_valid(b, 'zstd', dict => d) AS valid,
       convert_from(compression.decompress(b, 'zstd', dict => d), 'UTF8') AS payload
FROM packet;
```

```text
t | t | invoice=501 region=4
```

Supply a unique ordering key inside the aggregate. Order affects the dictionary bytes. Train on examples from the same record family and keep enough material for the trainer. A tiny corpus can raise an error. The requested capacity must be at least 256 bytes, non-NULL on every non-NULL sample, and constant within the group. NULL samples are skipped. An empty or all-NULL group returns NULL.

## Use the default capacity {#capacity}

```sql
WITH samples AS (
  SELECT i, convert_to(format('event=%s trace=%s', i, md5(i::text)), 'UTF8') AS b
  FROM generate_series(1, 500) AS s(i)
)
SELECT compression.zstd_train_dict(b ORDER BY i)
     = compression.zstd_train_dict(b, 112640 ORDER BY i) AS same_dictionary
FROM samples;
```

```text
t
```

## Keep a dictionary version with each frame {#keep}

Assign each new dictionary a version in your own table. Store a reference to that version with every compressed row, and retain old versions when retraining. A 32-bit dictionary ID can be shared by different byte sequences. Use the ID to locate a candidate and the exact bytes to identify the dictionary. A malformed header raises an error. Use full validation to check the payload.

For a batch that uses one known version, fetch the dictionary once. For example, pass `dict => (SELECT d || ''::bytea FROM saved_dict WHERE version = 1)`, with a unique key on `version`. Concatenating an empty `bytea` materializes the dictionary bytes. Check that the subquery runs once in `EXPLAIN (ANALYZE, BUFFERS)`. This saves repeated TOAST reads for a large dictionary. When reading a batch, select only rows written with that version.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `compression.zstd_train_dict(sample bytea)` | `bytea` | <span id="zstd_train_dict"></span>Aggregate ordered samples into a dictionary with the default 112640-byte capacity. |
| `compression.zstd_train_dict(sample bytea, dict_size integer)` | `bytea` | Aggregate ordered samples with one capacity, in bytes, per group. |
| `compression.zstd_dict_id(data bytea)` | `bigint` | <span id="zstd_dict_id"></span>Read the unsigned ID in a formatted dictionary or Zstandard frame header. A frame without an ID returns NULL. |
{.fields meta="type"}
