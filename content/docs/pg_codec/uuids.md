---
title: "Fixed-width UUIDs"
description: "Give a 128-bit UUID a shorter, fixed-width text representation. Pick the format required by the reader so leading zeros and the positions of the padding bits survive the round trip."
weight: 40
icon: fa-solid fa-id-card
draft: true
---

## Choose a representation {#width}

| Format | Characters | Encoding rule |
| --- | --- | --- |
| `base32hex` | 26 | RFC 4648 Base32hex on the 16 bytes, uppercase without =. The last two padding bits are zero. |
| `crockford32` | 26 | Crockford base 32, left-padded as a big-endian integer. The first character ranges from 0 to 7. |
| `base58` | 22 | Bitcoin alphabet, left-padded with 1. |
| `base62` | 22 | Digits, uppercase letters, then lowercase letters. Left-padded with 0. |

## Round-trip a ULID spelling {#example}

```sql
WITH input AS (SELECT '01563e3a-b5d3-d676-4c61-efb99302bd5b'::uuid AS id)
SELECT codec.uuid_encode(id, 'crockford32') AS token,
       codec.uuid_decode('01ARZ3NDEKTSV4RRFFQ69G5FAV', 'crockford32') = id AS same_uuid
FROM input;
```

```text
01ARZ3NDEKTSV4RRFFQ69G5FAV | t
```

These functions change the spelling of an existing UUID. Use the exact width, letter case and alphabet shown by the encoder. For Crockford text the letters I, L, O and U are outside the alphabet. Sort by the UUID column when you need UUID ordering. [ULID encoding](https://github.com/ulid/spec#encoding)

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `codec.uuid_encode(id uuid, format text)` | `text` | <span id="uuid_encode"></span>Write the 16 UUID bytes using the selected fixed-width representation. |
| `codec.uuid_decode(s text, format text)` | `uuid` | <span id="uuid_decode"></span>Read an exactly sized, canonical string and return a PostgreSQL uuid. |
{.fields meta="type"}
