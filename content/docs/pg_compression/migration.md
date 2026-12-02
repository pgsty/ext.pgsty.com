---
title: "Reading existing gzip and zstd data"
description: "Move readers of pgsql-gzip or pgzstd to pg_compression while preserving plaintext, dictionary versions and the behavior callers rely on. Check stored frames before changing writers."
weight: 60
icon: fa-solid fa-arrows-rotate
draft: true
---

## Preserve gzip data and level semantics {#gzip}

Start with stored samples. A complete gzip member can be read directly with `compression.decompress(gz, 'gzip')`. The old `gunzip` also accepted zlib wrappers. Use the recorded format or inspect the header and validate the entire value. Check concatenated members and trailing bytes separately. The old reader could return only the first member or ignore a suffix. The new reader consumes the whole stream. [Frames and levels](../frames/#members)

In the old two-argument `gzip`, level −1 selected the library default and an explicitly NULL level produced NULL. Preserve both cases when rewriting a nullable level column. For old text fields, use `convert_to(t, current_setting('server_encoding')::name)` to keep the original database-encoding bytes.

```sql
WITH settings(level) AS (VALUES (-1), (6), (NULL::integer)),
frames AS (
  SELECT level, CASE WHEN level IS NOT NULL THEN
    compression.compress('row'::bytea, 'gzip', NULLIF(level, -1)) END AS gz
  FROM settings
)
SELECT level, convert_from(compression.decompress(gz, 'gzip'), 'UTF8') AS payload
FROM frames ORDER BY level NULLS LAST;
```

```text
-1 | row
6 | row
NULL | NULL
```

## Identify dictionary and length dependencies {#zstd}

Ordinary Zstandard frames and frames produced with a formatted Zstandard dictionary can be read in place. Pass the original dictionary bytes with `dict =>`. If an old pgzstd writer used arbitrary raw dictionary bytes, keep its reader and those bytes to recover the plaintext. Rewrite the recovered value with a formatted dictionary or as a standalone frame. Compare plaintext before switching readers.

```sql
WITH sample AS (SELECT decode('28b52ffd000009000041', 'hex') AS frame)
SELECT octet_length(compression.decompress(frame, 'zstd')) AS actual_length
FROM sample;
```

```text
1
```

This frame omits a declared content size. The old header-based `zstd_length` returned NULL for it. Measuring the actual length requires decoding and uses the normal decompression budgets. Where old expression indexes or generated columns depend on the old compressor, retain those dependencies until the schema is migrated. The new compressor is `STABLE`. The cross-reader fixtures live in `test/sql/migration.sql` in the source checkout.
