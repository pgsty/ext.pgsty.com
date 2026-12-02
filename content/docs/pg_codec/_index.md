---
title: "pg_codec"
description: "Encode bytes, numbers and identifiers for a text protocol, then recover the original value. Choose the function by the PostgreSQL type you want back and the spelling your reader expects."
weight: 60
icon: fa-solid fa-code
draft: true
linkTitle: pg_codec
sidebar_root_for: self
no_list: true
menus:
  main:
    identifier: docs-pg-codec
    parent: docs
    weight: 60
    params:
      icon: fa-solid fa-code
---

## Choose by the value to recover {#choose}

Use the byte functions for an opaque payload, the integer or UUID pair for a single typed identifier, and Sqids for a sequence of numbers. For a URL field containing human text, the percent functions handle the UTF-8 conversion. All functions live in `codec`.

```sql
WITH token AS (
  SELECT codec.encode(decode('00ff', 'hex'), 'base64url') AS s
)
SELECT s, encode(codec.decode(s, 'base64url'), 'hex') AS original_hex
FROM token;
```

```text
AP8 | 00ff
```

The [getting started guide](getting-started/) shows how to enable the extension and validate a field before decoding it. Format names are case-sensitive. Use named arguments for optional settings such as `pad` and `min_length`.

When replacing older encoding extensions or keeping historical links, follow [migration and existing identifiers](migration/).

## Find a function {#lookup}

| Task | Functions |
| --- | --- |
| [Encode bytes, decode text or check a representation](bytes/) | [`encode`](bytes/#encode), [`decode`](bytes/#decode), [`is_valid`](bytes/#is_valid) |
| [Print and parse a signed integer](integers/) | [`int_encode`](integers/#int_encode), [`int_decode`](integers/#int_decode) |
| [Give a UUID a fixed-width representation](uuids/) | [`uuid_encode`](uuids/#uuid_encode), [`uuid_decode`](uuids/#uuid_decode) |
| [Pack several integers into one reversible code](sqids/) | [`sqids_encode`](sqids/#sqids_encode), [`sqids_decode`](sqids/#sqids_decode) |
| [Escape UTF-8 text for a URL or form field](percent/) | [`percent_encode`](percent/#percent_encode), [`percent_decode`](percent/#percent_decode) |

## Source version {#source}

This manual follows the 0.1.0 source at `aa799fe`. The installed signatures are defined in `sql/pg_codec--0.1.0.sql`. The repository’s `ACCEPTANCE.md` records the extension tests for PostgreSQL 15–19.
