---
title: "Detection and validation"
description: "Identify a candidate format from its header or check the entire stream before accepting a payload. The two operations answer different questions on truncated or concatenated input."
weight: 30
icon: fa-solid fa-circle-check
draft: true
---

## Try a truncated gzip header {#incomplete}

```sql
WITH input(b) AS (VALUES (decode('1f8b', 'hex')))
SELECT compression.detect(b) AS candidate,
       compression.is_valid(b, 'gzip') AS complete
FROM input;
```

```text
gzip | f
```

Both gzip and zlib can be recognized from two bytes. Zstandard and LZ4 data frames need four magic bytes. A leading skippable frame can belong to either format, so detection returns NULL. If the protocol carries a format field, use it even when detection returns NULL.

## Interpret false, NULL and errors {#results}

```sql
WITH packet AS (SELECT compression.compress('abc'::bytea, 'zlib') AS b)
SELECT compression.is_valid(b, 'zlib') AS complete,
       compression.is_valid(b || decode('00', 'hex'), 'zlib') AS trailing_byte,
       compression.detect(''::bytea) AS unknown
FROM packet;
```

```text
t | f | NULL
```

NULL data or a NULL format yields NULL. Malformed data, a failed checksum or the wrong supported wrapper yields false from `is_valid` and an error from `decompress`. An unknown format name, a required dictionary that is missing or has a different ID, unsupported dictionary modes, resource limits and cancellation raise errors even during validation. Preserve that distinction in import jobs. [Memory and output limits](../limits/)

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `compression.detect(data bytea)` | `text` | <span id="detect"></span>Read up to four leading bytes and return a candidate format or NULL. |
| `compression.is_valid(data bytea, format text, dict bytea DEFAULT NULL)` | `boolean` | <span id="is_valid"></span>Decode all members, check available checksums and discard plaintext. Return false for a malformed stream. |
{.fields meta="type"}
