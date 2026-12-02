---
title: "MurmurHash variants"
description: "Match the exact MurmurHash variant in an existing file, client or routing scheme. The algorithm generation, word layout and seed width all affect interoperability."
weight: 30
icon: fa-solid fa-microchip
draft: true
---

## Identify a peer using a known input {#text}

```sql
SELECT hash.murmur2_32('abc', 42) AS m2_32,
       hash.murmur2_64a('abc', 42) AS m2_64a,
       hash.murmur3_x86_32('abc', 42) AS m3_32,
       encode(hash.murmur3_x64_128('abc', 42), 'hex') AS m3_128;
```

```text
3658290176 | -4993199937634938222 | 1313807976 | d6f7cfb39f08850d303d35422b711075
```

The x86 and x64 names identify specific algorithms and keep their meaning on ARM or any other processor. For the x64_128 variant, the first eight bytes are h1 in little-endian order and the next eight are h2, also little-endian. Preserve that order when exchanging bytes.

## Hash the wire payload {#binary}

```sql
WITH payload AS (SELECT decode('610062', 'hex') AS b)
SELECT hash.murmur2_32(b) AS m2_32, hash.murmur2_64a(b) AS m2_64a,
       hash.murmur3_x86_32(b) AS m3_32,
       encode(hash.murmur3_x64_128(b), 'hex') AS m3_128
FROM payload;
```

```text
1759948281 | -989606995911828308 | 1871496870 | dbb5e6c1d292ef2db4b207b3d0f0a9a3
```

Three variants take a 32-bit seed in the inclusive range 0–4294967295. Only MurmurHash64A accepts every signed `bigint` as a 64-bit seed. All four default to zero.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `hash.murmur2_32(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="murmur2_32"></span>MurmurHash2, unsigned 32-bit seed and result. |
| `hash.murmur2_32(data text, seed bigint DEFAULT 0)` | `bigint` | MurmurHash2, unsigned 32-bit seed and result. |
| `hash.murmur2_64a(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="murmur2_64a"></span>MurmurHash64A with a 64-bit seed and 64-bit result. |
| `hash.murmur2_64a(data text, seed bigint DEFAULT 0)` | `bigint` | MurmurHash64A with a 64-bit seed and 64-bit result. |
| `hash.murmur3_x86_32(data bytea, seed bigint DEFAULT 0)` | `bigint` | <span id="murmur3_x86_32"></span>MurmurHash3 x86_32, unsigned 32-bit seed and result. |
| `hash.murmur3_x86_32(data text, seed bigint DEFAULT 0)` | `bigint` | MurmurHash3 x86_32, unsigned 32-bit seed and result. |
| `hash.murmur3_x64_128(data bytea, seed bigint DEFAULT 0)` | `bytea` | <span id="murmur3_x64_128"></span>MurmurHash3 x64_128 with a 32-bit seed, returned as two little-endian words. |
| `hash.murmur3_x64_128(data text, seed bigint DEFAULT 0)` | `bytea` | MurmurHash3 x64_128 with a 32-bit seed, returned as two little-endian words. |
{.fields meta="type"}
