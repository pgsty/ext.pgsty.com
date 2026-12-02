---
title: "CRC and Adler-32"
description: "Match a protocol checksum using its named CRC parameter set or Adler-32. The installed CRC catalog supplies aliases, polynomial parameters and a check value you can verify in SQL."
weight: 50
icon: fa-solid fa-list-check
draft: true
---

## Find and verify a model {#model}

```sql
SELECT name, width, check_value,
       hash.crc('123456789'::text, name) = check_value AS matches
FROM hash.crc_algorithms()
WHERE name IN ('CRC-32/ISO-HDLC', 'CRC-32/ISCSI')
ORDER BY name COLLATE "C";
```

```text
CRC-32/ISCSI | 32 | 3808858755 | t
CRC-32/ISO-HDLC | 32 | 3421780262 | t
```

The catalog freezes 112 named models with widths from 3 to 64 bits. Look up an accepted alias in `aliases`. Names match ASCII letters case-insensitively and keep whitespace significant. `poly`, `init` and `xorout` contain the polynomial, initial register and final XOR mask. `refin` and `refout` describe reflection. For width 64, bigints with their high bit set display as negative. [RevEng CRC catalogue](https://reveng.sourceforge.io/crc-catalogue/)

On PostgreSQL 18 and later, `pg_catalog.crc32(payload::bytea)` computes CRC-32/ISO-HDLC and `pg_catalog.crc32c(payload::bytea)` computes CRC-32/ISCSI. Use those calls when the protocol fixes the model and the application targets PostgreSQL 18 or later. Use the named model in `hash.crc` for queries shared across PostgreSQL 15–19, or when the protocol selects the model at runtime.

## Compute a checksum on the payload {#adler}

```sql
SELECT hash.adler32('123456789'::text) AS from_text,
       hash.adler32(decode('313233343536373839', 'hex')) AS from_bytes,
       hash.crc(decode('313233343536373839', 'hex'), 'crc-32/iscsi') AS crc32c;
```

```text
152961502 | 152961502 | 3808858755
```

Compare the checksum over exactly the bytes covered by the wire protocol. For a message authenticated with a shared secret, use the [HMAC function](../authentication/#hmac).

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `hash.crc(data bytea, algorithm text)` | `bigint` | <span id="crc"></span>Compute the checksum for a named CRC model or one of its catalog aliases. |
| `hash.crc(data text, algorithm text)` | `bigint` | Compute the checksum for a named CRC model or one of its catalog aliases. |
| `hash.crc_algorithms()` | `TABLE(name text, aliases text[], width integer, poly bigint, init bigint, refin boolean, refout boolean, xorout bigint, check_value bigint)` | <span id="crc_algorithms"></span>List each supported parameter set, aliases and the check value for the ASCII bytes 123456789. |
| `hash.adler32(data bytea)` | `bigint` | <span id="adler32"></span>Compute the Adler-32 checksum and return its unsigned value in bigint. |
| `hash.adler32(data text)` | `bigint` | Compute the Adler-32 checksum and return its unsigned value in bigint. |
{.fields meta="type"}
