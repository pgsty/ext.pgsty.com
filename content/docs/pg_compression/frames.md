---
title: "Frames and levels"
description: "Write a standard frame, read all its members and inspect the linked libraries. Use the reader’s required wrapper and query the installed level range before tuning."
weight: 20
icon: fa-solid fa-file-zipper
draft: true
---

## Read the level range {#levels}

```sql
SELECT format, library, default_level, max_level, supports_dict
FROM compression.formats()
ORDER BY format COLLATE "C";
```

```text
gzip | zlib | 6 | 9 | f
lz4 | lz4 | 0 | 12 | f
zlib | zlib | 6 | 9 | f
zstd | zstd | 3 | 19 | t
```

Include `version` and `min_level` in the query when recording an encoder configuration. gzip and zlib accept levels 0–9. LZ4 accepts 0–12. Zstandard accepts negative fast levels down to the linked library’s minimum, treats 0 as level 3 and caps the level at 19. Use the exact lowercase format names shown above. The zlib wrapper and a raw DEFLATE stream have different headers.

## Read consecutive members {#members}

```sql
WITH parts AS (
  SELECT compression.compress('north/'::bytea, 'gzip', level => 1) AS a,
         compression.compress('south'::bytea, 'gzip', level => 9) AS b
)
SELECT convert_from(compression.decompress(a || b, 'gzip'), 'UTF8') AS route
FROM parts;
```

```text
north/south
```

A stream can contain multiple complete members of the same format. Zstandard and LZ4 also accept their shared skippable-frame format. A truncated member, a member of another format or trailing garbage makes decompression fail for the whole value. Compressing an empty payload produces a valid frame. A zero-byte input contains no frame.

Different encoder versions can produce different bytes for the same plaintext. Keep the frame in an ordinary `bytea` column and use the original value when defining content identity. For routine reads, decompress directly to avoid decoding each stream twice.

## Choose how much to compress at once {#storage}

For records fetched by key, store one frame per row and index the key. For an archive normally read in full, a single frame lets the encoder reuse patterns across records. Reading one record from that frame requires decoding the whole value.

For many short records with similar fields, try Zstandard level 3 with a shared dictionary. Train it on a sample, then measure the compressed size of rows held out of training. Include the dictionary table and indexes in the storage total, and time the queries your application uses. [Dictionary retention](/docs/pg_compression/dictionaries/#keep)

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `compression.compress(data bytea, format text, level integer DEFAULT NULL, dict bytea DEFAULT NULL)` | `bytea` | <span id="compress"></span>Write one frame for the selected format. NULL level selects its default. |
| `compression.decompress(data bytea, format text, dict bytea DEFAULT NULL)` | `bytea` | <span id="decompress"></span>Read the entire input and concatenate the plaintext of all members in order. |
| `compression.formats()` | `TABLE(format text, library text, version text, min_level integer, max_level integer, default_level integer, supports_dict boolean)` | <span id="formats"></span>One row per format, with the linked library version, level bounds and dictionary support. |
{.fields meta="type"}
