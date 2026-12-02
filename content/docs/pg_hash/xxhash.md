---
title: "xxHash fingerprints"
description: "Use XXH32, XXH64 or one of the XXH3 variants to reproduce a non-cryptographic fingerprint. The variant, seed and width are part of its identity."
weight: 20
icon: fa-solid fa-fingerprint
draft: true
---

## Check the empty-input vectors {#vectors}

```sql
SELECT hash.xxh32(''::text) AS xxh32,
       hash.xxh64(''::text) AS xxh64,
       hash.xxh3_64(''::text) AS xxh3,
       encode(hash.xxh3_128(''::text), 'hex') AS xxh3_hex;
```

```text
46947589 | -1205034819632174695 | 3244421341483603138 | 99aa06d3014798d86001c324468d497f
```

XXH3-128 writes the high 64-bit word first, then the low word, both big-endian. Hex-encode the returned bytes to compare with an external xxHash implementation. For classic 32- or 64-bit numbers, left-pad `to_hex` to 8 or 16 digits if the reader expects fixed width.

## Hash a binary value with a seed {#seed}

```sql
WITH input AS (SELECT decode('00ff', 'hex') AS b)
SELECT lpad(to_hex(hash.xxh32(b, 42)), 8, '0') AS h32,
       lpad(to_hex(hash.xxh64(b, 42)), 16, '0') AS h64,
       lpad(to_hex(hash.xxh3_64(b, 42)), 16, '0') AS h3,
       encode(hash.xxh3_128(b, 42), 'hex') AS h128
FROM input;
```

```text
b95bf316 | 0c3631b125343c22 | c8f22589527c29b7 | fd124a9a89b40412c8f22589527c29b7
```

XXH32 seeds range from 0 to 4294967295. The three wider variants accept every `bigint` bit pattern, including −1 for 64 one bits. Keep the seed when storing or transmitting a fingerprint.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `hash.xxh32(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="xxh32"></span>XXH32 with an unsigned 32-bit seed, returned as a nonnegative integer. |
| `hash.xxh32(data text, seed bigint DEFAULT 0)` | `bigint` | XXH32 with an unsigned 32-bit seed, returned as a nonnegative integer. |
| `hash.xxh64(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="xxh64"></span>Classic XXH64 with a 64-bit seed, preserving all result bits in bigint. |
| `hash.xxh64(data text, seed bigint DEFAULT 0)` | `bigint` | Classic XXH64 with a 64-bit seed, preserving all result bits in bigint. |
| `hash.xxh3_64(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="xxh3_64"></span>XXH3 with 64-bit output and a 64-bit seed. |
| `hash.xxh3_64(data text, seed bigint DEFAULT 0)` | `bigint` | XXH3 with 64-bit output and a 64-bit seed. |
| `hash.xxh3_128(data bytea, seed bigint DEFAULT 0)` | `bytea` | <span id="xxh3_128"></span>XXH3 with 128-bit output in xxHash canonical byte order and a 64-bit seed. |
| `hash.xxh3_128(data text, seed bigint DEFAULT 0)` | `bytea` | XXH3 with 128-bit output in xxHash canonical byte order and a 64-bit seed. |
{.fields meta="type"}
