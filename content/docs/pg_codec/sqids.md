---
title: "Sqids for number sequences"
description: "Represent an ordered list of nonnegative bigint values as a short public identifier. Preserve the alphabet for decoding and the full writer configuration if you need to reproduce an issued code."
weight: 50
icon: fa-solid fa-link
draft: true
---

## Encode and read a sequence {#example}

```sql
SELECT codec.sqids_encode(ARRAY[1,2,3]::bigint[]) AS code,
       codec.sqids_decode('86Rf07') AS ids,
       codec.sqids_encode(ARRAY[1,2,3]::bigint[], min_length => 8) AS padded;
```

```text
86Rf07 | {1,2,3} | 86Rf07xd
```

The default alphabet is a–z, A–Z, 0–9. A custom alphabet takes 3–94 distinct printable non-space ASCII characters. Select a minimum length from 0 to 255. The built-in blocklist has 560 entries. A one-dimensional text array replaces it and an empty array disables filtering. Supply nonnegative numbers with no NULL elements. An empty input array maps to the empty string and back.

In UTF8 and SQL_ASCII databases the custom words `7CdK` and `7Cdk` are equivalent. Either one makes `[7,0]` encode as `1r7c`. SQL_ASCII recognizes the UTF-8 bytes of the Kelvin sign. Words containing invalid bytes or other characters outside the configured alphabet are ignored. [Migrating early SQL_ASCII databases](../migration/#early-sql-ascii)

## Recognize the code your writer would issue {#canonical}

```sql
WITH incoming(s) AS (VALUES ('86Rf07xd'))
SELECT codec.sqids_decode(s) AS ids,
       (codec.sqids_encode(codec.sqids_decode(s)) COLLATE "C") = s AS default_spelling,
       (codec.sqids_encode(codec.sqids_decode(s), min_length => 8) COLLATE "C") = s AS width_8
FROM incoming;
```

```text
{1,2,3} | f | t
```

Several strings can recover the same numbers. To accept only a canonical link, re-encode with the original options and compare byte for byte. Anyone with the alphabet can recover the numbers, so an application using Sqids in URLs still needs its usual access checks. [Sqids specification](https://github.com/sqids/sqids-spec/tree/49b8ad8ea0725ee79c374ceb098cf100b52b0ec5)

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `codec.sqids_encode(numbers bigint[], alphabet text DEFAULT NULL, min_length integer DEFAULT 0, blocklist text[] DEFAULT NULL)` | `text` | <span id="sqids_encode"></span>Encode a one-dimensional bigint array in storage order, applying the alphabet, minimum length and blocklist. |
| `codec.sqids_decode(s text, alphabet text DEFAULT NULL)` | `bigint[]` | <span id="sqids_decode"></span>Recover a one-based bigint array with the alphabet used by the writer. |
{.fields meta="type"}
