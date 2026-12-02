---
title: "Legacy hashlib and xxhash values"
description: "Recompute previously stored hashlib 1.1 routing values or preserve the wire format of pg_xxhash columns. Check the original SQL type, IV arity and byte layout before switching a reader."
weight: 80
icon: fa-solid fa-clock-rotate-left
draft: true
---

## Match old SQL calls to the saved column {#mapping}

| hashlib 1.1 call | pg_hash expression |
| --- | --- |
| `hash_string(data, algorithm [, iv])` | `hash.legacy_hash32(data, algorithm [, iv])::bit(32)::integer` |
| `hash64_string(data, algorithm [, iv1 [, iv2]])` | `hash.legacy_hash64(data, algorithm [, iv1 [, iv2]])` |
| `hash128_string(data, algorithm [, iv1 [, iv2]])` | `hash.legacy_hash128(data, algorithm [, iv1 [, iv2]])` |
| `hash_int4(n, algorithm)` | `hash.legacy_int32(n, algorithm)::bit(32)::integer` |
| `hash_int8(n, algorithm)` | `hash.legacy_int64(n, algorithm)` |

Square brackets mark optional argument positions in the table. Keep the old integer input type when calling the overloaded `legacy_int32`. The case-sensitive identifiers for the string families are `city64`, `city128`, `crc32`, `lookup2`, `lookup3`, `lookup3be`, `lookup3le`, `murmur3`, `md5`, `pgsql84`, `siphash24`, `spooky`. Select the same identifier the old column used.

## Before retiring the old extension {#retire}

Check the source machine’s byte order. The legacy results for `city64`, `city128`, `lookup2`, `lookup3`, `murmur3`, `pgsql84` and `spooky` follow the little-endian hashlib 1.1 implementations. For data written on a big-endian machine, compare saved values from that deployment before switching readers. A text argument also depends on the database encoding.

Compare the rewritten expression against the stored column, including its SQL type. Update application error handling for unknown hashlib algorithm names from `XX000` to `22023`. Rewrite generated-column expressions, rebuild expression indexes and update view definitions that reference the old functions. PostgreSQL tracks these references by object ID. After checking the recomputed values, use `DROP EXTENSION ... RESTRICT` in a migration rehearsal to identify any remaining dependencies.

Run this query in each database to find objects that refer directly to functions owned by the two old extensions. Check application queries separately.

```sql
SELECT e.extname, p.oid::regprocedure AS old_function,
       pg_catalog.pg_describe_object(d.classid, d.objid, d.objsubid) AS dependent
FROM pg_catalog.pg_extension e
JOIN pg_catalog.pg_depend member
  ON member.refclassid = 'pg_catalog.pg_extension'::regclass
 AND member.refobjid = e.oid AND member.deptype = 'e'
 AND member.classid = 'pg_catalog.pg_proc'::regclass
JOIN pg_catalog.pg_proc p ON p.oid = member.objid
JOIN pg_catalog.pg_depend d
  ON d.refclassid = 'pg_catalog.pg_proc'::regclass AND d.refobjid = p.oid
WHERE e.extname IN ('hashlib', 'xxhash')
ORDER BY e.extname, old_function, dependent;
```

## Preserve signed values and omitted IVs {#iv}

```sql
SELECT hash.legacy_hash32('a', 'crc32') AS unsigned32,
       hash.legacy_hash32('a'::bytea, 'crc32')::bit(32)::integer AS old_int4,
       hash.legacy_hash32('abc', 'lookup2')
         <> hash.legacy_hash32('abc', 'lookup2', 0) AS zero_changes_value,
       hash.legacy_hash32('abc'::bytea, 'lookup2', 0)
         = hash.legacy_hash32('abc'::text, 'lookup2', 0) AS same_ascii;
```

```text
3904355907 | -390611389 | t | t
```

The old signed int4 pattern can be negative even when the new 32-bit result is positive. Cast through `bit(32)` before converting to integer. The 32- and 64-bit lookup2 calls use 3923095 when the IV is omitted. The 128-bit entry starts from two zero words when both are omitted. Explicit NULL gives NULL in every case. Keep the number and order of IVs from the original expression.

## Compare text and binary fixtures for each IV arity {#width}

```sql
WITH input(t, b) AS (VALUES ('abc'::text, decode('616263', 'hex')))
SELECT hash.legacy_hash64(t, 'spooky') = hash.legacy_hash64(b, 'spooky') AS no_iv,
       hash.legacy_hash64(t, 'spooky', 7) = hash.legacy_hash64(b, 'spooky', 7) AS one_iv,
       hash.legacy_hash64(t, 'spooky', 7, 11) = hash.legacy_hash64(b, 'spooky', 7, 11) AS two_ivs
FROM input;
```

```text
t | t | t
```

```sql
WITH input(t, b) AS (VALUES ('abcdefg'::text, decode('61626364656667', 'hex')))
SELECT encode(hash.legacy_hash128(b, 'lookup2'), 'hex') AS stored_hex,
       hash.legacy_hash128(t, 'lookup2') = hash.legacy_hash128(b, 'lookup2') AS no_iv,
       hash.legacy_hash128(t, 'spooky', 7) = hash.legacy_hash128(b, 'spooky', 7) AS one_iv,
       hash.legacy_hash128(t, 'spooky', 7, 11) = hash.legacy_hash128(b, 'spooky', 7, 11) AS two_ivs
FROM input;
```

