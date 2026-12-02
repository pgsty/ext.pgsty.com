---
title: "FNV and FarmHash"
description: "Reproduce FNV-1, FNV-1a or the fixed 64-bit FarmHash fingerprint. These functions have fixed initial values and accept either a byte string or database text."
weight: 40
icon: fa-solid fa-barcode
draft: true
---

## Check the FNV values for foobar {#fnv}

```sql
SELECT hash.fnv1_32('foobar') AS fnv1, hash.fnv1a_32('foobar') AS fnv1a,
       to_hex(hash.fnv1_64('foobar')) AS fnv1_64_hex,
       to_hex(hash.fnv1a_64('foobar')) AS fnv1a_64_hex;
```

```text
837857890 | 3214735720 | 340d8765a4dda9c2 | 85944171f73967e8
```

For a client reading bytes, pin the byte serialization. The following values can be used as a fixture for a record containing a zero byte and an octet above 127.

```sql
WITH wire AS (SELECT decode('00ff', 'hex') AS b)
SELECT hash.fnv1_32(b) AS f1, hash.fnv1a_32(b) AS f1a,
       to_hex(hash.fnv1_64(b)) AS f64, to_hex(hash.fnv1a_64(b)) AS f64a
FROM wire;
```

```text
292984626 | 3531065248 | 8328807b4eb6f12 | 831c907b4ea2b60
```

## Match FarmHash Fingerprint64 {#farm}

```sql
SELECT hash.farm_fingerprint64('1footrue') AS fingerprint,
       hash.farm_fingerprint64(convert_to('1footrue', 'UTF8')) AS from_bytes;
```

```text
-1541654101129638711 | -1541654101129638711
```

For external systems that specify FarmHash, check for the word `Fingerprint64` in the protocol. Pass the resulting signed bigint directly to [jump consistent hash](../routing/) for numbered buckets.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `hash.fnv1_32(data bytea)` | `bigint` | <span id="fnv1_32"></span>FNV-1, multiply then XOR, with 32-bit output. |
| `hash.fnv1_32(data text)` | `bigint` | FNV-1, multiply then XOR, with 32-bit output. |
| `hash.fnv1a_32(data bytea)` | `bigint` | <span id="fnv1a_32"></span>FNV-1a, XOR then multiply, with 32-bit output. |
| `hash.fnv1a_32(data text)` | `bigint` | FNV-1a, XOR then multiply, with 32-bit output. |
| `hash.fnv1_64(data bytea)` | `bigint` | <span id="fnv1_64"></span>FNV-1 with 64-bit output in a signed bigint. |
| `hash.fnv1_64(data text)` | `bigint` | FNV-1 with 64-bit output in a signed bigint. |
| `hash.fnv1a_64(data bytea)` | `bigint` | <span id="fnv1a_64"></span>FNV-1a with 64-bit output in a signed bigint. |
| `hash.fnv1a_64(data text)` | `bigint` | FNV-1a with 64-bit output in a signed bigint. |
| `hash.farm_fingerprint64(data bytea)` | `bigint` | <span id="farm_fingerprint64"></span>FarmHash Fingerprint64 with the stable 64-bit fingerprint contract. |
| `hash.farm_fingerprint64(data text)` | `bigint` | FarmHash Fingerprint64 with the stable 64-bit fingerprint contract. |
{.fields meta="type"}
