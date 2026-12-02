---
title: "pg_compression"
description: "Store or exchange gzip, zlib, Zstandard and LZ4 frames as PostgreSQL bytea values. Choose a format, validate an incoming stream or train a dictionary for many similar records."
weight: 50
icon: fa-solid fa-file-zipper
draft: true
linkTitle: pg_compression
sidebar_root_for: self
no_list: true
menus:
  main:
    identifier: docs-pg-compression
    parent: docs
    weight: 50
    params:
      icon: fa-solid fa-file-zipper
---

## Choose a wire format {#choose}

Use `gzip` for a `.gz` file and `zlib` for a zlib-wrapped DEFLATE stream. Choose `zstd` for a Zstandard reader or a shared dictionary, and `lz4` for an LZ4 frame reader. Save the format with the bytes when you control the table.

```sql
WITH packet AS (
  SELECT compression.compress(convert_to('invoice-42', 'UTF8'), 'gzip') AS body
)
SELECT compression.detect(body) AS format,
       convert_from(compression.decompress(body, 'gzip'), 'UTF8') AS payload
FROM packet;
```

```text
gzip | invoice-42
```

Start with [installation and a binary round trip](getting-started/). For jobs that process large inputs, see [output and memory limits](limits/).

If you already store gzip or Zstandard frames, the [migration guide](migration/) shows how to keep old data readable while changing callers.

## Find a function {#lookup}

| Task | Functions |
| --- | --- |
| [Compress, decompress or inspect supported formats](frames/) | [`compress`](frames/#compress), [`decompress`](frames/#decompress), [`formats`](frames/#formats) |
| [Recognize a header or validate a complete stream](validation/) | [`detect`](validation/#detect), [`is_valid`](validation/#is_valid) |
| [Train a Zstandard dictionary and read its ID](dictionaries/) | [`zstd_train_dict`](dictionaries/#zstd_train_dict), [`zstd_dict_id`](dictionaries/#zstd_dict_id) |

## Source version {#source}

This manual follows the 0.1.0 source at `5a047d5`. The installed signatures are defined in `sql/pg_compression--0.1.0.sql`. The repository’s `ACCEPTANCE.md` records the extension tests for PostgreSQL 15–19.
