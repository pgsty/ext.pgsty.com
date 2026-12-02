---
title: "pg_hash"
description: "Compute stable fingerprints, checksums, authentication tags and bucket numbers in SQL. Choose the algorithm specified by the reader and fix the byte representation before persisting a result."
weight: 70
icon: fa-solid fa-fingerprint
draft: true
linkTitle: pg_hash
sidebar_root_for: self
no_list: true
menus:
  main:
    identifier: docs-pg-hash
    parent: docs
    weight: 70
    params:
      icon: fa-solid fa-fingerprint
---

## Choose by what the result will mean {#choose}

A fingerprint can group equal-looking records for a later comparison of their contents. A CRC checks a protocol field against accidental corruption. HMAC authenticates a message with a shared key. For shard routing, pass a stable 64-bit fingerprint to jump consistent hash. Each of these choices determines what readers can reproduce.

```sql
WITH payload AS (SELECT convert_to('123456789', 'UTF8') AS b)
SELECT hash.crc(b, 'CRC-32/ISO-HDLC') AS crc32,
       hash.crc(b, 'CRC-32/ISCSI') AS crc32c
FROM payload;
```

```text
3421780262 | 3808858755
```

Follow [getting started](getting-started/) to install the extension and choose a binary or text input. Keep the variant, seed or key and serialization with the protocol. Legacy routing values have their own [migration reference](legacy/).

## Find a function {#lookup}

| Task | Functions |
| --- | --- |
| [Compute an xxHash fingerprint with a fixed seed](xxhash/) | [`xxh32`](xxhash/#xxh32), [`xxh64`](xxhash/#xxh64), [`xxh3_64`](xxhash/#xxh3_64), [`xxh3_128`](xxhash/#xxh3_128) |
| [Match a MurmurHash2 or MurmurHash3 variant](murmur/) | [`murmur2_32`](murmur/#murmur2_32), [`murmur2_64a`](murmur/#murmur2_64a), [`murmur3_x86_32`](murmur/#murmur3_x86_32), [`murmur3_x64_128`](murmur/#murmur3_x64_128) |
| [Reproduce FNV values or a FarmHash fingerprint](fingerprints/) | [`fnv1_32`](fingerprints/#fnv1_32), [`fnv1a_32`](fingerprints/#fnv1a_32), [`fnv1_64`](fingerprints/#fnv1_64), [`fnv1a_64`](fingerprints/#fnv1a_64), [`farm_fingerprint64`](fingerprints/#farm_fingerprint64) |
| [Verify a CRC or Adler checksum and find its parameters](checksums/) | [`crc`](checksums/#crc), [`crc_algorithms`](checksums/#crc_algorithms), [`adler32`](checksums/#adler32) |
| [Authenticate a message, check a stored digest or compute SipHash](authentication/) | [`hmac`](authentication/#hmac), [`sha1`](authentication/#sha1), [`siphash24`](authentication/#siphash24) |
| [Map a stable key to a shard bucket](routing/) | [`jump_consistent`](routing/#jump_consistent) |
| [Reproduce existing hashlib routing and binary values](legacy/) | [`legacy_hash32`](legacy/#legacy_hash32), [`legacy_hash64`](legacy/#legacy_hash64), [`legacy_hash128`](legacy/#legacy_hash128), [`legacy_int32`](legacy/#legacy_int32), [`legacy_int64`](legacy/#legacy_int64) |

## Source version {#source}

This manual follows the 0.1.0 source at `22305c5`. The installed signatures are defined in `sql/pg_hash--0.1.0.sql`. The repository’s `ACCEPTANCE.md` records the extension tests for PostgreSQL 15–19.