```text
2c76e6b9ef60e9610000000000000000 | t | t | t
```

The 128-bit legacy entry returns the first legacy word and then the second, each in little-endian order. For shorter-output algorithms some high bytes can be zero. Compare the serialized result to a fixture from the old database.

## Keep integer folding and mixing {#integers}

```sql
SELECT hash.legacy_int32(4294967297::bigint, 'wang32')
         = hash.legacy_int32(0::integer, 'wang32') AS folded,
       hash.legacy_int64(42::bigint, 'wang64') AS mixed64;
```

```text
t | 1098236396662648698
```

The 32-bit mixers are `wang32`, `wang32mult` and `jenkins`. A bigint input first folds its two 32-bit halves with XOR. The 64-bit entry accepts `wang64` or `wang64to32`. Preserve the old result type at expression indexes, route columns and client boundaries.

## Keep pg_xxhash text and binary output {#xxhash-wire}

```sql
SELECT lpad(to_hex(hash.xxh32('')), 8, '0')::varchar AS old_xxh32,
       encode(substring(int8send(hash.xxh32('')) FROM 5), 'hex') AS old_xxh32b_hex,
       encode(int8send(hash.xxh64('')), 'hex') AS old_xxh64b_hex;
```

```text
02cc5d05 | 02cc5d05 | ef46db3751d8e999
```

For the old 64-bit text functions use `lpad(to_hex(...),16,'0')::varchar` on XXH64 or XXH3-64. Their binary counterparts use `int8send`. For both old 128-bit spellings (`xxh3_128` and `xxh128`), `hash.xxh3_128` already returns the canonical binary bytes. Apply `encode(...,'hex')::varchar` for old text clients. All 29 type-preserving rewrites are listed in the pg_hash checkout at `test/migration.tsv`.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `hash.legacy_hash32(data bytea, algorithm text)` | `bigint` | <span id="legacy_hash32"></span>Reproduce the 32-bit hashlib value for bytes, using the original default initialization. |
| `hash.legacy_hash32(data bytea, algorithm text, iv integer)` | `bigint` | Reproduce the 32-bit hashlib value for bytes, with the first IV supplied explicitly. |
| `hash.legacy_hash32(data text, algorithm text)` | `bigint` | Reproduce the 32-bit hashlib value for text, using the original default initialization. |
| `hash.legacy_hash32(data text, algorithm text, iv integer)` | `bigint` | Reproduce the 32-bit hashlib value for text, with the first IV supplied explicitly. |
| `hash.legacy_hash64(data bytea, algorithm text)` | `bigint` | <span id="legacy_hash64"></span>Reproduce the 64-bit hashlib value for bytes, using the original default initialization. |
| `hash.legacy_hash64(data bytea, algorithm text, iv1 bigint)` | `bigint` | Reproduce the 64-bit hashlib value for bytes, with the first IV supplied explicitly. |
| `hash.legacy_hash64(data bytea, algorithm text, iv1 bigint, iv2 bigint)` | `bigint` | Reproduce the 64-bit hashlib value for bytes, with both IV words supplied explicitly. |
| `hash.legacy_hash64(data text, algorithm text)` | `bigint` | Reproduce the 64-bit hashlib value for text, using the original default initialization. |
| `hash.legacy_hash64(data text, algorithm text, iv1 bigint)` | `bigint` | Reproduce the 64-bit hashlib value for text, with the first IV supplied explicitly. |
| `hash.legacy_hash64(data text, algorithm text, iv1 bigint, iv2 bigint)` | `bigint` | Reproduce the 64-bit hashlib value for text, with both IV words supplied explicitly. |
| `hash.legacy_hash128(data bytea, algorithm text)` | `bytea` | <span id="legacy_hash128"></span>Reproduce the 128-bit hashlib value for bytes, using the original default initialization. |
| `hash.legacy_hash128(data bytea, algorithm text, iv1 bigint)` | `bytea` | Reproduce the 128-bit hashlib value for bytes, with the first IV supplied explicitly. |
| `hash.legacy_hash128(data bytea, algorithm text, iv1 bigint, iv2 bigint)` | `bytea` | Reproduce the 128-bit hashlib value for bytes, with both IV words supplied explicitly. |
| `hash.legacy_hash128(data text, algorithm text)` | `bytea` | Reproduce the 128-bit hashlib value for text, using the original default initialization. |
| `hash.legacy_hash128(data text, algorithm text, iv1 bigint)` | `bytea` | Reproduce the 128-bit hashlib value for text, with the first IV supplied explicitly. |
| `hash.legacy_hash128(data text, algorithm text, iv1 bigint, iv2 bigint)` | `bytea` | Reproduce the 128-bit hashlib value for text, with both IV words supplied explicitly. |
| `hash.legacy_int32(n bigint, algorithm text)` | `bigint` | <span id="legacy_int32"></span>XOR the upper and lower 32-bit halves, then apply the legacy 32-bit mixer. |
| `hash.legacy_int32(n integer, algorithm text)` | `bigint` | Apply the selected legacy 32-bit integer mixer. |
| `hash.legacy_int64(n bigint, algorithm text)` | `bigint` | <span id="legacy_int64"></span>Apply the legacy wang64 or wang64to32 integer mixer to a bigint. |
{.fields meta="type"}
